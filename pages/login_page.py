from playwright.sync_api import Locator

from pages.base_page import BasePage


class LoginPage(BasePage):
    """Page object for the Toolshop customer login page."""

    EMAIL_INPUT = 'email'
    PASSWORD_INPUT = 'password'
    LOGIN_BUTTON = 'login-submit'
    LOGIN_ERROR = 'login-error'
    REGISTER_LINK = 'register-link'
    FORGOT_PASSWORD_LINK = 'forgot-password-link'
    NAV_SIGN_IN = 'nav-sign-in'

    def open(self):
        return self.navigate('/auth/login')

    def email_input(self) -> Locator:
        return self.page.get_by_test_id(self.EMAIL_INPUT)

    def password_input(self) -> Locator:
        return self.page.get_by_test_id(self.PASSWORD_INPUT)

    def login_button(self) -> Locator:
        return self.page.get_by_test_id(self.LOGIN_BUTTON)

    def login(self, email: str, password: str) -> None:
        email_field = self.email_input()
        email_field.wait_for(state='visible')
        email_field.fill(email)
        self.password_input().fill(password)
        self.login_button().click()

    def error_message(self) -> Locator:
        return self.page.get_by_test_id(self.LOGIN_ERROR)

    def open_registration(self) -> None:
        self.page.get_by_test_id(self.REGISTER_LINK).click()

    def sign_in_link(self) -> Locator:
        return self.page.get_by_test_id(self.NAV_SIGN_IN)
