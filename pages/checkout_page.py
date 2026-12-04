from playwright.sync_api import Locator

from pages.base_page import BasePage


class CheckoutPage(BasePage):
    """Page object for multi-step checkout sign-in, billing address, payment, and confirmation."""

    SIGN_IN_EMAIL = 'email'
    SIGN_IN_PASSWORD = 'password'
    SIGN_IN_SUBMIT = 'login-submit'
    SIGN_IN_ALREADY_LOGGED_IN_TEXT = 'already logged in'
    PROCEED_SIGN_IN = 'proceed-2'
    PROCEED_ADDRESS = 'proceed-3'
    COUNTRY = 'country'
    POSTAL_CODE = 'postal_code'
    POSTCODE_ALT = 'postcode'
    HOUSE_NUMBER = 'house_number'
    POSTCODE_LOOKUP_LOADING = 'postcode-lookup-loading'
    STREET = 'street'
    ADDRESS_ALT = 'address'
    CITY = 'city'
    STATE = 'state'
    PAYMENT_METHOD = 'payment-method'
    BANK_NAME = 'bank_name'
    ACCOUNT_NAME = 'account_name'
    ACCOUNT_NAME_ALT = 'account-name'
    ACCOUNT_NUMBER = 'account_number'
    ACCOUNT_NUMBER_ALT = 'account-number'
    FINISH_BUTTON = 'finish'
    PAYMENT_SUCCESS = 'payment-success-message'
    PAYMENT_SUCCESS_FALLBACK = '.alert.alert-success .help-block:not([data-test])'
    ORDER_CONFIRMATION = '#order-confirmation'
    ORDER_INVOICE_NUMBER = '#order-confirmation span'

    def email_input(self) -> Locator:
        return self.page.get_by_test_id(self.SIGN_IN_EMAIL)

    def password_input(self) -> Locator:
        return self.page.get_by_test_id(self.SIGN_IN_PASSWORD)

    def login_submit_button(self) -> Locator:
        return self.page.get_by_test_id(self.SIGN_IN_SUBMIT)

    def logged_in_message(self) -> Locator:
        return self.page.get_by_text(self.SIGN_IN_ALREADY_LOGGED_IN_TEXT)

    def proceed_sign_in_button(self) -> Locator:
        return self.page.get_by_test_id(self.PROCEED_SIGN_IN)

    def sign_in(self, email: str, password: str) -> None:
        self.email_input().fill(email)
        self.password_input().fill(password)
        self.login_submit_button().click()

    def proceed_from_sign_in(self) -> None:
        self.proceed_sign_in_button().click()

    def country_field(self) -> Locator:
        return self.page.get_by_test_id(self.COUNTRY)

    def postal_code_input(self) -> Locator:
        return self.page.get_by_test_id(self.POSTAL_CODE).or_(
            self.page.get_by_test_id(self.POSTCODE_ALT)
        )

    def house_number_input(self) -> Locator:
        return self.page.get_by_test_id(self.HOUSE_NUMBER)

    def postcode_lookup_loading(self) -> Locator:
        return self.page.get_by_test_id(self.POSTCODE_LOOKUP_LOADING)

    def street_input(self) -> Locator:
        return self.page.get_by_test_id(self.STREET).or_(
            self.page.get_by_test_id(self.ADDRESS_ALT)
        )

    def city_input(self) -> Locator:
        return self.page.get_by_test_id(self.CITY)

    def state_input(self) -> Locator:
        return self.page.get_by_test_id(self.STATE)

    def proceed_address_button(self) -> Locator:
        return self.page.get_by_test_id(self.PROCEED_ADDRESS)

    def fill_address(
        self,
        *,
        street: str,
        city: str,
        state: str,
        country_code: str,
        country_name: str,
        postal_code: str,
        house_number: str = '',
    ) -> dict[str, str]:
        """Populate checkout billing address fields, reconciling server postcode auto-fill when active."""
        country = self.country_field()
        country.wait_for(state='visible')
        tag_name = country.evaluate('el => el.tagName.toLowerCase()')

        if tag_name == 'select':
            house_field = self.house_number_input()
            if house_number and house_field.count() > 0:
                if self.postal_code_input().input_value().strip() != postal_code:
                    self.postal_code_input().fill(postal_code)

                lookup_data: dict = {}
                needs_house_fill = house_field.input_value().strip() != house_number
                needs_country_select = country.input_value().strip() != country_code
                lookup_predicate = (
                    lambda response: '/postcode-lookup' in response.url
                    and f'country={country_code}' in response.url
                    and f'postcode={postal_code}' in response.url
                    and f'house_number={house_number}' in response.url
                )

                if needs_country_select and not needs_house_fill:
                    with self.page.expect_response(lookup_predicate) as lookup_response_info:
                        country.select_option(country_code)
                    lookup_resp = lookup_response_info.value
                elif needs_house_fill:
                    if needs_country_select:
                        country.select_option(country_code)
                    with self.page.expect_response(lookup_predicate) as lookup_response_info:
                        house_field.fill(house_number)
                    lookup_resp = lookup_response_info.value
                else:
                    lookup_resp = None

                if lookup_resp is not None:
                    try:
                        parsed = lookup_resp.json() if lookup_resp.ok else {}
                        if isinstance(parsed, dict):
                            lookup_data = parsed
                    except Exception:
                        lookup_data = {}

                loading = self.postcode_lookup_loading()
                if loading.count() > 0:
                    loading.wait_for(state='hidden')

                # Wait/reconcile with server-resolved fields; only fill defaults if left empty.
                lookup_street = str(lookup_data.get('street') or '').strip()
                lookup_city = str(lookup_data.get('city') or '').strip()
                lookup_state = str(lookup_data.get('state') or '').strip()
                current_street = lookup_street or self.street_input().input_value().strip()
                current_city = lookup_city or self.city_input().input_value().strip()
                current_state = lookup_state or self.state_input().input_value().strip()
                if not current_street:
                    self.street_input().fill(street)
                    current_street = street
                if not current_city:
                    self.city_input().fill(city)
                    current_city = city
                if not current_state:
                    self.state_input().fill(state)
                    current_state = state
                return {
                    'postal_code': postal_code,
                    'street': current_street,
                    'city': current_city,
                    'state': current_state,
                }

            country.select_option(country_code)
            self.postal_code_input().fill(postal_code)
            resolved_street = street
        else:
            country.fill(country_name)
            self.postal_code_input().fill(postal_code)
            resolved_street = f'{street} {house_number}'.strip() if house_number else street

        self.street_input().fill(resolved_street)
        self.city_input().fill(city)
        self.state_input().fill(state)
        return {
            'postal_code': postal_code,
            'street': resolved_street,
            'city': city,
            'state': state,
        }

    def proceed_from_address(self) -> None:
        self.proceed_address_button().click()

    def payment_method_select(self) -> Locator:
        return self.page.get_by_test_id(self.PAYMENT_METHOD)

    def bank_name_input(self) -> Locator:
        return self.page.get_by_test_id(self.BANK_NAME)

    def account_name_input(self) -> Locator:
        return self.page.get_by_test_id(self.ACCOUNT_NAME).or_(
            self.page.get_by_test_id(self.ACCOUNT_NAME_ALT)
        )

    def account_number_input(self) -> Locator:
        return self.page.get_by_test_id(self.ACCOUNT_NUMBER).or_(
            self.page.get_by_test_id(self.ACCOUNT_NUMBER_ALT)
        )

    def select_payment(self, method_label: str) -> None:
        self.payment_method_select().select_option(label=method_label)

    def fill_bank_transfer_details(
        self, bank_name: str, account_name: str, account_number: str
    ) -> None:
        if self.bank_name_input().count() > 0:
            self.bank_name_input().fill(bank_name)
        self.account_name_input().fill(account_name)
        self.account_number_input().fill(account_number)

    def finish_button(self) -> Locator:
        return self.page.get_by_test_id(self.FINISH_BUTTON)

    def finish(self) -> None:
        self.finish_button().click()

    def success_message(self) -> Locator:
        return self.page.get_by_test_id(self.PAYMENT_SUCCESS).or_(
            self.page.locator(self.PAYMENT_SUCCESS_FALLBACK)
        )

    def order_confirmation(self) -> Locator:
        return self.page.locator(self.ORDER_CONFIRMATION)

    def invoice_number(self) -> Locator:
        return self.page.locator(self.ORDER_INVOICE_NUMBER)
