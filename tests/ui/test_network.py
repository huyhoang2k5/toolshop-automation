
import json

import pytest
from playwright.sync_api import Route, expect

from pages.home_page import HomePage
from pages.product_page import ProductPage
from utils.data_factory import parse_price


def create_home_page(page, app_config):
    """Create a HomePage using the current application configuration."""
    return HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )


def create_product_page(page, app_config):
    """Create a ProductPage using the current application configuration."""
    return ProductPage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )


@pytest.mark.ui
@pytest.mark.mock
def test_network_block_images_catalog_remains_functional(
    page, app_config
):
    """
    Objective:
        Verify that the product catalog remains functional when image
        resources are blocked.

    Precondition:
        The home page is accessed with Playwright intercepting image requests.

    Expected Result:
        Image requests are blocked, but product names, prices, and product
        details remain visible and functional.
    """
    home = create_home_page(page, app_config)
    product = create_product_page(page, app_config)

    blocked_images = []
    page_errors = []

    # Intercept image requests and allow other resources to continue.
    def handle_image_blocking(route: Route):
        if route.request.resource_type == "image":
            blocked_images.append(route.request.url)
            route.abort()
        else:
            route.continue_()

    def record_page_error(error):
        page_errors.append(error)

    page.on("pageerror", record_page_error)
    page.route("**/*", handle_image_blocking)

    try:
        # Open the catalog with image requests blocked.
        home.open()

        expect(home.product_cards().first).to_be_visible()
        expect(home.product_names().first).to_be_visible()
        expect(home.product_prices().first).to_be_visible()

        # Capture the first product's expected information.
        expected_name = home.product_names().first.inner_text().strip()
        expected_price = parse_price(
            home.product_prices().first.inner_text()
        )

        assert expected_name, (
            "The first product name should remain visible "
            "when images are blocked."
        )
        assert expected_price > 0, (
            f"Expected a positive product price, got {expected_price}."
        )
        assert blocked_images, (
            "No image requests were intercepted and aborted."
        )

        # Navigate to the product details page.
        home.open_first_product()

        expect(product.product_name()).to_be_visible()
        expect(product.product_name()).to_have_text(expected_name)

        expect(product.product_price()).to_be_visible()
        assert (
            parse_price(product.product_price().inner_text())
            == expected_price
        ), "Product detail price does not match the catalog price."

        expect(product.product_description()).to_be_visible()
        assert product.product_description().inner_text().strip(), (
            "Product description should not be empty."
        )

        expect(product.quantity()).to_have_value("1")

        # Verify that blocking images did not cause uncaught page errors.
        assert not page_errors, (
            "Unexpected uncaught page errors while blocking images: "
            f"{page_errors}"
        )

    finally:
        # Remove the route and event listener after the test.
        page.unroute("**/*", handle_image_blocking)
        page.remove_listener("pageerror", record_page_error)


@pytest.mark.ui
@pytest.mark.mock
def test_network_mock_empty_catalog_no_products_displayed(
    page, app_config
):
    """
    Objective:
        Verify that the UI handles an empty product catalog response.

    Precondition:
        The catalog API is intercepted and returns HTTP 200 with an empty
        product list.

    Expected Result:
        The catalog displays no products or pagination.
        Loading indicators disappear.
        Search and sorting controls remain visible.
    """
    home = create_home_page(page, app_config)

    catalog_endpoint = f"{app_config['api_url']}/products"
    intercepted_requests = []

    empty_payload = {
        "current_page": 1,
        "data": [],
        "from": None,
        "last_page": 1,
        "per_page": 9,
        "to": None,
        "total": 0,
    }

    def is_catalog_request(url: str) -> bool:
        return url.split("?", 1)[0] == catalog_endpoint

    # Return an empty catalog for GET or QUERY requests.
    def handle_empty_catalog(route: Route):
        request = route.request

        if request.method in ("GET", "QUERY"):
            intercepted_requests.append(
                (request.method, request.url)
            )

            route.fulfill(
                status=200,
                headers={
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*",
                },
                body=json.dumps(empty_payload),
            )
        else:
            route.continue_()

    page.route(is_catalog_request, handle_empty_catalog)

    try:
        # Wait for the mocked catalog response while opening the page.
        with page.expect_response(
            lambda response: (
                response.request.method in ("GET", "QUERY")
                and is_catalog_request(response.url)
            )
        ) as mocked_response:
            home.open()

        response = mocked_response.value

        # Verify that the API request was intercepted successfully.
        assert intercepted_requests, (
            "The catalog API request was not intercepted."
        )
        assert response.status == 200, (
            f"Expected HTTP 200, received {response.status}."
        )

        mocked_body = response.json()

        assert mocked_body["data"] == [], (
            "The mocked catalog response should contain no products."
        )
        assert mocked_body["total"] == 0, (
            "The mocked catalog total should be zero."
        )

        # Verify that the empty catalog is rendered correctly.
        expect(home.search_input()).to_be_visible()
        expect(home.sort_select()).to_be_visible()
        expect(home.catalog_container()).to_be_visible()

        expect(home.loading_skeletons()).to_have_count(0)
        expect(home.product_cards()).to_have_count(0)
        expect(home.product_names()).to_have_count(0)
        expect(home.product_prices()).to_have_count(0)
        expect(home.pagination_items()).to_have_count(0)

    finally:
        # Remove the mocked route after the test.
        page.unroute(is_catalog_request, handle_empty_catalog)
