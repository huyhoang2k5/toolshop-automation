
import re

import pytest
from playwright.sync_api import expect

from pages.footer_component import FooterComponent
from pages.home_page import HomePage
from utils.data_factory import parse_price
from utils.data_loader import load_search_keywords


GITHUB_REPO_URL_PATTERN = re.compile(
    r"^https://github\.com/testsmith-io/practice-software-testing/?$"
)

UNKNOWN_SEARCH_KEYWORD = "zzzznonexistenttool999"


def is_search_response(response):
    """Identify product search API responses."""
    return (
        response.request.method in ("GET", "QUERY")
        and "/products/search" in response.url
    )


def is_product_list_response(response):
    """Identify product catalog API responses."""
    return (
        response.request.method in ("GET", "QUERY")
        and response.url.split("?", 1)[0].endswith("/products")
    )


@pytest.mark.ui
@pytest.mark.smoke
def test_home_product_catalog_products_displayed(page, app_config):
    """
    Objective: Verify that the product catalog is displayed.

    Precondition: The storefront is available.

    Expected Result:
    Product cards, names and prices are visible.
    Product names are not empty and prices are greater than zero.
    """
    home = HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    home.open()

    expect(home.product_cards().first).to_be_visible()
    expect(home.product_names().first).to_be_visible()
    expect(home.product_prices().first).to_be_visible()

    product_name = home.product_names().first.inner_text().strip()
    product_price = parse_price(
        home.product_prices().first.inner_text()
    )

    assert product_name, "Product name should not be empty."
    assert product_price > 0, (
        f"Product price should be greater than zero, got {product_price}."
    )


@pytest.mark.ui
@pytest.mark.regression
@pytest.mark.parametrize("keyword", load_search_keywords())
def test_search_valid_keyword_matching_products_displayed(
    page,
    app_config,
    keyword,
):
    """
    Objective: Verify product search with valid keywords.

    Precondition: The product catalog is available.

    Expected Result:
    Search returns HTTP 200 and all displayed product names
    contain the searched keyword.
    """
    home = HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    home.open()
    expect(home.product_names().first).to_be_visible()

    with page.expect_response(is_search_response) as search_response:
        home.search(keyword)

    assert search_response.value.status == 200, (
        f"Search API returned unexpected status: "
        f"{search_response.value.status}"
    )

    expect(home.search_term()).to_have_text(keyword)

    keyword_pattern = re.compile(
        re.escape(keyword),
        re.IGNORECASE,
    )

    product_names = home.product_names()
    expect(product_names).not_to_have_count(0)

    expect(
        product_names.filter(has_not_text=keyword_pattern)
    ).to_have_count(0)

    names = product_names.all_inner_texts()

    assert all(keyword.lower() in name.lower() for name in names), (
        f"Unexpected search results for '{keyword}': {names}"
    )


@pytest.mark.ui
@pytest.mark.regression
def test_search_unknown_keyword_no_results_displayed(page, app_config):
    """
    Objective: Verify the empty search result state.

    Precondition: The product catalog is loaded.

    Expected Result:
    No products are displayed and the zero-result message is visible.
    """
    home = HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    home.open()
    expect(home.product_cards().first).to_be_visible()

    with page.expect_response(is_search_response) as search_response:
        home.search(UNKNOWN_SEARCH_KEYWORD)

    assert search_response.value.status == 200, (
        f"Search API returned unexpected status: "
        f"{search_response.value.status}"
    )

    expect(home.search_term()).to_have_text(UNKNOWN_SEARCH_KEYWORD)
    expect(home.search_result_count()).to_contain_text("0 products found")
    expect(home.product_cards()).to_have_count(0)


@pytest.mark.ui
@pytest.mark.regression
def test_search_reset_restores_product_catalog(page, app_config):
    """
    Objective: Verify that resetting search restores the product catalog.

    Precondition: The product catalog is loaded.

    Expected Result:
    Search input is cleared and the original catalog is restored.
    """
    home = HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    home.open()
    expect(home.product_cards().first).to_be_visible()

    initial_count = home.product_cards().count()

    assert initial_count > 1, (
        f"Expected multiple products in the initial catalog, "
        f"got {initial_count}."
    )

    with page.expect_response(is_search_response) as search_response:
        home.search(UNKNOWN_SEARCH_KEYWORD)

    assert search_response.value.status == 200
    expect(home.product_cards()).to_have_count(0)

    home.reset_search()

    expect(home.search_input()).to_have_value("")
    expect(home.search_caption()).to_have_count(0)
    expect(home.product_cards()).to_have_count(initial_count)


@pytest.mark.ui
@pytest.mark.regression
@pytest.mark.parametrize(
    "sort_value,descending",
    [
        ("price,asc", False),
        ("price,desc", True),
    ],
    ids=["price-ascending", "price-descending"],
)
def test_sort_by_price_products_ordered_correctly(
    page,
    app_config,
    sort_value,
    descending,
):
    """
    Objective: Verify product sorting by price.

    Precondition: The product catalog is loaded.

    Expected Result:
    Product prices are ordered according to the selected direction.
    """
    home = HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    home.open()
    expect(home.product_names().first).to_be_visible()

    with page.expect_response(
        is_product_list_response
    ) as sort_response:
        home.sort_by(sort_value)

    response = sort_response.value

    assert response.status == 200, (
        f"Product API returned unexpected status: {response.status}"
    )

    products = response.json()["data"]

    assert len(products) > 1, (
        f"Expected multiple products after sorting, got {len(products)}."
    )

    expected_names = [product["name"] for product in products]

    expect(home.product_names()).to_have_text(expected_names)

    prices = [
        parse_price(price)
        for price in home.product_prices().all_inner_texts()
    ]

    assert len(prices) == len(products), (
        "The number of displayed prices does not match "
        "the number of products returned by the API."
    )

    expected_prices = sorted(prices, reverse=descending)

    assert prices == expected_prices, (
        f"Incorrect price order. "
        f"Expected: {expected_prices}, Actual: {prices}"
    )


@pytest.mark.ui
@pytest.mark.regression
def test_price_slider_reduce_maximum_products_within_range(
    page,
    app_config,
):
    """
    Objective: Verify maximum price filtering using the price slider.

    Precondition: The product catalog is loaded.

    Expected Result:
    Maximum price decreases and all displayed product prices
    remain within the selected price range.
    """
    home = HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    home.open()
    expect(home.product_names().first).to_be_visible()

    max_slider = home.max_price_slider()
    min_slider = home.min_price_slider()

    expect(max_slider).to_be_visible()
    expect(min_slider).to_be_visible()

    before = int(max_slider.get_attribute("aria-valuenow"))

    with page.expect_response(
        is_product_list_response
    ) as product_response:
        home.adjust_max_price("PageDown")

    response = product_response.value

    assert response.status == 200, (
        f"Product API returned unexpected status: {response.status}"
    )

    after = int(max_slider.get_attribute("aria-valuenow"))
    minimum = parse_price(
        min_slider.get_attribute("aria-valuenow")
    )

    assert after < before, (
        f"Maximum price should decrease. Before: {before}, After: {after}"
    )

    products = response.json()["data"]

    assert products, "Expected products within the selected price range."

    expected_names = [product["name"] for product in products]
    expect(home.product_names()).to_have_text(expected_names)

    prices = [
        parse_price(price)
        for price in home.product_prices().all_inner_texts()
    ]

    assert len(prices) == len(products), (
        "Displayed product count does not match API response."
    )

    assert all(minimum <= price <= after for price in prices), (
        f"Products contain prices outside the selected range. "
        f"Range: {minimum}-{after}, Actual prices: {prices}"
    )


@pytest.mark.ui
@pytest.mark.regression
def test_footer_github_link_opens_new_tab_with_toolshop_repo(
    page,
    app_config,
):
    """
    Objective: Verify the GitHub footer link opens in a new tab.

    Precondition: The home page is loaded with one browser tab.

    Expected Result:
    A new tab opens the expected Toolshop GitHub repository
    and can be closed without affecting the original tab.
    """
    home = HomePage(
        page,
        app_config["base_url"],
        app_config["route_prefix"],
    )

    footer = FooterComponent(page)

    home.open()

    github_link = footer.github_link()

    expect(github_link).to_be_visible()
    expect(github_link).to_have_attribute("target", "_blank")
    expect(github_link).to_have_attribute(
        "href",
        GITHUB_REPO_URL_PATTERN,
    )

    assert len(page.context.pages) == 1, (
        "Expected exactly one browser tab before opening GitHub."
    )

    new_tab = footer.open_github_in_new_tab()

    try:
        assert new_tab is not page
        assert len(page.context.pages) == 2

        expect(new_tab).to_have_url(
            GITHUB_REPO_URL_PATTERN,
            timeout=15000,
        )
    finally:
        if not new_tab.is_closed():
            new_tab.close()

    assert len(page.context.pages) == 1, (
        "The popup tab should be closed after the test."
    )
