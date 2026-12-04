from playwright.sync_api import Locator

from pages.base_page import BasePage


class AccountPage(BasePage):
    """Page object for the customer account and profile pages."""

    PAGE_TITLE = 'page-title'
    NAV_MENU = 'nav-menu'
    NAV_USER_MENU = 'nav-user-menu'
    PROFILE_LINK = 'nav-profile'
    SIGN_OUT = 'nav-sign-out'
    NAV_SIGN_IN = 'nav-sign-in'
    PROFILE_FIRST_NAME = 'first-name'
    PROFILE_LAST_NAME = 'last-name'
    PROFILE_EMAIL = 'email'

    def open(self):
        return self.navigate('/account')

    def heading(self) -> Locator:
        return self.page.get_by_test_id(self.PAGE_TITLE)

    def account_menu(self) -> Locator:
        # PROD renders 'nav-menu'; BUGGY renders 'nav-user-menu'.
        return self.page.get_by_test_id(self.NAV_MENU).or_(
            self.page.get_by_test_id(self.NAV_USER_MENU)
        )

    def sign_in_link(self) -> Locator:
        return self.page.get_by_test_id(self.NAV_SIGN_IN)

    def open_profile(self) -> None:
        self.page.get_by_test_id(self.PROFILE_LINK).click()

    def profile_first_name(self) -> Locator:
        return self.page.get_by_test_id(self.PROFILE_FIRST_NAME)

    def profile_last_name(self) -> Locator:
        return self.page.get_by_test_id(self.PROFILE_LAST_NAME)

    def profile_email(self) -> Locator:
        return self.page.get_by_test_id(self.PROFILE_EMAIL)

    def logout(self) -> None:
        self.account_menu().click()
        self.page.get_by_test_id(self.SIGN_OUT).click()
