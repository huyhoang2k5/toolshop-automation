from uuid import uuid4
import pytest

from utils.data_factory import build_user_payload, generate_strong_password
from utils.security import RedactedDict


@pytest.mark.api
@pytest.mark.smoke
def test_registration_valid_data_account_created(api_context, app_config):
    '''Objective: verify customer registration. Precondition: unique valid customer data. Expected Result: successful creation matching submitted profile without exposing password fields.'''
    payload = build_user_payload(app_config['test_env'])
    response = api_context.post('/users/register', data=payload)
    assert response.status in (200, 201), f'Account registration failed: HTTP {response.status}'
    body = RedactedDict(response.json())
    assert isinstance(body, dict)
    assert isinstance(body['id'], (str, int))
    assert body['email'] == payload['email']
    assert body['first_name'] == payload['first_name']
    assert body['last_name'] == payload['last_name']
    if 'password' in body or 'password_hash' in body:
        pytest.fail(
            'Security violation: registration response exposes password field. Sensitive value redacted.',
            pytrace=False,
        )


@pytest.mark.api
@pytest.mark.regression
def test_registration_duplicate_email_conflict_rejected(api_context, app_config, user_factory):
    '''Objective: verify duplicate email registration is rejected. Precondition: an existing isolated registered customer. Expected Result: HTTP 409 conflict with email error message.'''
    existing_user = user_factory()
    duplicate_payload = build_user_payload(
        app_config['test_env'],
        overrides={'email': existing_user['email'], 'password': generate_strong_password()},
    )
    response = api_context.post('/users/register', data=duplicate_payload)
    assert response.status == 409, f'Expected HTTP 409 for duplicate email, got {response.status}'
    body = response.json()
    assert isinstance(body, dict)
    assert isinstance(body.get('email'), list) and body['email']


@pytest.mark.api
@pytest.mark.regression
def test_registration_missing_required_fields_rejected(api_context):
    '''Objective: verify registration rejects incomplete payload. Precondition: registration endpoint reachable. Expected Result: HTTP 422 validation error listing missing required fields.'''
    incomplete_payload = {'email': f'incomplete-{uuid4().hex}@example.com'}
    response = api_context.post('/users/register', data=incomplete_payload)
    assert response.status == 422, f'Expected HTTP 422 for missing fields, got {response.status}'
    body = response.json()
    assert isinstance(body, dict)
    for required_field in ('first_name', 'last_name'):
        assert isinstance(body.get(required_field), list) and body[required_field]
