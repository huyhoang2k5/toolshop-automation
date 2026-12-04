import pytest


@pytest.mark.api
@pytest.mark.smoke
def test_status_health_endpoint_valid_metadata_returned(api_context):
    '''Objective: verify system health status endpoint. Precondition: running Toolshop API. Expected Result: HTTP 200 with non-empty version, app_name and environment strings.'''
    response = api_context.get('/status')
    assert response.status == 200, f'Expected HTTP 200 from /status, got {response.status}'
    body = response.json()
    assert isinstance(body, dict)
    for field in ('version', 'app_name', 'environment'):
        value = body.get(field)
        assert isinstance(value, str) and value.strip(), f'Missing or invalid /status field {field!r}'
