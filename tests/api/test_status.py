import pytest


@pytest.mark.api
@pytest.mark.smoke
def test_status_health_endpoint_valid_metadata_returned(api_context):
    """
    Objective:
        Verify that the system health status endpoint is reachable and returns valid metadata.

    Precondition:
        The Toolshop API service is running and accessible.

    Expected Result:
        HTTP 200 is returned with non-empty string values for version, app_name, and environment.
    """
    # Act: query the /status health endpoint.
    response = api_context.get('/status')

    # Assert: verify HTTP 200 status and required metadata fields.
    assert response.status == 200, f'Expected HTTP 200 from /status, got {response.status}'
    body = response.json()
    assert isinstance(body, dict), f'Expected JSON object from /status, got {type(body).__name__}'
    for field in ('version', 'app_name', 'environment'):
        value = body.get(field)
        assert isinstance(value, str) and value.strip(), f'Missing or invalid /status field {field!r}'
