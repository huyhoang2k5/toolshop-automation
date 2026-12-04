import re
import pytest
from playwright.sync_api import expect

from pages.account_page import AccountPage


@pytest.mark.ui
@pytest.mark.smoke
def test_account_saved_session_access_granted(authenticated_page, app_config):
    '''Objective: verify session reuse via storage state. Precondition: saved authentication state. Expected Result: account page is accessible without logging in again.'''
    account = AccountPage(authenticated_page, app_config['base_url'], app_config['route_prefix'])
    account.open()
    expect(account.heading()).to_be_visible()
    expect(account.heading()).to_have_text('My account', ignore_case=True)


@pytest.mark.ui
@pytest.mark.regression
def test_account_profile_displays_registered_user_details(authenticated_page, app_config, registered_user):
    '''Objective: verify profile page displays registered customer details. Precondition: authenticated customer session. Expected Result: first name, last name and email inputs match registered account data.'''
    account = AccountPage(authenticated_page, app_config['base_url'], app_config['route_prefix'])
    account.open()
    expect(account.heading()).to_be_visible()
    account.open_profile()
    expect(authenticated_page).to_have_url(re.compile(r'/account/profile/?$'))
    expect(account.profile_email()).to_have_value(registered_user['email'], timeout=10000)
    expect(account.profile_first_name()).to_have_value(registered_user['first_name'])
    expect(account.profile_last_name()).to_have_value(registered_user['last_name'])
