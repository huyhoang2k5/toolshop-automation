import pytest
from playwright.sync_api import expect

from pages.home_page import HomePage
from pages.product_page import ProductPage
from utils.data_factory import parse_price


@pytest.mark.ui
@pytest.mark.smoke
def test_product_detail_selected_product_information_matches(page, app_config):
    '''Objective: verify product details match catalog card. Precondition: available catalog. Expected Result: product name, price, non-empty description and default quantity 1.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])
    home.open()
    expect(home.product_names().first).to_be_visible()
    expect(home.product_prices().first).to_be_visible()
    expected_name = home.product_names().first.inner_text().strip()
    expected_price = parse_price(home.product_prices().first.inner_text())
    home.open_first_product()
    expect(product.product_name()).to_have_text(expected_name)
    expect(product.product_price()).to_be_visible()
    assert parse_price(product.product_price().inner_text()) == expected_price
    expect(product.product_description()).to_be_visible()
    assert product.product_description().inner_text().strip()
    expect(product.quantity()).to_have_value('1')


@pytest.mark.ui
@pytest.mark.regression
def test_product_quantity_increase_decrease_value_updated(page, app_config, in_stock_product):
    '''Objective: verify quantity controls on an in-stock product. Precondition: dynamically selected in-stock non-rental product. Expected Result: quantity increments, decrements and never drops below 1.'''
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])
    product.open(in_stock_product['id'])
    expect(product.product_name()).to_be_visible()
    expect(product.quantity()).to_have_value('1')
    expect(product.increase_quantity_button()).to_be_enabled()
    product.increase_quantity()
    expect(product.quantity()).to_have_value('2')
    product.increase_quantity()
    expect(product.quantity()).to_have_value('3')
    product.decrease_quantity()
    expect(product.quantity()).to_have_value('2')
    product.decrease_quantity()
    expect(product.quantity()).to_have_value('1')
    if product.decrease_quantity_button().is_enabled():
        product.decrease_quantity()
    expect(product.quantity()).to_have_value('1')


@pytest.mark.ui
@pytest.mark.regression
def test_product_out_of_stock_purchase_controls_disabled(page, app_config, out_of_stock_product):
    '''Objective: verify out-of-stock product state. Precondition: dynamically selected out-of-stock product. Expected Result: out-of-stock label visible and quantity/add-to-cart controls disabled.'''
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])
    product.open(out_of_stock_product['id'])
    expect(product.product_name()).to_be_visible()
    expect(product.out_of_stock_badge()).to_be_visible()
    expect(product.out_of_stock_badge()).to_have_text('Out of stock')
    expect(product.add_to_cart_button()).to_be_disabled()
    expect(product.increase_quantity_button()).to_be_disabled()
    expect(product.decrease_quantity_button()).to_be_disabled()
    expect(product.quantity()).to_be_disabled()
