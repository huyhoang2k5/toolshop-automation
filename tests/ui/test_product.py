
import pytest
from playwright.sync_api import expect

from pages.home_page import HomePage
from pages.product_page import ProductPage
from utils.data_factory import parse_price


def create_product_page(page, app_config):
    """Create a ProductPage instance using the current application config."""
    return ProductPage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )


@pytest.mark.ui
@pytest.mark.smoke
def test_product_detail_selected_product_information_matches(
    page,
    app_config,
):
    """
    Objective: Verify product details match the selected catalog item.

    Precondition: The product catalog is available.

    Expected Result:
    Product name and price match the catalog.
    Description is not empty and default quantity is 1.
    """
    home = HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )
    product = create_product_page(page, app_config)

    home.open()

    expect(home.product_names().first).to_be_visible()
    expect(home.product_prices().first).to_be_visible()

    expected_name = home.product_names().first.inner_text().strip()
    expected_price = parse_price(
        home.product_prices().first.inner_text()
    )

    assert expected_name, "Catalog product name should not be empty."
    assert expected_price > 0, (
        f"Catalog product price should be greater than zero, "
        f"got {expected_price}."
    )

    home.open_first_product()

    expect(product.product_name()).to_be_visible()
    expect(product.product_name()).to_have_text(expected_name)

    expect(product.product_price()).to_be_visible()

    actual_price = parse_price(
        product.product_price().inner_text()
    )

    assert actual_price == expected_price, (
        f"Product detail price does not match catalog. "
        f"Expected: {expected_price}, Actual: {actual_price}."
    )

    expect(product.product_description()).to_be_visible()

    description = product.product_description().inner_text().strip()

    assert description, "Product description should not be empty."

    expect(product.quantity()).to_have_value("1")


@pytest.mark.ui
@pytest.mark.regression
def test_product_quantity_increase_decrease_value_updated(
    page,
    app_config,
    in_stock_product,
):
    """
    Objective: Verify product quantity increase and decrease controls.

    Precondition:
    An available, in-stock, non-rental product is selected dynamically.

    Expected Result:
    Quantity increases and decreases correctly.
    Quantity must never be lower than 1.
    """
    product = create_product_page(page, app_config)

    product.open(in_stock_product["id"])

    expect(product.product_name()).to_be_visible()
    expect(product.quantity()).to_have_value("1")

    expect(product.increase_quantity_button()).to_be_enabled()

    # Increase quantity from 1 to 2.
    product.increase_quantity()
    expect(product.quantity()).to_have_value("2")

    # Increase quantity from 2 to 3.
    product.increase_quantity()
    expect(product.quantity()).to_have_value("3")

    # Decrease quantity from 3 to 2.
    product.decrease_quantity()
    expect(product.quantity()).to_have_value("2")

    # Decrease quantity from 2 to 1.
    product.decrease_quantity()
    expect(product.quantity()).to_have_value("1")

    # Verify quantity cannot decrease below 1.
    decrease_button = product.decrease_quantity_button()

    if decrease_button.is_enabled():
        product.decrease_quantity()
        expect(product.quantity()).to_have_value("1")
    else:
        expect(decrease_button).to_be_disabled()


@pytest.mark.ui
@pytest.mark.regression
def test_product_out_of_stock_purchase_controls_disabled(
    page,
    app_config,
    out_of_stock_product,
):
    """
    Objective: Verify purchase controls for an out-of-stock product.

    Precondition:
    An out-of-stock product is selected dynamically.

    Expected Result:
    Out-of-stock label is visible.
    Quantity and purchase controls are disabled.
    """
    product = create_product_page(page, app_config)

    product.open(out_of_stock_product["id"])

    expect(product.product_name()).to_be_visible()

    expect(product.out_of_stock_badge()).to_be_visible()
    expect(product.out_of_stock_badge()).to_have_text("Out of stock")

    expect(product.quantity()).to_be_disabled()
    expect(product.increase_quantity_button()).to_be_disabled()
    expect(product.decrease_quantity_button()).to_be_disabled()
    expect(product.add_to_cart_button()).to_be_disabled()
