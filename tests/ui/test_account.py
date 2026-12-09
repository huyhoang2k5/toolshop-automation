
import re

import pytest
from playwright.sync_api import expect

from pages.account_page import AccountPage


def create_account_page(page, app_config):
    """Create an AccountPage using the current application configuration."""
    return AccountPage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )


@pytest.mark.ui
@pytest.mark.smoke
def test_account_saved_session_access_granted(
    authenticated_page, app_config
):
    """
    Objective:
        Verify that a previously saved authentication state can be reused.

    Precondition:
        A valid saved authentication state is available.

    Expected Result:
        The account page is accessible without logging in again.
        The My account heading is displayed.
    """
    account = create_account_page(authenticated_page, app_config)

    # Open the account page using the saved authentication state.
    account.open()

    # Verify that access is granted.
    expect(account.heading()).to_be_visible()
    expect(account.heading()).to_have_text(
        "My account",
        ignore_case=True,
    )


@pytest.mark.ui
@pytest.mark.regression
def test_account_profile_displays_registered_user_details(
    authenticated_page, app_config, registered_user
):
    """
    Objective:
        Verify that the profile page displays the registered user's details.

    Precondition:
        An authenticated customer session and registered user data
        are available.

    Expected Result:
        The profile page displays the correct first name, last name,
        and email address.
    """
    account = create_account_page(authenticated_page, app_config)

    # Open the account page and navigate to the profile.
    account.open()

    expect(account.heading()).to_be_visible()

    account.open_profile()

    # Verify profile page navigation.
    expect(authenticated_page).to_have_url(
        re.compile(r"/account/profile/?$")
    )

    # Verify registered user information.
    expect(account.profile_email()).to_have_value(
        registered_user["email"],
        timeout=10000,
    )
    expect(account.profile_first_name()).to_have_value(
        registered_user["first_name"]
    )
    expect(account.profile_last_name()).to_have_value(
        registered_user["last_name"]
    )
