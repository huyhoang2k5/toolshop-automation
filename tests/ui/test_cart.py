
import re

import pytest
from playwright.sync_api import expect

from pages.cart_page import CartPage
from pages.product_page import ProductPage
from utils.data_factory import parse_price, price_text_pattern


def create_cart_pages(page, app_config):
    """Create ProductPage and CartPage using the current app configuration."""
    base_url = app_config["base_url"]
    route_prefix = app_config["route_prefix"]

    product = ProductPage(page, base_url, route_prefix)
    cart = CartPage(page, base_url, route_prefix)

    return product, cart


@pytest.mark.ui
@pytest.mark.smoke
def test_cart_add_product_correct_item_displayed(
    page, app_config, in_stock_product
):
    """
    Objective:
        Verify that an in-stock product can be added to the shopping cart.

    Precondition:
        An empty guest cart and an available in-stock product.

    Expected Result:
        The cart displays the correct product name, quantity, unit price,
        line price, and cart total.
    """
    product, cart = create_cart_pages(page, app_config)

    # Open the selected product and capture its expected information.
    product.open(in_stock_product["id"])

    expect(product.product_name()).to_be_visible()
    expect(product.product_price()).to_be_visible()
    expect(product.quantity()).to_have_value("1")
    expect(product.add_to_cart_button()).to_be_enabled()

    expected_name = product.product_name().inner_text().strip()
    expected_price = parse_price(product.product_price().inner_text())
    expected_price_pattern = price_text_pattern(expected_price)

    # Add the product to the cart.
    product.add_to_cart()
    expect(cart.cart_badge()).to_have_text("1")

    # Verify the product information in the cart.
    cart.open()

    expect(page).to_have_url(re.compile(r"/checkout/?$"))
    expect(cart.product_names()).to_have_count(1)
    expect(cart.product_names().first).to_have_text(expected_name)
    expect(cart.quantity()).to_have_value("1")

    expect(cart.product_prices().first).to_be_visible()
    expect(cart.line_prices().first).to_be_visible()
    expect(cart.total()).to_be_visible()

    # Verify unit price, line price, and cart total.
    expect(cart.product_prices().first).to_have_text(expected_price_pattern)
    expect(cart.line_prices().first).to_have_text(
        expected_price_pattern,
        timeout=10000,
    )
    expect(cart.total()).to_have_text(
        expected_price_pattern,
        timeout=10000,
    )

    assert (
        parse_price(cart.product_prices().first.inner_text()) == expected_price
    ), "Displayed unit price does not match the product detail price."

    assert (
        parse_price(cart.line_prices().first.inner_text()) == expected_price
    ), "Line price should equal unit price when quantity is one."

    assert (
        parse_price(cart.total().inner_text()) == expected_price
    ), "Cart total should equal the product price when quantity is one."


@pytest.mark.ui
@pytest.mark.regression
def test_cart_quantity_update_recalculates_line_and_total(
    page, app_config, in_stock_product
):
    """
    Objective:
        Verify that changing the product quantity recalculates the line price
        and cart total.

    Precondition:
        One in-stock product has been added to the cart.

    Expected Result:
        When quantity changes from one to two, line price and cart total
        should both equal unit price multiplied by two.
    """
    product, cart = create_cart_pages(page, app_config)

    # Open the selected product and capture its unit price.
    product.open(in_stock_product["id"])

    expect(product.product_price()).to_be_visible()
    expect(product.add_to_cart_button()).to_be_enabled()

    unit_price = parse_price(product.product_price().inner_text())

    # Add the product to the cart.
    product.add_to_cart()
    expect(cart.cart_badge()).to_have_text("1")

    cart.open()

    expect(page).to_have_url(re.compile(r"/checkout/?$"))
    expect(cart.quantity()).to_have_value("1")

    # Update quantity from one to two.
    cart.update_quantity(2)
    expect(cart.quantity()).to_have_value("2")

    # Calculate and verify the expected total.
    expected_total = unit_price * 2
    expected_total_pattern = price_text_pattern(expected_total)

    expect(cart.line_prices().first).to_have_text(
        expected_total_pattern,
        timeout=10000,
    )
    expect(cart.total()).to_have_text(
        expected_total_pattern,
        timeout=10000,
    )

    assert (
        parse_price(cart.line_prices().first.inner_text()) == expected_total
    ), "Line price should equal unit price multiplied by quantity."

    assert (
        parse_price(cart.total().inner_text()) == expected_total
    ), "Cart total should equal the expected total for quantity two."


@pytest.mark.ui
@pytest.mark.regression
def test_cart_remove_product_clears_cart(
    page, app_config, in_stock_product
):
    """
    Objective:
        Verify that a product can be removed from the shopping cart.

    Precondition:
        One in-stock product has been added to the cart.

    Expected Result:
        The product row disappears, the cart badge is removed,
        and the empty-cart message is displayed.
    """
    product, cart = create_cart_pages(page, app_config)

    # Open the selected product and add it to the cart.
    product.open(in_stock_product["id"])

    expect(product.product_name()).to_be_visible()
    expect(product.add_to_cart_button()).to_be_enabled()

    product.add_to_cart()
    expect(cart.cart_badge()).to_have_text("1")

    # Open the cart and verify the product exists.
    cart.open()

    expect(page).to_have_url(re.compile(r"/checkout/?$"))
    expect(cart.product_names()).to_have_count(1)

    # Remove the product.
    cart.remove_product()

    # Verify the cart is empty.
    expect(cart.product_names()).to_have_count(0)
    expect(cart.cart_badge()).to_have_count(0)
    expect(cart.empty_cart_message()).to_be_visible()
