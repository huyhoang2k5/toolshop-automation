from playwright.sync_api import Locator

from pages.base_page import BasePage


class ContactPage(BasePage):
    """Page object for the Toolshop customer contact form."""

    FIRST_NAME = 'first-name'
    LAST_NAME = 'last-name'
    EMAIL = 'email'
    SUBJECT = 'subject'
    MESSAGE = 'message'
    ATTACHMENT = 'attachment'
    SUBMIT = 'contact-submit'
    SUCCESS_ALERT = 'div.alert.alert-success'
    VALIDATION_ERRORS = '[data-test$="-error"]'
    FIRST_NAME_ERROR = 'first-name-error'
    LAST_NAME_ERROR = 'last-name-error'
    EMAIL_ERROR = 'email-error'
    SUBJECT_ERROR = 'subject-error'
    MESSAGE_ERROR = 'message-error'

    def open(self):
        return self.navigate('/contact')

    def first_name_input(self) -> Locator:
        return self.page.get_by_test_id(self.FIRST_NAME)

    def last_name_input(self) -> Locator:
        return self.page.get_by_test_id(self.LAST_NAME)

    def email_input(self) -> Locator:
        return self.page.get_by_test_id(self.EMAIL)

    def subject_select(self) -> Locator:
        return self.page.get_by_test_id(self.SUBJECT)

    def message_input(self) -> Locator:
        return self.page.get_by_test_id(self.MESSAGE)

    def attachment_input(self) -> Locator:
        return self.page.get_by_test_id(self.ATTACHMENT)

    def submit_button(self) -> Locator:
        return self.page.get_by_test_id(self.SUBMIT)

    def fill_form(
        self,
        first_name: str,
        last_name: str,
        email: str,
        subject: str,
        message: str,
    ) -> None:
        self.first_name_input().fill(first_name)
        self.last_name_input().fill(last_name)
        self.email_input().fill(email)
        self.subject_select().select_option(label=subject)
        self.message_input().fill(message)

    def upload_file(self, file_path: str) -> None:
        self.attachment_input().set_input_files(file_path)

    def selected_attachment_name(self) -> str:
        return self.attachment_input().evaluate(
            'el => el.files && el.files.length > 0 ? el.files[0].name : ""'
        )

    def submit(self) -> None:
        self.submit_button().click()

    def success_message(self) -> Locator:
        return self.page.locator(self.SUCCESS_ALERT)

    def validation_errors(self) -> Locator:
        return self.page.locator(self.VALIDATION_ERRORS)

    def subject_error(self) -> Locator:
        return self.page.get_by_test_id(self.SUBJECT_ERROR)

    def message_error(self) -> Locator:
        return self.page.get_by_test_id(self.MESSAGE_ERROR)
