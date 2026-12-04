from uuid import uuid4
import pytest

from utils.data_factory import build_invalid_login_payload
from utils.security import RedactedDict


@pytest.mark.api
@pytest.mark.smoke
def test_login_valid_credentials_token_returned(auth_token):
    '''Objective: verify API authentication. Precondition: registered customer. Expected Result: non-empty bearer access token returned.'''
    assert isinstance(auth_token, str)
    assert auth_token.strip()


@pytest.mark.api
@pytest.mark.regression
def test_login_invalid_credentials_access_denied(api_context):
    '''Objective: verify invalid authentication is denied. Precondition: nonexistent random credentials. Expected Result: HTTP 401 and no access token.'''
    response = api_context.post('/users/login', data=build_invalid_login_payload())
    assert response.status == 401, f'Expected HTTP 401 for invalid login, got {response.status}'
    body = RedactedDict(response.json())
    assert isinstance(body, dict)
    assert not body.get('access_token')


@pytest.mark.api
@pytest.mark.regression
def test_profile_valid_token_user_details_returned(authenticated_api, registered_user):
    '''Objective: verify authenticated profile access without leaking credentials. Precondition: valid customer bearer token. Expected Result: HTTP 200 with matching user details and no password fields.'''
    response = authenticated_api.get('/users/me')
    assert response.status == 200, f'Expected HTTP 200 from /users/me, got {response.status}'
    body = RedactedDict(response.json())
    assert isinstance(body, dict)
    assert isinstance(body.get('id'), (str, int))
    assert body['email'] == registered_user['email']
    assert body['first_name'] == registered_user['first_name']
    assert body['last_name'] == registered_user['last_name']
    if 'password' in body or 'password_hash' in body:
        pytest.fail(
            'Security violation: user profile response exposes password field. Sensitive value redacted.',
            pytrace=False,
        )


@pytest.mark.api
@pytest.mark.regression
@pytest.mark.parametrize('token_mode', ['missing-token', 'invalid-token'])
def test_profile_unauthenticated_or_invalid_token_unauthorized(playwright, api_context, app_config, token_mode):
    '''Objective: verify /users/me rejects missing or invalid bearer tokens. Precondition: running Toolshop API. Expected Result: HTTP 401 Unauthorized response.'''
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

    assert status == 401, f'Expected HTTP 401 for {token_mode}, got {status}'
    assert isinstance(body, dict)
    assert isinstance(body.get('message'), str) and body['message'].strip()


@pytest.mark.api
@pytest.mark.regression
def test_auth_logout_revokes_token_for_subsequent_requests(isolated_authenticated_api):
    '''Objective: verify API logout invalidates active bearer token. Precondition: isolated authenticated API session. Expected Result: logout returns HTTP 200 and subsequent /users/me returns HTTP 401.'''
    api_ctx, _ = isolated_authenticated_api
    pre_logout = api_ctx.get('/users/me')
    assert pre_logout.status == 200

    logout_response = api_ctx.get('/users/logout')
    assert logout_response.status == 200, f'Expected HTTP 200 from /users/logout, got {logout_response.status}'
    logout_body = logout_response.json()
    assert isinstance(logout_body, dict)
    assert isinstance(logout_body.get('message'), str) and logout_body['message'].strip()

    post_logout = api_ctx.get('/users/me')
    assert post_logout.status == 401, f'Token still accepted after logout: HTTP {post_logout.status}'


@pytest.mark.api
@pytest.mark.regression
def test_profile_update_first_name_persists_changes(isolated_authenticated_api):
    '''Objective: verify authenticated customer profile update persists changes. Precondition: isolated registered and authenticated customer. Expected Result: PUT /users/{id} succeeds and GET /users/me reflects updated first_name.'''
    api_ctx, user = isolated_authenticated_api
    user_id = user['registration_body']['id']
    updated_first_name = f'Updated{uuid4().hex[:6]}'

    update_payload = RedactedDict(
        {
            k: v
            for k, v in user.items()
            if k not in ('password', 'access_token', 'registration_status', 'registration_body')
        }
    )
    update_payload['first_name'] = updated_first_name

    update_response = api_ctx.put(f'/users/{user_id}', data=dict(update_payload))
    assert update_response.status == 200, f'Expected HTTP 200 from PUT /users/{user_id}, got {update_response.status}'
    update_body = update_response.json()
    assert isinstance(update_body, dict)
    assert update_body.get('success') is True

    me_response = api_ctx.get('/users/me')
    assert me_response.status == 200
    me_body = RedactedDict(me_response.json())
    assert me_body['first_name'] == updated_first_name
