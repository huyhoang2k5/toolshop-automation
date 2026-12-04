from playwright.sync_api import Locator

from pages.base_page import BasePage


class ProductPage(BasePage):
    """Page object for the Toolshop product detail page."""

    PRODUCT_NAME = 'product-name'
    PRODUCT_PRICE = 'unit-price'
    PRODUCT_DESCRIPTION = 'product-description'
    QUANTITY = 'quantity'
    INCREASE_QUANTITY = 'increase-quantity'
    DECREASE_QUANTITY = 'decrease-quantity'
    ADD_TO_CART = 'add-to-cart'
    OUT_OF_STOCK = 'out-of-stock'

    def open(self, product_id: str | int):
        return self.navigate(f'/product/{product_id}')

    def product_name(self) -> Locator:
        return self.page.get_by_test_id(self.PRODUCT_NAME)

    def product_price(self) -> Locator:
        return self.page.get_by_test_id(self.PRODUCT_PRICE)

    def product_description(self) -> Locator:
        return self.page.get_by_test_id(self.PRODUCT_DESCRIPTION)

    def quantity(self) -> Locator:
        return self.page.get_by_test_id(self.QUANTITY)

    def set_quantity(self, value: int) -> None:
        self.quantity().fill(str(value))

    def increase_quantity_button(self) -> Locator:
        return self.page.get_by_test_id(self.INCREASE_QUANTITY)

    def decrease_quantity_button(self) -> Locator:
        return self.page.get_by_test_id(self.DECREASE_QUANTITY)

    def add_to_cart_button(self) -> Locator:
        return self.page.get_by_test_id(self.ADD_TO_CART)

    def out_of_stock_badge(self) -> Locator:
        return self.page.get_by_test_id(self.OUT_OF_STOCK)

    def increase_quantity(self) -> None:
        self.increase_quantity_button().click()

    def decrease_quantity(self) -> None:
        self.decrease_quantity_button().click()

    def add_to_cart(self) -> None:
        self.add_to_cart_button().click()
