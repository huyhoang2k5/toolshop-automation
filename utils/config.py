import os
from pathlib import Path
from types import MappingProxyType
from urllib.parse import urlsplit

from dotenv import dotenv_values

VALID_ENVS = ('prod', 'buggy')
REQUIRED_KEYS = ('BASE_URL', 'API_URL')
_ENV_FILE_MAP = {
    'prod': ('.env.prod', '.env', '.env.example'),
    'buggy': ('.env.buggy', '.env', '.env.buggy.example'),
}


def _validate_http_url(url: str, key_name: str) -> str:
    cleaned = url.strip().rstrip('/')
    parsed = urlsplit(cleaned)
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        raise ValueError(
            f"Invalid {key_name}: expected an http/https URL with host, got {url!r}."
        )
    return cleaned


def _resolve_env_values(root_dir: Path, target_env: str | None) -> dict[str, str]:
    if target_env is None:
        dotenv_path = root_dir / '.env'
        file_values = (
            {k: v for k, v in dotenv_values(dotenv_path).items() if v is not None}
            if dotenv_path.is_file()
            else {}
        )
        file_env = file_values.get('TEST_ENV', '').strip().lower()
        os_env = os.environ.get('TEST_ENV', '').strip().lower()
        merged = {} if (os_env and file_env and os_env != file_env) else dict(file_values)
        for key in ('BASE_URL', 'API_URL', 'TEST_ENV', 'ROUTE_PREFIX'):
            if key in os.environ:
                merged[key] = os.environ[key]
        return merged

    normalized_target = target_env.strip().lower()
    if normalized_target not in VALID_ENVS:
        raise ValueError(
            f"Unsupported target environment {target_env!r}. Expected one of: {', '.join(VALID_ENVS)}."
        )

    selected_values: dict[str, str] = {}
    for candidate_name in _ENV_FILE_MAP[normalized_target]:
        candidate_path = root_dir / candidate_name
        if not candidate_path.is_file():
            continue
        parsed_values = {
            k: v for k, v in dotenv_values(candidate_path).items() if v is not None
        }
        candidate_env = parsed_values.get('TEST_ENV', '').strip().lower()
        if candidate_name == '.env' and candidate_env != normalized_target:
            continue
        selected_values = parsed_values
        break

    # Allow explicit OS/CI env vars only if they belong to the same target environment.
    env_override = os.environ.get('TEST_ENV', '').strip().lower()
    if env_override and env_override != normalized_target:
        raise ValueError(
            f"Conflicting environment configuration: --env={normalized_target} "
            f"conflicts with TEST_ENV={env_override!r} in process environment."
        )
    for key in ('BASE_URL', 'API_URL', 'TEST_ENV', 'ROUTE_PREFIX'):
        if key in os.environ:
            selected_values[key] = os.environ[key]
    selected_values.setdefault('TEST_ENV', normalized_target)
    return selected_values


def load_app_config(root_dir: Path, target_env: str | None = None) -> MappingProxyType:
    """Load, validate, and freeze environment configuration for Toolshop tests."""
    values = _resolve_env_values(root_dir, target_env)

    missing = [key for key in REQUIRED_KEYS if not values.get(key, '').strip()]
    if missing:
        raise ValueError(
            f"Missing required environment configuration: {', '.join(missing)}. "
            "Create '.env' from '.env.example' or '.env.buggy.example', "
            "or pass '--env=prod' / '--env=buggy'."
        )

    base_url = _validate_http_url(values['BASE_URL'], 'BASE_URL')
    api_url = _validate_http_url(values['API_URL'], 'API_URL')
    test_env = values.get('TEST_ENV', 'prod').strip().lower() or 'prod'
    if test_env not in VALID_ENVS:
        raise ValueError(
            f"Invalid TEST_ENV={test_env!r}. Expected one of: {', '.join(VALID_ENVS)}."
        )

    base_host = urlsplit(base_url).netloc.lower()
    api_host = urlsplit(api_url).netloc.lower()
    if test_env == 'prod' and ('with-bugs' in base_host or 'with-bugs' in api_host):
        raise ValueError(
            "Cross-environment mismatch: TEST_ENV='prod' cannot point to 'with-bugs' hosts."
        )
    if test_env == 'buggy' and (
        base_host == 'practicesoftwaretesting.com'
        or api_host == 'api.practicesoftwaretesting.com'
    ):
        raise ValueError(
            "Cross-environment mismatch: TEST_ENV='buggy' cannot point to production hosts. "
            "Use '--env=buggy' or set matching BUGGY URLs."
        )

    route_prefix = values.get('ROUTE_PREFIX', '').strip().rstrip('/')
    return MappingProxyType({
        'base_url': base_url,
        'api_url': api_url,
        'test_env': test_env,
        'route_prefix': route_prefix,
    })
