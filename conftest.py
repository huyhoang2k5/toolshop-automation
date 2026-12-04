import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import Playwright, expect

from pages.login_page import LoginPage
from utils.auth import (
    StorageStateManager,
    TokenSession,
    extract_saved_auth_tokens,
    login_via_api,
    logout_via_api,
    register_user_via_api,
    revoke_page_auth_token,
)
from utils.catalog import find_catalog_product
from utils.config import load_app_config
from utils.data_factory import build_user_payload

ROOT_DIR = Path(__file__).resolve().parent


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        '--env',
        action='store',
        default=None,
        choices=['prod', 'buggy'],
        help='Target Toolshop environment override (prod or buggy).',
    )


def _build_one_time_session_init_script(origin: str, session_data: dict[str, str]) -> str:
    return (
        '(() => {'
        "  const flag = '__toolshop_session_seeded__';"
        f'  if (window.location.origin === {json.dumps(origin)} && !window.name.split(" ").includes(flag)) {{'
        '    window.name = window.name ? window.name + " " + flag : flag;'
        f'    Object.entries({json.dumps(session_data)}).forEach(([key, value]) => {{'
        '      if (sessionStorage.getItem(key) === null) sessionStorage.setItem(key, value);'
        '    });'
        '  }'
        '})();'
    )


@pytest.fixture(scope='session', autouse=True)
def configure_test_id(playwright: Playwright):
    playwright.selectors.set_test_id_attribute('data-test')


@pytest.fixture(scope='session')
def app_config(pytestconfig: pytest.Config):
    try:
        return load_app_config(ROOT_DIR, target_env=pytestconfig.getoption('--env'))
    except ValueError as exc:
        raise pytest.UsageError(str(exc)) from exc


@pytest.fixture(scope='session')
def base_url(app_config):
    return app_config['base_url']


@pytest.fixture(scope='session')
def browser_context_args(browser_context_args, app_config):
    return {**browser_context_args, 'base_url': app_config['base_url']}


@pytest.fixture(scope='function')
def api_context(playwright: Playwright, app_config):
    context = playwright.request.new_context(
        base_url=app_config['api_url'],
        extra_http_headers={'Accept': 'application/json'},
        timeout=30000,
    )
    try:
        yield context
    finally:
        context.dispose()


@pytest.fixture(scope='session')
def user_data(app_config):
    return build_user_payload(app_config['test_env'])


@pytest.fixture(scope='session')
def registered_user(playwright: Playwright, app_config, user_data):
    context = playwright.request.new_context(
        base_url=app_config['api_url'],
        extra_http_headers={'Accept': 'application/json'},
        timeout=30000,
    )
    try:
        return register_user_via_api(context, user_data)
    except RuntimeError as exc:
        pytest.fail(str(exc), pytrace=False)
    finally:
        context.dispose()


@pytest.fixture(scope='session')
def token_session(playwright: Playwright, app_config, registered_user):
    session = TokenSession(
        playwright=playwright,
        app_config=app_config,
        email=registered_user['email'],
        password=registered_user['password'],
    )
    try:
        yield session
    finally:
        session.invalidate()


@pytest.fixture(scope='session')
def auth_token(token_session, app_config):
    return token_session.get_token(
        expected_env=app_config['test_env'],
        expected_api_url=app_config['api_url'],
    )


@pytest.fixture(scope='function')
def authenticated_api(playwright: Playwright, app_config, token_session):
    token = token_session.get_token(
        expected_env=app_config['test_env'],
        expected_api_url=app_config['api_url'],
    )
    context = playwright.request.new_context(
        base_url=app_config['api_url'],
        extra_http_headers={
            'Accept': 'application/json',
            'Authorization': f'Bearer {token}',
        },
        timeout=30000,
    )
    try:
        yield context
    finally:
        context.dispose()


@pytest.fixture(scope='session')
def storage_state_manager(
    playwright: Playwright,
    browser,
    browser_context_args,
    app_config,
    registered_user,
    tmp_path_factory,
):
    state_dir = tmp_path_factory.mktemp('auth')
    manager = StorageStateManager(
        browser=browser,
        browser_context_args=browser_context_args,
        app_config=app_config,
        email=registered_user['email'],
        password=registered_user['password'],
        state_dir=state_dir,
    )
    try:
        yield manager
    finally:
        for token in extract_saved_auth_tokens(
            state_dir / 'storage_state.json',
            state_dir / 'session_storage.json',
        ):
            logout_via_api(playwright, app_config['api_url'], token)


@pytest.fixture(scope='session')
def storage_state(storage_state_manager):
    state_path, _ = storage_state_manager.ensure_valid()
    return state_path


@pytest.fixture(scope='function')
def authenticated_page(new_context, storage_state_manager, app_config):
    state_path, session_data = storage_state_manager.ensure_valid()
    context = new_context(storage_state=str(state_path))
    if session_data:
        url = urlsplit(app_config['base_url'])
        origin = f'{url.scheme}://{url.netloc}'
        context.add_init_script(
            script=_build_one_time_session_init_script(origin, session_data)
        )
    yield context.new_page()


@pytest.fixture(scope='function')
def user_factory(playwright: Playwright, api_context, app_config):
    created_tokens: list[str] = []

    def _create_user(*, overrides=None, with_token: bool = False):
        payload = build_user_payload(app_config['test_env'], overrides=overrides)
        user = register_user_via_api(api_context, payload)
        if with_token:
            login_info = login_via_api(api_context, user['email'], user['password'])
            user['access_token'] = login_info['access_token']
            created_tokens.append(login_info['access_token'])
        return user

    try:
        yield _create_user
    finally:
        for token in created_tokens:
            logout_via_api(playwright, app_config['api_url'], token)


@pytest.fixture(scope='function')
def isolated_authenticated_api(playwright: Playwright, app_config, user_factory):
    user = user_factory(with_token=True)
    context = playwright.request.new_context(
        base_url=app_config['api_url'],
        extra_http_headers={
            'Accept': 'application/json',
            'Authorization': f"Bearer {user['access_token']}",
        },
        timeout=30000,
    )
    try:
        yield context, user
    finally:
        context.dispose()


@pytest.fixture(scope='function')
def isolated_authenticated_page(playwright: Playwright, new_context, app_config, user_factory):
    user = user_factory()
    context = new_context()
    page = context.new_page()
    login = LoginPage(page, app_config['base_url'], app_config['route_prefix'])
    login.open()
    login.login(user['email'], user['password'])
    expect(page).to_have_url(re.compile(r'/account/?$'), timeout=30000)
    try:
        yield page, user
    finally:
        revoke_page_auth_token(playwright, app_config['api_url'], page)


@pytest.fixture(scope='function')
def in_stock_product(api_context):
    try:
        return find_catalog_product(api_context, in_stock=True, min_stock=3)
    except RuntimeError as exc:
        pytest.fail(str(exc), pytrace=False)


@pytest.fixture(scope='function')
def out_of_stock_product(api_context):
    try:
        return find_catalog_product(api_context, in_stock=False)
    except RuntimeError as exc:
        pytest.fail(str(exc), pytrace=False)
