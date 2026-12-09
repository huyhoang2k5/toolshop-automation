import pytest


@pytest.mark.api
@pytest.mark.smoke
def test_products_get_list_valid_structure_returned(api_context):
    """
    Objective:
        Verify that the product listing endpoint returns valid pagination metadata and product records.

    Precondition:
        The Toolshop catalog API is available and contains at least one product.

    Expected Result:
        HTTP 200 is returned with valid pagination fields and non-empty product entries containing id, name, and price.
    """
    # Act: retrieve the default product listing page.
    response = api_context.get('/products')

    # Assert: validate HTTP status, pagination metadata, and each product item schema.
    assert response.status == 200, f'Expected HTTP 200 from /products, got {response.status}'
    body = response.json()
    assert isinstance(body, dict), f'Expected JSON object from /products, got {type(body).__name__}'
    assert isinstance(body.get('data'), list) and body['data'], 'Expected non-empty product list in response data'
    assert isinstance(body.get('current_page'), int) and body['current_page'] >= 1, (
        f"Invalid current_page value: {body.get('current_page')!r}"
    )
    assert isinstance(body.get('last_page'), int) and body['last_page'] >= body['current_page'], (
        f"Invalid last_page value: {body.get('last_page')!r} (current_page={body.get('current_page')!r})"
    )
    assert isinstance(body.get('total'), int) and body['total'] >= len(body['data']), (
        f"Invalid total count: {body.get('total')!r} for {len(body['data'])} returned items"
    )
    for product in body['data']:
        assert isinstance(product, dict), f'Expected product item dict, got {type(product).__name__}'
        assert isinstance(product['id'], (str, int)), f"Invalid product id type: {type(product.get('id')).__name__}"
        assert isinstance(product['name'], str) and product['name'].strip(), 'Product name must be a non-empty string'
        assert isinstance(product['price'], (int, float)) and product['price'] >= 0, (
            f"Product price must be non-negative, got {product.get('price')!r}"
        )


@pytest.mark.api
@pytest.mark.regression
def test_products_get_detail_by_id_matches_catalog_item(api_context):
    """
    Objective:
        Verify that product detail API data is consistent with the product listing response.

    Precondition:
        The product catalog is non-empty.

    Expected Result:
        HTTP 200 is returned and id, name, price match the catalog item alongside non-empty description, brand, and category.
    """
    # Arrange: fetch an existing product from the catalog list.
    list_response = api_context.get('/products')
    assert list_response.status == 200, f'Expected HTTP 200 from /products, got {list_response.status}'
    items = list_response.json().get('data', [])
    assert items, 'Catalog returned no products'
    catalog_item = items[0]

    # Act: request product details by the selected product ID.
    detail_response = api_context.get(f"/products/{catalog_item['id']}")

    # Assert: verify detail fields match catalog item and nested metadata is populated.
    assert detail_response.status == 200, f'Expected HTTP 200 for product detail, got {detail_response.status}'
    detail = detail_response.json()
    assert isinstance(detail, dict), f'Expected JSON object for product detail, got {type(detail).__name__}'
    assert detail['id'] == catalog_item['id'], f"Product id mismatch: {detail['id']!r} != {catalog_item['id']!r}"
    assert detail['name'] == catalog_item['name'], f"Product name mismatch: {detail['name']!r} != {catalog_item['name']!r}"
    assert detail['price'] == catalog_item['price'], f"Product price mismatch: {detail['price']!r} != {catalog_item['price']!r}"
    assert isinstance(detail.get('description'), str) and detail['description'].strip(), (
        'Product detail description must be a non-empty string'
    )
    assert isinstance(detail.get('brand'), dict) and isinstance(detail['brand'].get('name'), str), (
        'Product detail must include a brand object with a string name'
    )
    assert isinstance(detail.get('category'), dict) and isinstance(detail['category'].get('name'), str), (
        'Product detail must include a category object with a string name'
    )


@pytest.mark.api
@pytest.mark.regression
def test_products_get_detail_nonexistent_id_returns_not_found(api_context):
    """
    Objective:
        Verify that requesting a product with a nonexistent ID returns a 404 error.

    Precondition:
        The product catalog API is available to infer the ID format (string ULID vs integer).

    Expected Result:
        HTTP 404 Not Found is returned with a non-empty error message.
    """
    # Arrange: infer ID format from an existing catalog item and build a nonexistent ID.
    list_response = api_context.get('/products')
    assert list_response.status == 200, f'Expected HTTP 200 from /products, got {list_response.status}'
    items = list_response.json().get('data', [])
    assert items, 'Catalog returned no products'
    missing_id = '00000000000000000000000000' if isinstance(items[0]['id'], str) else '99999999'

    # Act: request product details using the nonexistent ID.
    response = api_context.get(f'/products/{missing_id}')

    # Assert: verify HTTP 404 status and non-empty error message.
    assert response.status == 404, f'Expected HTTP 404 for unknown product, got {response.status}'
    body = response.json()
    assert isinstance(body, dict), f'Expected JSON object for 404 response, got {type(body).__name__}'
    assert isinstance(body.get('message'), str) and body['message'].strip(), (
        'Expected non-empty error message for nonexistent product lookup'
    )
