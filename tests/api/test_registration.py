from uuid import uuid4
import pytest

from utils.data_factory import build_user_payload, generate_strong_password
from utils.security import RedactedDict


@pytest.mark.api
@pytest.mark.smoke
def test_registration_valid_data_account_created(api_context, app_config):
    """
    Objective:
        Verify that registering a customer with unique valid data creates an account without leaking credentials.

    Precondition:
        Unique valid customer registration payload generated for the target environment.

    Expected Result:
        HTTP 200/201 is returned with matching profile fields and no password or password_hash fields in JSON.
    """
    # Arrange: generate a unique customer payload matching the target environment schema.
    payload = build_user_payload(app_config['test_env'])

    # Act: submit the registration request.
    response = api_context.post('/users/register', data=payload)

    # Assert: verify account creation, field consistency, and absence of sensitive password fields (BUG-001).
    assert response.status in (200, 201), f'Account registration failed: HTTP {response.status}'
    body = RedactedDict(response.json())
    assert isinstance(body, dict), f'Expected JSON object from /users/register, got {type(body).__name__}'
    assert isinstance(body['id'], (str, int)), f"Invalid user id type: {type(body.get('id')).__name__}"
    assert body['email'] == payload['email'], f"Email mismatch: {body['email']!r} != {payload['email']!r}"
    assert body['first_name'] == payload['first_name'], (
        f"First name mismatch: {body['first_name']!r} != {payload['first_name']!r}"
    )
    assert body['last_name'] == payload['last_name'], (
        f"Last name mismatch: {body['last_name']!r} != {payload['last_name']!r}"
    )
    if 'password' in body or 'password_hash' in body:
        pytest.fail(
            'Security violation: registration response exposes password field. Sensitive value redacted.',
            pytrace=False,
        )


@pytest.mark.api
@pytest.mark.regression
def test_registration_duplicate_email_conflict_rejected(api_context, app_config, user_factory):
    """
    Objective:
        Verify that registering a second account with an already-used email address is rejected.

    Precondition:
        An isolated customer account already exists in the system.

    Expected Result:
        HTTP 409 Conflict is returned with a non-empty validation error list for the email field.
    """
    # Arrange: create an existing isolated customer and prepare a duplicate-email payload.
    existing_user = user_factory()
    duplicate_payload = build_user_payload(
        app_config['test_env'],
        overrides={'email': existing_user['email'], 'password': generate_strong_password()},
    )

    # Act: attempt to register using the duplicate email.
    response = api_context.post('/users/register', data=duplicate_payload)

    # Assert: verify HTTP 409 Conflict and email error details.
    assert response.status == 409, f'Expected HTTP 409 for duplicate email, got {response.status}'
    body = response.json()
    assert isinstance(body, dict), f'Expected JSON object for 409 response, got {type(body).__name__}'
    assert isinstance(body.get('email'), list) and body['email'], (
        'Expected non-empty email error list for duplicate registration'
    )


@pytest.mark.api
@pytest.mark.regression
def test_registration_missing_required_fields_rejected(api_context):
    """
    Objective:
        Verify that registration rejects payloads missing required profile fields.

    Precondition:
        The registration endpoint is reachable.

    Expected Result:
        HTTP 422 Unprocessable Entity is returned listing validation errors for missing required fields.
    """
    # Arrange: construct an incomplete payload containing only email.
    incomplete_payload = {'email': f'incomplete-{uuid4().hex}@example.com'}

    # Act: submit the incomplete registration payload.
    response = api_context.post('/users/register', data=incomplete_payload)

    # Assert: verify HTTP 422 and validation errors for required fields.
    assert response.status == 422, f'Expected HTTP 422 for missing fields, got {response.status}'
    body = response.json()
    assert isinstance(body, dict), f'Expected JSON object for 422 response, got {type(body).__name__}'
    for required_field in ('first_name', 'last_name'):
        assert isinstance(body.get(required_field), list) and body[required_field], (
            f'Expected validation error list for missing required field {required_field!r}'
        )
