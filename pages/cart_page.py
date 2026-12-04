from playwright.sync_api import Locator

from pages.base_page import BasePage


class CartPage(BasePage):
    """Page object for the Toolshop shopping cart step."""

    CART_LINK = 'nav-cart'
    CART_QUANTITY = 'cart-quantity'
    PRODUCT_TITLE = 'product-title'
    PRODUCT_QUANTITY = 'product-quantity'
    PRODUCT_PRICE = 'product-price'
    LINE_PRICE = 'line-price'
    CART_TOTAL = 'cart-total'
    PROCEED_CHECKOUT = 'proceed-1'
    CONTINUE_SHOPPING = 'continue-shopping'
    CART_ROWS = 'tbody tr'
    REMOVE_BUTTON = 'a.btn-danger'
    EMPTY_CART_TEXT = 'The cart is empty. Nothing to display.'

    def open(self) -> None:
        self.page.get_by_test_id(self.CART_LINK).click()

    def product_names(self) -> Locator:
        return self.page.get_by_test_id(self.PRODUCT_TITLE)

    def rows(self) -> Locator:
        return self.page.locator(self.CART_ROWS)

    def quantity(self, index: int = 0) -> Locator:
        return self.page.get_by_test_id(self.PRODUCT_QUANTITY).nth(index)

    def update_quantity(self, value: int, index: int = 0) -> None:
        field = self.quantity(index)
        field.fill(str(value))
        field.press('Tab')

    def remove_product(self, index: int = 0) -> None:
        self.rows().nth(index).locator(self.REMOVE_BUTTON).click()

    def product_prices(self) -> Locator:
        return self.page.get_by_test_id(self.PRODUCT_PRICE)

    def line_prices(self) -> Locator:
        return self.page.get_by_test_id(self.LINE_PRICE)

    def total(self) -> Locator:
        return self.page.get_by_test_id(self.CART_TOTAL)

    def cart_badge(self) -> Locator:
        return self.page.get_by_test_id(self.CART_QUANTITY)

    def empty_cart_message(self) -> Locator:
        return self.page.get_by_text(self.EMPTY_CART_TEXT)

    def proceed_to_checkout(self) -> None:
        self.page.get_by_test_id(self.PROCEED_CHECKOUT).click()

    def continue_shopping(self) -> None:
        self.page.get_by_test_id(self.CONTINUE_SHOPPING).click()
