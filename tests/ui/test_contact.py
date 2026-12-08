
import pytest
from playwright.sync_api import expect

from pages.contact_page import ContactPage
from utils.data_loader import load_contact_data


def create_contact_page(page, app_config):
    """Create a ContactPage using the current application configuration."""
    return ContactPage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )


@pytest.mark.ui
@pytest.mark.regression
def test_contact_form_empty_submission_displays_required_errors(
    page, app_config
):
    """
    Objective:
        Verify required-field validation when submitting an empty contact form.

    Precondition:
        The contact form is open and all fields are empty.

    Expected Result:
        Required-field validation errors are displayed.
        No success message is shown.
    """
    contact = create_contact_page(page, app_config)

    # Open the contact form and verify its main elements.
    contact.open()

    expect(contact.first_name_input()).to_be_visible()
    expect(contact.subject_select()).to_be_visible()
    expect(contact.message_input()).to_be_visible()
    expect(contact.submit_button()).to_be_visible()

    # Submit the form without entering any information.
    contact.submit()

    # Verify required-field validation messages.
    expect(contact.subject_error()).to_be_visible()
    expect(contact.subject_error()).to_have_text("Subject is required")

    expect(contact.message_error()).to_be_visible()
    expect(contact.message_error()).to_have_text("Message is required")

    # Verify that submission was not successful.
    expect(contact.success_message()).to_have_count(0)


@pytest.mark.ui
@pytest.mark.smoke
def test_contact_form_valid_submission_with_empty_attachment_succeeds(
    page, app_config, tmp_path
):
    """
    Objective:
        Verify successful contact form submission with an empty file attachment.

    Precondition:
        Valid contact information and a temporary zero-byte attachment
        are available.

    Expected Result:
        The attachment is selected successfully.
        The form is submitted and a confirmation message is displayed.
    """
    contact = create_contact_page(page, app_config)
    data = load_contact_data()

    # Create a temporary empty attachment file.
    attachment_file = tmp_path / "empty-attachment.txt"
    attachment_file.write_bytes(b"")

    assert attachment_file.stat().st_size == 0, (
        "The test attachment must be an empty file."
    )

    # Open the contact page and fill in valid information.
    contact.open()

    expect(contact.submit_button()).to_be_visible()

    contact.fill_form(
        first_name=data["first_name"],
        last_name=data["last_name"],
        email=data["email"],
        subject=data["subject"],
        message=data["message"],
    )

    # Upload the empty attachment.
    contact.upload_file(str(attachment_file))

    assert contact.selected_attachment_name() == attachment_file.name, (
        "The selected attachment name does not match the uploaded file."
    )

    # Submit the contact form.
    contact.submit()

    # Verify successful submission.
    expect(contact.success_message()).to_be_visible(timeout=10000)

    expect(contact.success_message()).to_contain_text(
        "Thanks for your message! We will contact you shortly."
    )
