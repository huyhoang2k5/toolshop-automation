from uuid import uuid4
import pytest

from utils.data_factory import build_invalid_login_payload
from utils.security import RedactedDict


@pytest.mark.api
@pytest.mark.smoke
def test_login_valid_credentials_token_returned(auth_token):
    """
    Objective:
        Verify that API login with valid customer credentials returns a bearer access token.

    Precondition:
        A registered customer account is available via session fixtures.

    Expected Result:
        A non-empty string bearer access token is returned.
    """
    assert isinstance(auth_token, str), f'Expected string bearer token, got {type(auth_token).__name__}'
    assert auth_token.strip(), 'Expected non-empty bearer access token'


@pytest.mark.api
@pytest.mark.regression
def test_login_invalid_credentials_access_denied(api_context):
    """
    Objective:
        Verify that authentication with nonexistent or invalid credentials is denied.

    Precondition:
        The Toolshop API login endpoint is reachable.

    Expected Result:
        HTTP 401 Unauthorized is returned and no access_token is issued.
    """
    # Act: attempt login with randomly generated nonexistent credentials.
    response = api_context.post('/users/login', data=build_invalid_login_payload())

    # Assert: verify HTTP 401 and absence of access token.
    assert response.status == 401, f'Expected HTTP 401 for invalid login, got {response.status}'
    body = RedactedDict(response.json())
    assert isinstance(body, dict), f'Expected JSON object from /users/login, got {type(body).__name__}'
    assert not body.get('access_token'), 'Invalid login response must not contain an access_token'


@pytest.mark.api
@pytest.mark.regression
def test_profile_valid_token_user_details_returned(authenticated_api, registered_user):
    """
    Objective:
        Verify that an authenticated user can retrieve their profile without exposing password fields.

    Precondition:
        A valid customer bearer token is attached to authenticated_api.

    Expected Result:
        HTTP 200 is returned with matching id, email, first_name, last_name and no password/password_hash keys.
    """
    # Act: fetch the current authenticated user's profile.
    response = authenticated_api.get('/users/me')

    # Assert: verify profile fields match registered user and no sensitive password fields are leaked (BUG-001).
    assert response.status == 200, f'Expected HTTP 200 from /users/me, got {response.status}'
    body = RedactedDict(response.json())
    assert isinstance(body, dict), f'Expected JSON object from /users/me, got {type(body).__name__}'
    assert isinstance(body.get('id'), (str, int)), f"Invalid user id type: {type(body.get('id')).__name__}"
    assert body['email'] == registered_user['email'], (
        f"Profile email mismatch: {body['email']!r} != {registered_user['email']!r}"
    )
    assert body['first_name'] == registered_user['first_name'], (
        f"Profile first_name mismatch: {body['first_name']!r} != {registered_user['first_name']!r}"
    )
    assert body['last_name'] == registered_user['last_name'], (
        f"Profile last_name mismatch: {body['last_name']!r} != {registered_user['last_name']!r}"
    )
    if 'password' in body or 'password_hash' in body:
        pytest.fail(
            'Security violation: user profile response exposes password field. Sensitive value redacted.',
            pytrace=False,
        )


@pytest.mark.api
@pytest.mark.regression
@pytest.mark.parametrize('token_mode', ['missing-token', 'invalid-token'])
def test_profile_unauthenticated_or_invalid_token_unauthorized(playwright, api_context, app_config, token_mode):
    """
    Objective:
        Verify that /users/me rejects both missing and invalid bearer tokens.

    Precondition:
        The Toolshop API is running.

    Expected Result:
        HTTP 401 Unauthorized is returned with a non-empty error message for both token modes.
    """
    # Act: call /users/me either without Authorization header or with a forged bearer token.
    if token_mode == 'missing-token':
        response = api_context.get('/users/me')
        status = response.status
        body = response.json()
    else:
        invalid_ctx = playwright.request.new_context(
            base_url=app_config['api_url'],
            extra_http_headers={
                'Accept': 'application/json',
                'Authorization': f'Bearer invalid.{uuid4().hex}.token',
            },
            timeout=15000,
        )
        try:
            response = invalid_ctx.get('/users/me')
            status = response.status
            body = response.json()
        finally:
            invalid_ctx.dispose()

    # Assert: verify HTTP 401 Unauthorized and descriptive error message.
    assert status == 401, f'Expected HTTP 401 for {token_mode}, got {status}'
    assert isinstance(body, dict), f'Expected JSON object for {token_mode}, got {type(body).__name__}'
    assert isinstance(body.get('message'), str) and body['message'].strip(), (
        f'Expected non-empty error message for {token_mode}'
    )


@pytest.mark.api
@pytest.mark.regression
def test_auth_logout_revokes_token_for_subsequent_requests(isolated_authenticated_api):
    """
    Objective:
        Verify that calling /users/logout invalidates the active bearer token for subsequent requests.

    Precondition:
        An isolated authenticated API session is provisioned so logout does not affect other tests.

    Expected Result:
        GET /users/logout returns HTTP 200 with a message, and subsequent GET /users/me returns HTTP 401.
    """
    api_ctx, _ = isolated_authenticated_api

    # Arrange: confirm the token is valid before logout.
    pre_logout = api_ctx.get('/users/me')
    assert pre_logout.status == 200, f'Expected HTTP 200 before logout, got {pre_logout.status}'

    # Act: revoke the active bearer token via /users/logout.
    logout_response = api_ctx.get('/users/logout')
    assert logout_response.status == 200, f'Expected HTTP 200 from /users/logout, got {logout_response.status}'
    logout_body = logout_response.json()
    assert isinstance(logout_body, dict), f'Expected JSON object from /users/logout, got {type(logout_body).__name__}'
    assert isinstance(logout_body.get('message'), str) and logout_body['message'].strip(), (
        'Expected non-empty confirmation message from /users/logout'
    )

    # Assert: verify the revoked token is rejected on subsequent profile requests.
    post_logout = api_ctx.get('/users/me')
    assert post_logout.status == 401, f'Token still accepted after logout: HTTP {post_logout.status}'


@pytest.mark.api
@pytest.mark.regression
def test_profile_update_first_name_persists_changes(isolated_authenticated_api):
    """
    Objective:
        Verify that updating an authenticated customer's first_name via PUT /users/{id} persists in the backend.

    Precondition:
        An isolated registered and authenticated customer account is available.

    Expected Result:
        PUT /users/{id} returns HTTP 200 with success=True and a subsequent GET /users/me reflects the updated first_name.
    """
    api_ctx, user = isolated_authenticated_api
    user_id = user['registration_body']['id']
    updated_first_name = f'Updated{uuid4().hex[:6]}'

    # Arrange: build a clean update payload without auth/registration metadata.
    update_payload = RedactedDict(
        {
            k: v
            for k, v in user.items()
            if k not in ('password', 'access_token', 'registration_status', 'registration_body')
        }
    )
    update_payload['first_name'] = updated_first_name

    # Act: send PUT /users/{id} to update first_name.
    update_response = api_ctx.put(f'/users/{user_id}', data=dict(update_payload))
    assert update_response.status == 200, f'Expected HTTP 200 from PUT /users/{user_id}, got {update_response.status}'
    update_body = update_response.json()
    assert isinstance(update_body, dict), f'Expected JSON object from PUT /users/{user_id}, got {type(update_body).__name__}'
    assert update_body.get('success') is True, f"Expected success=True from PUT /users/{user_id}, got {update_body!r}"

    # Assert: query GET /users/me to verify persistence (reproduces BUG-007 on BUGGY).
    me_response = api_ctx.get('/users/me')
    assert me_response.status == 200, f'Expected HTTP 200 from /users/me after update, got {me_response.status}'
    me_body = RedactedDict(me_response.json())
    assert me_body['first_name'] == updated_first_name, (
        f"Expected persisted first_name {updated_first_name!r}, got {me_body.get('first_name')!r}"
    )
