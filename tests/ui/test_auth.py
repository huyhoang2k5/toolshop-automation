
import re

import pytest
from playwright.sync_api import expect

from pages.account_page import AccountPage
from pages.login_page import LoginPage
from utils.data_factory import (
    build_invalid_login_payload,
    generate_strong_password,
)


@pytest.mark.ui
@pytest.mark.smoke
def test_auth_login_valid_credentials_account_displayed(
    page, app_config, user_factory
):
    """
    Objective:
        Verify that a user can log in with valid credentials.

    Precondition:
        An isolated registered customer account is available.

    Expected Result:
        The user is redirected to the account page.
        The My account heading and account menu are visible.
    """
    user = user_factory()

    login = LoginPage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )
    account = AccountPage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    # Open login page and submit valid credentials.
    login.open()
    login.login(user["email"], user["password"])

    # Verify successful authentication and redirection.
    expect(page).to_have_url(
        re.compile(r"/account/?$"),
        timeout=20000,
    )
    expect(account.heading()).to_be_visible()
    expect(account.heading()).to_have_text(
        "My account",
        ignore_case=True,
    )
    expect(account.account_menu()).to_be_visible()


@pytest.mark.ui
@pytest.mark.regression
@pytest.mark.parametrize(
    "scenario",
    [
        "nonexistent-email",
        "wrong-password",
    ],
)
def test_auth_login_invalid_credentials_error_displayed(
    page, app_config, user_factory, scenario
):
    """
    Objective:
        Verify that login is rejected when credentials are invalid.

    Precondition:
        The browser session is unauthenticated.

    Test Scenarios:
        - nonexistent-email: Use an email that does not belong to an account.
        - wrong-password: Use a registered email with an incorrect password.

    Expected Result:
        An invalid-credentials error is displayed.
        The user remains on the login page.
    """
    login = LoginPage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    # Prepare invalid credentials for each scenario.
    if scenario == "wrong-password":
        isolated_user = user_factory()
        email = isolated_user["email"]
        password = generate_strong_password()
    else:
        credentials = build_invalid_login_payload()
        email = credentials["email"]
        password = credentials["password"]

    # Submit invalid credentials.
    login.open()
    login.login(email, password)

    # Verify that authentication is rejected.
    expect(login.error_message()).to_be_visible()
    expect(login.error_message()).to_contain_text(
        "Invalid email or password"
    )
    expect(page).to_have_url(
        re.compile(r"/auth/login/?$")
    )


@pytest.mark.ui
@pytest.mark.regression
def test_auth_logout_clears_session_and_redirects_to_login(
    isolated_authenticated_page, app_config
):
    """
    Objective:
        Verify that logging out clears the authenticated session.

    Precondition:
        An isolated authenticated browser session is available.

    Expected Result:
        The user is redirected to the login page after logout.
        The Sign in link becomes visible.
        Direct access to the account page redirects to login.
    """
    page, _ = isolated_authenticated_page

    account = AccountPage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    # Verify that the user is authenticated.
    expect(account.heading()).to_be_visible()

    # Log out and verify redirection.
    account.logout()

    expect(page).to_have_url(
        re.compile(r"/auth/login/?$"),
        timeout=15000,
    )
    expect(account.sign_in_link()).to_be_visible()

    # Verify that protected account pages require authentication.
    account.open()

    expect(page).to_have_url(
        re.compile(r"/auth/login/?$"),
        timeout=15000,
    )
    expect(account.sign_in_link()).to_be_visible()
