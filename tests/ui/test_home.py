import re
import pytest
from playwright.sync_api import expect

from pages.footer_component import FooterComponent
from pages.home_page import HomePage
from utils.data_factory import parse_price
from utils.data_loader import load_search_keywords

_GITHUB_REPO_URL_PATTERN = re.compile(
    r'^https://github\.com/testsmith-io/practice-software-testing/?$'
)


@pytest.mark.ui
@pytest.mark.smoke
def test_home_product_catalog_products_displayed(page, app_config):
    '''Objective: verify product catalog listing. Precondition: available storefront. Expected Result: products render with non-empty names and valid prices.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    home.open()
    expect(home.product_cards().first).to_be_visible()
    expect(home.product_names().first).to_be_visible()
    expect(home.product_prices().first).to_be_visible()
    assert home.product_names().first.inner_text().strip()
    assert parse_price(home.product_prices().first.inner_text()) > 0


@pytest.mark.ui
@pytest.mark.regression
@pytest.mark.parametrize('keyword', load_search_keywords())
def test_search_valid_keyword_matching_products_displayed(page, app_config, keyword):
    '''Objective: verify valid keyword search. Precondition: available product catalog. Expected Result: all displayed products match the search keyword.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    home.open()
    expect(home.product_names().first).to_be_visible()
    with page.expect_response(
        lambda response: response.request.method in ('GET', 'QUERY') and '/products/search' in response.url
    ) as search_response:
        home.search(keyword)
    assert search_response.value.status == 200
    expect(home.search_term()).to_have_text(keyword)
    expect(home.product_names().filter(has_not_text=re.compile(keyword, re.IGNORECASE))).to_have_count(0)
    expect(home.product_names().first).to_contain_text(keyword, ignore_case=True)
    names = home.product_names().all_inner_texts()
    assert names
    assert all(keyword.lower() in name.lower() for name in names), f'Unexpected search results: {names}'


@pytest.mark.ui
@pytest.mark.regression
def test_search_unknown_keyword_no_results_displayed(page, app_config):
    '''Objective: verify empty search result state. Precondition: loaded product catalog. Expected Result: zero product cards displayed with zero-result summary.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    home.open()
    expect(home.product_cards().first).to_be_visible()
    unknown_keyword = 'zzzznonexistenttool999'
    with page.expect_response(
        lambda response: response.request.method in ('GET', 'QUERY') and '/products/search' in response.url
    ) as search_response:
        home.search(unknown_keyword)
    assert search_response.value.status == 200
    expect(home.search_term()).to_have_text(unknown_keyword)
    expect(home.search_result_count()).to_contain_text('0 products found')
    expect(home.product_cards()).to_have_count(0)


@pytest.mark.ui
@pytest.mark.regression
def test_search_reset_restores_product_catalog(page, app_config):
    '''Objective: verify resetting search filter. Precondition: active search filtering out products. Expected Result: input clears and full catalog page restores.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    home.open()
    expect(home.product_cards().first).to_be_visible()
    initial_count = home.product_cards().count()
    assert initial_count > 1

    with page.expect_response(
        lambda response: response.request.method in ('GET', 'QUERY') and '/products/search' in response.url
    ) as search_response:
        home.search('zzzznonexistenttool999')
    assert search_response.value.status == 200
    expect(home.product_cards()).to_have_count(0)

    home.reset_search()
    expect(home.search_input()).to_have_value('')
    expect(home.search_caption()).to_have_count(0)
    expect(home.product_cards()).to_have_count(initial_count)


@pytest.mark.ui
@pytest.mark.regression
@pytest.mark.parametrize('sort_value,descending', [('price,asc', False), ('price,desc', True)], ids=['price-ascending', 'price-descending'])
def test_sort_by_price_products_ordered_correctly(page, app_config, sort_value, descending):
    '''Objective: verify price sorting. Precondition: loaded product catalog. Expected Result: displayed product prices follow the selected ascending or descending order.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    home.open()
    expect(home.product_names().first).to_be_visible()
    with page.expect_response(
        lambda response: response.request.method in ('GET', 'QUERY') and response.url.split('?')[0].endswith('/products')
    ) as sort_response:
        home.sort_by(sort_value)
    assert sort_response.value.status == 200
    products = sort_response.value.json()['data']
    assert len(products) > 1
    expect(home.product_names()).to_have_text([product['name'] for product in products])
    prices = [parse_price(price) for price in home.product_prices().all_inner_texts()]
    assert len(prices) == len(products)
    assert prices == sorted(prices, reverse=descending), f'Incorrect price order: {prices}'


@pytest.mark.ui
@pytest.mark.regression
def test_price_slider_reduce_maximum_products_within_range(page, app_config):
    '''Objective: verify price range filtering via slider. Precondition: loaded product catalog. Expected Result: slider value drops, catalog refreshes, and all prices stay within selected range.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    home.open()
    expect(home.product_names().first).to_be_visible()
    slider = home.max_price_slider()
    expect(slider).to_be_visible()
    before = int(slider.get_attribute('aria-valuenow'))
    with page.expect_response(
        lambda r: r.request.method in ('GET', 'QUERY') and r.url.split('?')[0].endswith('/products')
    ) as response:
        home.adjust_max_price('PageDown')
    assert response.value.status == 200
    after = int(slider.get_attribute('aria-valuenow'))
    minimum = parse_price(home.min_price_slider().get_attribute('aria-valuenow'))
    assert after < before
    products = response.value.json()['data']
    assert products
    expect(home.product_names()).to_have_text([product['name'] for product in products])
    prices = [parse_price(price) for price in home.product_prices().all_inner_texts()]
    assert len(prices) == len(products)
    assert all(minimum <= price <= after for price in prices), f'Prices outside selected range: {prices}'


@pytest.mark.ui
@pytest.mark.regression
def test_footer_github_link_opens_new_tab_with_toolshop_repo(page, app_config):
    '''Objective: verify GitHub footer link opens a new tab. Precondition: loaded home page with single tab. Expected Result: popup tab opens pointing to Toolshop GitHub repository and closes cleanly.'''
    home = HomePage(page, app_config['base_url'], app_config['route_prefix'])
    footer = FooterComponent(page)
    home.open()
    expect(footer.github_link()).to_be_visible()
    expect(footer.github_link()).to_have_attribute('target', '_blank')
    expect(footer.github_link()).to_have_attribute('href', _GITHUB_REPO_URL_PATTERN)
    assert len(page.context.pages) == 1

    new_tab = footer.open_github_in_new_tab()
    try:
        assert new_tab is not page
        assert len(page.context.pages) == 2
        expect(new_tab).to_have_url(_GITHUB_REPO_URL_PATTERN, timeout=15000)
    finally:
        if not new_tab.is_closed():
            new_tab.close()
    assert len(page.context.pages) == 1
