import base64
import json
import re
import time
from pathlib import Path
from typing import Any, Mapping

from playwright.sync_api import APIRequestContext, Browser, Page, Playwright, expect

from pages.login_page import LoginPage
from utils.security import RedactedDict, SecretStr

_TOKEN_REFRESH_BUFFER_SECONDS = 30
_FALLBACK_TTL_BY_ENV = {'prod': 240.0, 'buggy': 3600.0}


def decode_jwt_exp(token: str) -> float | None:
    """Extract numeric 'exp' claim from a JWT without verifying signature."""
    cleaned = token.strip().strip('"').strip("'")
    parts = cleaned.split('.')
    if len(parts) != 3:
        return None
    payload_b64 = parts[1]
    padding = '=' * (-len(payload_b64) % 4)
    try:
        decoded = base64.urlsafe_b64decode(payload_b64 + padding).decode('utf-8')
        claims = json.loads(decoded)
    except (ValueError, UnicodeDecodeError):
        return None
    exp = claims.get('exp') if isinstance(claims, dict) else None
    return float(exp) if isinstance(exp, (int, float)) else None


def register_user_via_api(api_context: APIRequestContext, payload: Mapping[str, Any]) -> RedactedDict:
    """Register a user via POST /users/register and return metadata without exposing secrets."""
    response = api_context.post('/users/register', data=dict(payload))
    if response.status not in (200, 201):
        raise RuntimeError(f'Account registration failed: HTTP {response.status}')
    body = response.json()
    if not isinstance(body, dict):
        raise RuntimeError('Unexpected non-object JSON response from /users/register.')
    return RedactedDict({
        **payload,
        'registration_status': response.status,
        'registration_body': RedactedDict(body),
    })


def login_via_api(
    api_context: APIRequestContext,
    email: str,
    password: str,
    *,
    default_ttl_seconds: float = 240.0,
) -> RedactedDict:
    """Authenticate via POST /users/login and return token metadata with expiry."""
    response = api_context.post('/users/login', data={'email': email, 'password': password})
    if response.status != 200:
        raise RuntimeError(f'API login failed: HTTP {response.status}')
    body = response.json()
    if not isinstance(body, dict):
        raise RuntimeError('Unexpected non-object JSON response from /users/login.')
    token = body.get('access_token')
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError('Missing access_token in login response.')

    now = time.time()
    expires_in = body.get('expires_in')
    jwt_exp = decode_jwt_exp(token)
    if jwt_exp is not None:
        expires_at = jwt_exp
    elif isinstance(expires_in, (int, float)) and expires_in > 0:
        expires_at = now + float(expires_in)
    else:
        expires_at = now + default_ttl_seconds

    return RedactedDict({
        'access_token': SecretStr(token),
        'expires_at': expires_at,
        'obtained_at': now,
    })


def logout_via_api(playwright: Playwright, api_url: str, token: str) -> int | None:
    """Revoke a bearer token via GET /users/logout (best-effort cleanup)."""
    if not token:
        return None
    context = playwright.request.new_context(
        base_url=api_url,
        extra_http_headers={
            'Accept': 'application/json',
            'Authorization': f'Bearer {token}',
        },
        timeout=15000,
    )
    try:
        response = context.get('/users/logout')
        return response.status
    except Exception:
        return None
    finally:
        context.dispose()


def extract_browser_auth_tokens(page: Page) -> list[str]:
    """Extract unique non-empty auth tokens from localStorage and sessionStorage."""
    if page.is_closed():
        return []
    try:
        raw_values = page.evaluate(
            """() => [
                window.localStorage.getItem('auth-token'),
                window.sessionStorage.getItem('auth-token')
            ]"""
        )
    except Exception:
        return []

    tokens: list[str] = []
    if isinstance(raw_values, list):
        for raw in raw_values:
            if isinstance(raw, str):
                cleaned = raw.strip().strip('"').strip("'")
                if cleaned and cleaned not in tokens:
                    tokens.append(cleaned)
    return tokens


def revoke_page_auth_token(playwright: Playwright, api_url: str, page: Page) -> None:
    """Best-effort revocation of active browser auth tokens across local/sessionStorage."""
    for token in extract_browser_auth_tokens(page):
        logout_via_api(playwright, api_url, token)


def extract_saved_auth_tokens(*state_paths: Path) -> list[str]:
    """Extract unique auth tokens stored in storage_state or session_storage JSON files."""
    tokens: list[str] = []
    for path in state_paths:
        if not path.is_file():
            continue
        try:
            raw = json.loads(path.read_text(encoding='utf-8'))
        except ValueError:
            continue
        if not isinstance(raw, dict):
            continue
        candidates: list[str] = []
        if 'auth-token' in raw:
            candidates.append(str(raw['auth-token']))
        for origin_entry in raw.get('origins', []):
            for item in origin_entry.get('localStorage', []):
                if item.get('name') == 'auth-token':
                    candidates.append(str(item.get('value', '')))
        for candidate in candidates:
            cleaned = candidate.strip().strip('"').strip("'")
            if cleaned and cleaned not in tokens:
                tokens.append(cleaned)
    return tokens


class TokenSession:
    """Manages an environment-bound API bearer token with automatic expiry refresh."""

    def __init__(
        self,
        *,
        playwright: Playwright,
        app_config: Mapping[str, str],
        email: str,
        password: str,
    ) -> None:
        self._playwright = playwright
        self._test_env = app_config['test_env']
        self._api_url = app_config['api_url']
        self._email = email
        self._password = password
        self._token: str | None = None
        self._expires_at: float = 0.0

    def _is_stale(self) -> bool:
        if not self._token:
            return True
        return (self._expires_at - time.time()) <= _TOKEN_REFRESH_BUFFER_SECONDS

    def get_token(self, *, expected_env: str | None = None, expected_api_url: str | None = None) -> str:
        if expected_env is not None and expected_env != self._test_env:
            raise RuntimeError(
                f'Token environment mismatch: token belongs to {self._test_env!r}, not {expected_env!r}.'
            )
        if expected_api_url is not None and expected_api_url != self._api_url:
            raise RuntimeError('Token API URL mismatch across environments.')

        if self._is_stale():
            ttl = _FALLBACK_TTL_BY_ENV.get(self._test_env, 240.0)
            ctx = self._playwright.request.new_context(
                base_url=self._api_url,
                extra_http_headers={'Accept': 'application/json'},
                timeout=30000,
            )
            try:
                info = login_via_api(
                    ctx,
                    self._email,
                    self._password,
                    default_ttl_seconds=ttl,
                )
            finally:
                ctx.dispose()
            self._token = info['access_token']
            self._expires_at = info['expires_at']
        assert self._token is not None
        return SecretStr(self._token)

    def invalidate(self) -> None:
        if self._token:
            logout_via_api(self._playwright, self._api_url, self._token)
            self._token = None
            self._expires_at = 0.0


def _extract_auth_token_exp(state_data: dict[str, Any], session_data: dict[str, str]) -> float | None:
    for origin_entry in state_data.get('origins', []):
        for item in origin_entry.get('localStorage', []):
            if 'token' in str(item.get('name', '')).lower():
                exp = decode_jwt_exp(str(item.get('value', '')))
                if exp is not None:
                    return exp
    for key, value in session_data.items():
        if 'token' in key.lower():
            exp = decode_jwt_exp(str(value))
            if exp is not None:
                return exp
    return None


class StorageStateManager:
    """Manages browser storage state and sessionStorage snapshots with expiry refresh."""

    def __init__(
        self,
        *,
        browser: Browser,
        browser_context_args: Mapping[str, Any],
        app_config: Mapping[str, str],
        email: str,
        password: str,
        state_dir: Path,
    ) -> None:
        self._browser = browser
        self._browser_context_args = dict(browser_context_args)
        self._test_env = app_config['test_env']
        self._base_url = app_config['base_url']
        self._route_prefix = app_config['route_prefix']
        self._email = email
        self._password = password
        self._state_path = state_dir / 'storage_state.json'
        self._session_path = state_dir / 'session_storage.json'
        self._meta_path = state_dir / 'auth_meta.json'

    def _is_valid_cached_state(self) -> bool:
        if not (self._state_path.is_file() and self._meta_path.is_file()):
            return False
        try:
            meta = json.loads(self._meta_path.read_text(encoding='utf-8'))
        except ValueError:
            return False
        if meta.get('test_env') != self._test_env or meta.get('base_url') != self._base_url:
            return False
        expires_at = meta.get('expires_at')
        if not isinstance(expires_at, (int, float)):
            return False
        return (float(expires_at) - time.time()) > _TOKEN_REFRESH_BUFFER_SECONDS

    def ensure_valid(self) -> tuple[Path, dict[str, str]]:
        if self._is_valid_cached_state():
            session_data = (
                json.loads(self._session_path.read_text(encoding='utf-8'))
                if self._session_path.is_file()
                else {}
            )
            return self._state_path, session_data

        context = self._browser.new_context(**self._browser_context_args)
        try:
            page = context.new_page()
            login = LoginPage(page, self._base_url, self._route_prefix)
            login.open()
            login.login(self._email, self._password)
            expect(page).to_have_url(re.compile(r'/account/?$'), timeout=30000)

            state_data = context.storage_state(path=str(self._state_path))
            raw_session = page.evaluate('JSON.stringify(sessionStorage)')
            session_data = json.loads(raw_session) if raw_session else {}
            if session_data:
                self._session_path.write_text(json.dumps(session_data), encoding='utf-8')
            elif self._session_path.is_file():
                self._session_path.unlink()

            now = time.time()
            jwt_exp = _extract_auth_token_exp(state_data, session_data)
            ttl = _FALLBACK_TTL_BY_ENV.get(self._test_env, 240.0)
            expires_at = jwt_exp if jwt_exp is not None else (now + ttl)
            self._meta_path.write_text(
                json.dumps({
                    'test_env': self._test_env,
                    'base_url': self._base_url,
                    'obtained_at': now,
                    'expires_at': expires_at,
                }),
                encoding='utf-8',
            )
            return self._state_path, session_data
        finally:
            context.close()
