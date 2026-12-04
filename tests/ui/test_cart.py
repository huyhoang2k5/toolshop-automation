import re
import pytest
from playwright.sync_api import expect

from pages.cart_page import CartPage
from pages.product_page import ProductPage
from utils.data_factory import parse_price, price_text_pattern


@pytest.mark.ui
@pytest.mark.smoke
def test_cart_add_product_correct_item_displayed(page, app_config, in_stock_product):
    '''Objective: verify adding an in-stock product to cart. Precondition: empty guest cart and dynamically selected in-stock product. Expected Result: cart shows exact product name, quantity 1, unit price, line total and cart total.'''
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])
    product.open(in_stock_product['id'])
    expect(product.product_name()).to_be_visible()
    expect(product.product_price()).to_be_visible()
    expected_name = product.product_name().inner_text().strip()
    expected_price = parse_price(product.product_price().inner_text())
    expect(product.quantity()).to_have_value('1')
    expect(product.add_to_cart_button()).to_be_enabled()
    product.add_to_cart()
    expect(cart.cart_badge()).to_have_text('1')

    cart.open()
    expect(page).to_have_url(re.compile(r'/checkout/?$'))
    expect(cart.product_names()).to_have_count(1)
    expect(cart.product_names().first).to_have_text(expected_name)
    expect(cart.quantity()).to_have_value('1')
    expect(cart.product_prices().first).to_be_visible()
    expect(cart.line_prices().first).to_be_visible()
    expect(cart.total()).to_be_visible()

    expected_pattern = price_text_pattern(expected_price)
    expect(cart.product_prices().first).to_have_text(expected_pattern)
    assert parse_price(cart.product_prices().first.inner_text()) == expected_price
    expect(cart.line_prices().first).to_have_text(expected_pattern, timeout=10000)
    assert parse_price(cart.line_prices().first.inner_text()) == expected_price
    expect(cart.total()).to_have_text(expected_pattern, timeout=10000)
    assert parse_price(cart.total().inner_text()) == expected_price


@pytest.mark.ui
@pytest.mark.regression
def test_cart_quantity_update_recalculates_line_and_total(page, app_config, in_stock_product):
    '''Objective: verify updating cart item quantity recalculates line and cart totals. Precondition: one in-stock product added to cart. Expected Result: quantity updates to 2 and both line price and cart total equal unit price multiplied by 2.'''
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])
    product.open(in_stock_product['id'])
    expect(product.product_price()).to_be_visible()
    unit_price = parse_price(product.product_price().inner_text())
    expect(product.add_to_cart_button()).to_be_enabled()
    product.add_to_cart()
    expect(cart.cart_badge()).to_have_text('1')

    cart.open()
    expect(page).to_have_url(re.compile(r'/checkout/?$'))
    expect(cart.quantity()).to_have_value('1')
    cart.update_quantity(2)
    expect(cart.quantity()).to_have_value('2')

    expected_total = unit_price * 2
    expected_pattern = price_text_pattern(expected_total)
    expect(cart.line_prices().first).to_have_text(expected_pattern)
    assert parse_price(cart.line_prices().first.inner_text()) == expected_total
    expect(cart.total()).to_have_text(expected_pattern)
    assert parse_price(cart.total().inner_text()) == expected_total


@pytest.mark.ui
@pytest.mark.regression
def test_cart_remove_product_clears_cart(page, app_config, in_stock_product):
    '''Objective: verify removing a product clears the shopping cart. Precondition: one in-stock product in cart. Expected Result: item row disappears, cart badge disappears and empty cart message is visible.'''
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])
    cart = CartPage(page, app_config['base_url'], app_config['route_prefix'])
    product.open(in_stock_product['id'])
    expect(product.product_name()).to_be_visible()
    expect(product.add_to_cart_button()).to_be_enabled()
    product.add_to_cart()
    expect(cart.cart_badge()).to_have_text('1')

    cart.open()
    expect(page).to_have_url(re.compile(r'/checkout/?$'))
    expect(cart.product_names()).to_have_count(1)
    cart.remove_product()
    expect(cart.product_names()).to_have_count(0)
    expect(cart.cart_badge()).to_have_count(0)
    expect(cart.empty_cart_message()).to_be_visible()
