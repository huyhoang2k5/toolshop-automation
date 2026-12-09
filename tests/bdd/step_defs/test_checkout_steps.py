import re
from decimal import Decimal
from typing import Any

import pytest
from playwright.sync_api import Playwright, expect
from pytest_bdd import given, parsers, scenarios, then, when

from pages.cart_page import CartPage
from pages.checkout_page import CheckoutPage
from pages.home_page import HomePage
from pages.product_page import ProductPage
from utils.auth import revoke_page_auth_token
from utils.catalog import find_catalog_product
from utils.data_factory import parse_price, price_text_pattern
from utils.data_loader import load_checkout_data

scenarios('../features/checkout.feature')


@pytest.fixture(scope='function')
def checkout_context(playwright: Playwright, app_config, page):
    """Per-scenario state container with best-effort browser token revocation on teardown."""
    state: dict[str, Any] = {}
    try:
        yield state
    finally:
        revoke_page_auth_token(playwright, app_config['api_url'], page)


@given('a registered customer test account exists')
def given_registered_customer_account(user_factory, checkout_context):
    """Provision a unique isolated customer account and checkout input data for the scenario."""
    checkout_context['user'] = user_factory()
    checkout_context['checkout_data'] = load_checkout_data()


@given('the customer is on the product catalog page')
def given_customer_on_catalog_page(page, app_config):
    """Open the Toolshop home catalog and wait for initial product cards to render."""
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    home.open()
    expect(home.product_cards().first).to_be_visible(timeout=15000)
    expect(home.product_names().first).to_be_visible(timeout=15000)


@when(parsers.parse('the customer searches for "{keyword}"'))
def when_customer_searches_for_keyword(page, app_config, keyword, checkout_context):
    """Search the product catalog via UI controls and verify matching search results."""
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    with page.expect_response(
        lambda response: response.request.method in ('GET', 'QUERY')
        and '/products/search' in response.url
    ) as search_response:
        home.search(keyword)

    assert search_response.value.status == 200, (
        f'Expected HTTP 200 from catalog search for {keyword!r}, got {search_response.value.status}'
    )
    expect(home.search_term()).to_have_text(keyword)
    expect(
        home.product_names().filter(has_not_text=re.compile(keyword, re.IGNORECASE))
    ).to_have_count(0)
    expect(home.product_names().first).to_contain_text(keyword, ignore_case=True)
    checkout_context['keyword'] = keyword


@when('the customer selects an available matching product from the search results')
def when_customer_selects_available_product(page, app_config, api_context, checkout_context):
    """Select a dynamically resolved in-stock matching non-rental product and verify details."""
    keyword = checkout_context['keyword']
    selected = find_catalog_product(
        api_context,
        in_stock=True,
        min_stock=1,
        keyword=keyword,
    )
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])

    home.open_product_by_id(selected['id'])
    expect(product.product_name()).to_be_visible()
    expect(product.product_name()).to_have_text(selected['name'])
    expect(product.product_price()).to_be_visible()

    expected_price = Decimal(str(selected['price'])).quantize(Decimal('0.01'))
    ui_price = parse_price(product.product_price().inner_text())
    assert ui_price == expected_price, (
        f'Product price mismatch for {selected["name"]!r}: UI={ui_price}, catalog={expected_price}'
    )
    expect(product.quantity()).to_have_value('1')
    expect(product.add_to_cart_button()).to_be_enabled()

    checkout_context['selected_product'] = {
        'id': selected['id'],
        'name': selected['name'],
        'unit_price': ui_price,
    }


@when('the customer adds the selected product to the shopping cart')
def when_customer_adds_product_to_cart(page, app_config):
    """Add the chosen product to the shopping cart and navigate to the cart view."""
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])

    product.add_to_cart()
    expect(cart.cart_badge()).to_have_text('1')
    cart.open()
    expect(page).to_have_url(re.compile(r'/checkout/?$'))


@then('the shopping cart should display the selected product with quantity 1')
def then_cart_displays_selected_product(page, app_config, checkout_context):
    """Verify cart line item matches the selected product name and quantity."""
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])
    selected = checkout_context['selected_product']

    expect(cart.product_names()).to_have_count(1)
    expect(cart.product_names().first).to_have_text(selected['name'])
    expect(cart.quantity()).to_have_value('1')


@then('the shopping cart totals should match the selected product unit price')
def then_cart_totals_match_unit_price(page, app_config, checkout_context):
    """Verify cart unit price, line price, and cart total all match the selected unit price."""
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])
    expected_price = checkout_context['selected_product']['unit_price']
    expected_pattern = price_text_pattern(expected_price)

    expect(cart.product_prices().first).to_be_visible()
    expect(cart.product_prices().first).to_have_text(expected_pattern)
    actual_unit_price = parse_price(cart.product_prices().first.inner_text())
    assert actual_unit_price == expected_price, (
        f'Cart unit price mismatch: expected {expected_price}, got {actual_unit_price}'
    )

    expect(cart.line_prices().first).to_be_visible()
    expect(cart.line_prices().first).to_have_text(expected_pattern, timeout=10000)
    actual_line_price = parse_price(cart.line_prices().first.inner_text())
    assert actual_line_price == expected_price, (
        f'Cart line price mismatch (BUG-003 on BUGGY): expected {expected_price}, got {actual_line_price}'
    )

    expect(cart.total()).to_be_visible()
    expect(cart.total()).to_have_text(expected_pattern, timeout=10000)
    actual_total = parse_price(cart.total().inner_text())
    assert actual_total == expected_price, (
        f'Cart total mismatch: expected {expected_price}, got {actual_total}'
    )


@when('the customer proceeds from the cart to checkout')
def when_customer_proceeds_to_checkout(page, app_config):
    """Advance from the cart step to the checkout sign-in step."""
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])
    checkout = CheckoutPage(page, app_config['base_url'], app_config['route_prefix'])

    cart.proceed_to_checkout()
    expect(checkout.email_input()).to_be_visible()
    expect(checkout.password_input()).to_be_visible()


@when('the customer signs in during checkout using their test account')
def when_customer_signs_in_during_checkout(page, app_config, checkout_context):
    """Authenticate inside checkout step 2 and advance to the billing address step."""
    checkout = CheckoutPage(page, app_config['base_url'], app_config['route_prefix'])
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])
    user = checkout_context['user']

    checkout.sign_in(user['email'], user['password'])
    expect(checkout.logged_in_message()).to_be_visible(timeout=15000)
    expect(checkout.proceed_sign_in_button()).to_be_visible()
    expect(checkout.proceed_sign_in_button()).to_be_enabled()
    expect(cart.cart_badge()).to_have_text('1')
    checkout.proceed_from_sign_in()


@when('the customer provides valid billing address details')
def when_customer_provides_billing_address(page, app_config, checkout_context):
    """Fill billing address fields cleanly after form hydration and continue to payment."""
    checkout = CheckoutPage(page, app_config['base_url'], app_config['route_prefix'])
    address = checkout_context['checkout_data']['billing_address']

    expect(checkout.country_field()).to_be_visible()
    expect(checkout.street_input()).to_be_visible()
    if checkout.house_number_input().count() > 0:
        expect(checkout.postal_code_input()).not_to_have_value('')

    applied_address = checkout.fill_address(**address)

    expect(checkout.country_field()).not_to_have_value('')
    expect(checkout.postal_code_input()).to_have_value(applied_address['postal_code'])
    expect(checkout.street_input()).to_have_value(applied_address['street'])
    expect(checkout.city_input()).to_have_value(applied_address['city'])
    expect(checkout.state_input()).to_have_value(applied_address['state'])
    expect(checkout.proceed_address_button()).to_be_enabled()
    checkout.proceed_from_address()


@when(parsers.parse('the customer completes payment with "{payment_method}"'))
def when_customer_completes_payment(page, app_config, payment_method, checkout_context):
    """Select the simulated payment method, enter required fields, check payment, and confirm order."""
    checkout = CheckoutPage(page, app_config['base_url'], app_config['route_prefix'])
    payment_map = checkout_context['checkout_data']['payment_methods']
    if payment_method not in payment_map:
        raise ValueError(f'Unsupported payment method in checkout_data.json: {payment_method!r}')

    expect(checkout.payment_method_select()).to_be_visible()
    checkout.select_payment(payment_method)

    payment_details = payment_map[payment_method]
    if payment_details:
        expect(checkout.finish_button()).to_be_disabled()
        checkout.fill_bank_transfer_details(
            bank_name=payment_details['bank_name'],
            account_name=payment_details['account_name'],
            account_number=payment_details['account_number'],
        )

    expect(checkout.finish_button()).to_be_enabled()
    checkout.finish()

    expect(checkout.success_message()).to_be_visible(timeout=15000)
    expect(checkout.success_message()).to_have_text('Payment was successful')
    expect(checkout.finish_button()).to_be_enabled()
    expect(checkout.finish_button()).to_have_text(re.compile(r'Confirm', re.IGNORECASE))
    checkout.finish()


@then('the payment should be confirmed and an order invoice reference should be displayed')
def then_order_confirmed_with_invoice_reference(page, app_config):
    """Verify final order confirmation, dynamic invoice reference, and cleared shopping cart."""
    checkout = CheckoutPage(page, app_config['base_url'], app_config['route_prefix'])
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])

    expect(checkout.order_confirmation()).to_be_visible(timeout=15000)
    expect(checkout.order_confirmation()).to_contain_text(
        'Thanks for your order! Your invoice number is'
    )
    expect(checkout.invoice_number()).to_be_visible()
    expect(checkout.invoice_number()).to_have_text(re.compile(r'^INV-\d+$'))
    expect(cart.cart_badge()).to_have_count(0)
