import pytest


@pytest.mark.api
@pytest.mark.smoke
def test_products_get_list_valid_structure_returned(api_context):
    '''Objective: verify product listing API. Precondition: available catalog. Expected Result: HTTP 200 with pagination metadata and valid product records.'''
    response = api_context.get('/products')
    assert response.status == 200, f'Expected HTTP 200 from /products, got {response.status}'
    body = response.json()
    assert isinstance(body, dict)
    assert isinstance(body.get('data'), list) and body['data']
    assert isinstance(body.get('current_page'), int) and body['current_page'] >= 1
    assert isinstance(body.get('last_page'), int) and body['last_page'] >= body['current_page']
    assert isinstance(body.get('total'), int) and body['total'] >= len(body['data'])
    for product in body['data']:
        assert isinstance(product, dict)
        assert isinstance(product['id'], (str, int))
        assert isinstance(product['name'], str) and product['name'].strip()
        assert isinstance(product['price'], (int, float)) and product['price'] >= 0


@pytest.mark.api
@pytest.mark.regression
def test_products_get_detail_by_id_matches_catalog_item(api_context):
    '''Objective: verify product detail API consistency. Precondition: non-empty product catalog. Expected Result: HTTP 200 and product detail fields match the catalog item.'''
    list_response = api_context.get('/products')
    assert list_response.status == 200
    items = list_response.json().get('data', [])
    assert items, 'Catalog returned no products'
    catalog_item = items[0]

    detail_response = api_context.get(f"/products/{catalog_item['id']}")
    assert detail_response.status == 200, f'Expected HTTP 200 for product detail, got {detail_response.status}'
    detail = detail_response.json()
    assert isinstance(detail, dict)
    assert detail['id'] == catalog_item['id']
    assert detail['name'] == catalog_item['name']
    assert detail['price'] == catalog_item['price']
    assert isinstance(detail.get('description'), str) and detail['description'].strip()
    assert isinstance(detail.get('brand'), dict) and isinstance(detail['brand'].get('name'), str)
    assert isinstance(detail.get('category'), dict) and isinstance(detail['category'].get('name'), str)


@pytest.mark.api
@pytest.mark.regression
def test_products_get_detail_nonexistent_id_returns_not_found(api_context):
    '''Objective: verify product lookup for nonexistent ID. Precondition: available catalog API. Expected Result: HTTP 404 with error message.'''
    list_response = api_context.get('/products')
    assert list_response.status == 200
    items = list_response.json().get('data', [])
    assert items, 'Catalog returned no products'
    missing_id = '00000000000000000000000000' if isinstance(items[0]['id'], str) else '99999999'

    response = api_context.get(f'/products/{missing_id}')
    assert response.status == 404, f'Expected HTTP 404 for unknown product, got {response.status}'
    body = response.json()
    assert isinstance(body, dict)
    assert isinstance(body.get('message'), str) and body['message'].strip()
