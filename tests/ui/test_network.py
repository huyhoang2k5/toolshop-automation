import json
import pytest
from playwright.sync_api import Route, expect

from pages.home_page import HomePage
from pages.product_page import ProductPage
from utils.data_factory import parse_price


@pytest.mark.ui
@pytest.mark.mock
def test_network_block_images_catalog_remains_functional(page, app_config):
    '''Objective: verify catalog and product navigation remain functional when image resources are blocked. Precondition: home page accessed with Playwright route aborting image requests. Expected Result: image requests are blocked while products, names, prices and product details render and function normally.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    product = ProductPage(page, app_config['base_url'], app_config['route_prefix'])
    blocked_images: list[str] = []
    page_errors: list[Exception] = []

    def _handle_image_blocking(route: Route) -> None:
        if route.request.resource_type == 'image':
            blocked_images.append(route.request.url)
            route.abort()
        else:
            route.continue_()

    def _record_page_error(error: Exception) -> None:
        page_errors.append(error)

    page.on('pageerror', _record_page_error)
    page.route('**/*', _handle_image_blocking)
    try:
        home.open()
        expect(home.product_cards().first).to_be_visible()
        expect(home.product_names().first).to_be_visible()
        expect(home.product_prices().first).to_be_visible()

        expected_name = home.product_names().first.inner_text().strip()
        expected_price = parse_price(home.product_prices().first.inner_text())
        assert expected_name, 'First product name should not be empty when images are blocked'
        assert expected_price > 0, f'Expected positive price, got {expected_price}'
        assert blocked_images, 'Expected at least one image request to be intercepted and aborted'

        home.open_first_product()
        expect(product.product_name()).to_be_visible()
        expect(product.product_name()).to_have_text(expected_name)
        expect(product.product_price()).to_be_visible()
        assert parse_price(product.product_price().inner_text()) == expected_price
        expect(product.product_description()).to_be_visible()
        assert product.product_description().inner_text().strip()
        expect(product.quantity()).to_have_value('1')
        assert not page_errors, f'Unexpected uncaught page errors while blocking images: {page_errors}'
    finally:
        page.unroute('**/*', _handle_image_blocking)
        page.remove_listener('pageerror', _record_page_error)


@pytest.mark.ui
@pytest.mark.mock
def test_network_mock_empty_catalog_no_products_displayed(page, app_config):
    '''Objective: verify UI handles an empty product catalog response cleanly. Precondition: catalog endpoint intercepted via page.route returning HTTP 200 with empty data list. Expected Result: catalog request is mocked, loading finishes, zero product cards or pagination render, and core navigation/search controls remain usable.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    catalog_endpoint = f"{app_config['api_url']}/products"
    intercepted_requests: list[tuple[str, str]] = []
    empty_payload = {
        'current_page': 1,
        'data': [],
        'from': None,
        'last_page': 1,
        'per_page': 9,
        'to': None,
        'total': 0,
    }

    def _is_catalog_request(url: str) -> bool:
        return url.split('?', 1)[0] == catalog_endpoint

    def _handle_empty_catalog(route: Route) -> None:
        request = route.request
        if request.method in ('GET', 'QUERY'):
            intercepted_requests.append((request.method, request.url))
            route.fulfill(
                status=200,
                headers={
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                },
                body=json.dumps(empty_payload),
            )
        else:
            route.continue_()

    page.route(_is_catalog_request, _handle_empty_catalog)
    try:
        with page.expect_response(
            lambda response: response.request.method in ('GET', 'QUERY')
            and _is_catalog_request(response.url)
        ) as mocked_response:
            home.open()

        assert intercepted_requests, 'Catalog API request was not intercepted'
        assert mocked_response.value.status == 200
        mocked_body = mocked_response.value.json()
        assert mocked_body['data'] == []
        assert mocked_body['total'] == 0

        expect(home.search_input()).to_be_visible()
        expect(home.sort_select()).to_be_visible()
        expect(home.catalog_container()).to_be_visible()
        expect(home.loading_skeletons()).to_have_count(0)
        expect(home.product_cards()).to_have_count(0)
        expect(home.product_names()).to_have_count(0)
        expect(home.product_prices()).to_have_count(0)
        expect(home.pagination_items()).to_have_count(0)
    finally:
        page.unroute(_is_catalog_request, _handle_empty_catalog)
