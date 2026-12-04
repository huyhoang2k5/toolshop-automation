from playwright.sync_api import Locator

from pages.base_page import BasePage


class HomePage(BasePage):
    """Page object for the Toolshop catalog home page."""

    SEARCH_INPUT = 'search-query'
    SEARCH_BUTTON = 'search-submit'
    SEARCH_RESET = 'search-reset'
    SEARCH_CAPTION = 'search-caption'
    SEARCH_TERM = 'search-term'
    SEARCH_RESULT_COUNT = 'search-result-count'
    NO_RESULTS = 'no-results'
    PRODUCT_CARD_PREFIX = 'product-'
    PRODUCT_NAME = 'product-name'
    PRODUCT_PRICE = 'product-price'
    SORT_SELECT = 'sort'
    MIN_PRICE_SLIDER = 'ngx-slider'
    MAX_PRICE_SLIDER = 'ngx-slider-max'
    CATALOG_CONTAINER = '.col-md-9'
    LOADING_SKELETONS = '.skeleton, .spinner-border'
    PAGINATION_ITEMS = 'ul.pagination li'

    def open(self):
        return self.navigate()

    def search_input(self) -> Locator:
        return self.page.get_by_test_id(self.SEARCH_INPUT)

    def search(self, keyword: str) -> None:
        self.search_input().fill(keyword)
        self.page.get_by_test_id(self.SEARCH_BUTTON).click()

    def reset_search(self) -> None:
        self.page.get_by_test_id(self.SEARCH_RESET).click()

    def search_caption(self) -> Locator:
        return self.page.get_by_test_id(self.SEARCH_CAPTION)

    def search_term(self) -> Locator:
        return self.page.get_by_test_id(self.SEARCH_TERM)

    def search_result_count(self) -> Locator:
        return self.page.get_by_test_id(self.SEARCH_RESULT_COUNT)

    def no_results_message(self) -> Locator:
        return self.page.get_by_test_id(self.NO_RESULTS)

    def catalog_container(self) -> Locator:
        return self.page.locator(self.CATALOG_CONTAINER)

    def loading_skeletons(self) -> Locator:
        return self.page.locator(self.LOADING_SKELETONS)

    def pagination_items(self) -> Locator:
        return self.page.locator(self.PAGINATION_ITEMS)

    def sort_select(self) -> Locator:
        return self.page.get_by_test_id(self.SORT_SELECT)

    def product_cards(self) -> Locator:
        return self.page.locator(f'a[data-test^="{self.PRODUCT_CARD_PREFIX}"]')

    def product_names(self) -> Locator:
        return self.page.get_by_test_id(self.PRODUCT_NAME)

    def product_prices(self) -> Locator:
        return self.page.get_by_test_id(self.PRODUCT_PRICE)

    def sort_by(self, value: str) -> None:
        self.sort_select().select_option(value)

    def open_first_product(self) -> None:
        self.product_cards().first.click()

    def open_product_by_id(self, product_id: str | int) -> None:
        self.page.get_by_test_id(f'{self.PRODUCT_CARD_PREFIX}{product_id}').click()

    def min_price_slider(self) -> Locator:
        return self.page.get_by_role('slider', name=self.MIN_PRICE_SLIDER, exact=True)

    def max_price_slider(self) -> Locator:
        return self.page.get_by_role('slider', name=self.MAX_PRICE_SLIDER, exact=True)

    def adjust_min_price(self, key: str) -> None:
        self.min_price_slider().press(key)

    def adjust_max_price(self, key: str) -> None:
        self.max_price_slider().press(key)
