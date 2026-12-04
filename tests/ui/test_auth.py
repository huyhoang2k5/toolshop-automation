import re
import pytest
from playwright.sync_api import expect

from pages.account_page import AccountPage
from pages.login_page import LoginPage
from utils.data_factory import build_invalid_login_payload, generate_strong_password


@pytest.mark.ui
@pytest.mark.smoke
def test_auth_login_valid_credentials_account_displayed(page, app_config, user_factory):
    '''Objective: verify UI login with valid credentials. Precondition: isolated registered customer account. Expected Result: user is redirected to account page with My account heading visible.'''
    user = user_factory()
    login = LoginPage(page, app_config['base_url'], app_config['route_prefix'])
    account = AccountPage(page, app_config['base_url'], app_config['route_prefix'])

    login.open()
    login.login(user['email'], user['password'])
    expect(page).to_have_url(re.compile(r'/account/?$'), timeout=20000)
    expect(account.heading()).to_be_visible()
    expect(account.heading()).to_have_text('My account', ignore_case=True)
    expect(account.account_menu()).to_be_visible()


@pytest.mark.ui
@pytest.mark.regression
@pytest.mark.parametrize('scenario', ['nonexistent-email', 'wrong-password'])
def test_auth_login_invalid_credentials_error_displayed(page, app_config, user_factory, scenario):
    '''Objective: verify UI login rejection on invalid credentials. Precondition: unauthenticated browser session. Expected Result: error alert displays and browser remains on login page.'''
    login = LoginPage(page, app_config['base_url'], app_config['route_prefix'])
    if scenario == 'wrong-password':
        isolated_user = user_factory()
        email = isolated_user['email']
        password = generate_strong_password()
    else:
        creds = build_invalid_login_payload()
        email = creds['email']
        password = creds['password']

    login.open()
    login.login(email, password)
    expect(login.error_message()).to_be_visible()
    expect(login.error_message()).to_contain_text('Invalid email or password')
    expect(page).to_have_url(re.compile(r'/auth/login/?$'))


@pytest.mark.ui
@pytest.mark.regression
def test_auth_logout_clears_session_and_redirects_to_login(isolated_authenticated_page, app_config):
    '''Objective: verify logout clears browser authentication state. Precondition: isolated authenticated browser session. Expected Result: user returns to login page, Sign in reappears, and direct /account access redirects back to login.'''
    page, _ = isolated_authenticated_page
    account = AccountPage(page, app_config['base_url'], app_config['route_prefix'])

    expect(account.heading()).to_be_visible()
    account.logout()
    expect(page).to_have_url(re.compile(r'/auth/login/?$'), timeout=15000)
    expect(account.sign_in_link()).to_be_visible()

    account.open()
    expect(page).to_have_url(re.compile(r'/auth/login/?$'), timeout=15000)
    expect(account.sign_in_link()).to_be_visible()
