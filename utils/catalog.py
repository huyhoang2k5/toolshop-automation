from typing import Any, Mapping

from playwright.sync_api import APIRequestContext


def is_product_in_stock(product: Mapping[str, Any], *, min_stock: int = 1) -> bool:
    """Return True when a non-rental catalog product is available to purchase."""
    if bool(product.get('is_rental')):
        return False
    in_stock = product.get('in_stock')
    if isinstance(in_stock, bool):
        return in_stock
    stock = product.get('stock')
    if isinstance(stock, (int, float)):
        return stock >= min_stock
    return False


def is_product_out_of_stock(product: Mapping[str, Any]) -> bool:
    """Return True when a non-rental catalog product is explicitly out of stock."""
    if bool(product.get('is_rental')):
        return False
    in_stock = product.get('in_stock')
    if isinstance(in_stock, bool):
        return not in_stock
    stock = product.get('stock')
    if isinstance(stock, (int, float)):
        return stock <= 0
    return False


def find_catalog_product(
    api_context: APIRequestContext,
    *,
    in_stock: bool,
    min_stock: int = 1,
    keyword: str | None = None,
) -> dict[str, Any]:
    """Scan /products or /products/search pages dynamically to find a matching product."""
    normalized_keyword = keyword.strip() if isinstance(keyword, str) and keyword.strip() else None
    endpoint = '/products/search' if normalized_keyword else '/products'
    page = 1
    last_page = 1
    while page <= last_page:
        params: dict[str, Any] = {'page': page}
        if normalized_keyword:
            params['q'] = normalized_keyword
        response = api_context.get(endpoint, params=params)
        if response.status != 200:
            raise RuntimeError(
                f'Failed to query {endpoint} page {page}: HTTP {response.status}.'
            )
        body = response.json()
        if not isinstance(body, dict) or not isinstance(body.get('data'), list):
            raise RuntimeError(f'Unexpected {endpoint} payload on page {page}.')

        if isinstance(body.get('last_page'), int) and body['last_page'] >= 1:
            last_page = body['last_page']

        items = body['data']
        if not items:
            break

        for product in items:
            if not isinstance(product, dict):
                continue
            name = product.get('name')
            if not product.get('id') or not isinstance(name, str) or not name.strip():
                continue
            if normalized_keyword and normalized_keyword.lower() not in name.lower():
                continue
            matched = (
                is_product_in_stock(product, min_stock=min_stock)
                if in_stock
                else is_product_out_of_stock(product)
            )
            if matched:
                return product

        page += 1

    expected_state = f'in-stock (min_stock={min_stock})' if in_stock else 'out-of-stock'
    filter_desc = f" matching '{normalized_keyword}'" if normalized_keyword else ''
    raise RuntimeError(
        f'No suitable non-rental {expected_state} product{filter_desc} found across {last_page} catalog page(s).'
    )
