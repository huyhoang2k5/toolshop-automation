import pytest
from playwright.sync_api import expect

from pages.contact_page import ContactPage
from utils.data_loader import load_contact_data


@pytest.mark.ui
@pytest.mark.regression
def test_contact_form_empty_submission_displays_required_errors(page, app_config):
    '''Objective: verify contact form required-field validation. Precondition: empty contact form. Expected Result: validation alerts appear for required fields and no success message shows.'''
    contact = ContactPage(page, app_config['base_url'], app_config['route_prefix'])
    contact.open()
    expect(contact.first_name_input()).to_be_visible()
    expect(contact.subject_select()).to_be_visible()
    expect(contact.message_input()).to_be_visible()
    expect(contact.submit_button()).to_be_visible()

    contact.submit()
    expect(contact.subject_error()).to_be_visible()
    expect(contact.subject_error()).to_have_text('Subject is required')
    expect(contact.message_error()).to_be_visible()
    expect(contact.message_error()).to_have_text('Message is required')
    expect(contact.success_message()).to_have_count(0)


@pytest.mark.ui
@pytest.mark.smoke
def test_contact_form_valid_submission_with_empty_attachment_succeeds(page, app_config, tmp_path):
    '''Objective: verify valid contact form submission with a 0-byte file attachment. Precondition: contact page open and valid 0-byte temp file created. Expected Result: file attaches, form submits and confirmation alert is displayed.'''
    contact = ContactPage(page, app_config['base_url'], app_config['route_prefix'])
    data = load_contact_data()
    attachment_file = tmp_path / 'empty-attachment.txt'
    attachment_file.write_bytes(b'')
    assert attachment_file.stat().st_size == 0

    contact.open()
    expect(contact.submit_button()).to_be_visible()
    contact.fill_form(
        first_name=data['first_name'],
        last_name=data['last_name'],
        email=data['email'],
        subject=data['subject'],
        message=data['message'],
    )
    contact.upload_file(str(attachment_file))
    assert contact.selected_attachment_name() == attachment_file.name

    contact.submit()
    expect(contact.success_message()).to_be_visible(timeout=10000)
    expect(contact.success_message()).to_contain_text(
        'Thanks for your message! We will contact you shortly.'
    )
