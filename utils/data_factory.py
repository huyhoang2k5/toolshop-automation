import re
import secrets
import string
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import uuid4

from utils.security import RedactedDict, SecretStr

_SPECIAL_CHARS = '!@#$%^&*-_=+'
_REQUIRED_USER_FIELDS = ('first_name', 'last_name', 'email', 'password', 'dob')


def generate_strong_password(length: int = 16) -> SecretStr:
    """Generate a cryptographically random password meeting complexity rules."""
    if length < 12:
        raise ValueError(f'Password length must be at least 12 characters, got {length}.')

    required = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice(_SPECIAL_CHARS),
    ]
    alphabet = string.ascii_letters + string.digits + _SPECIAL_CHARS
    remaining = [secrets.choice(alphabet) for _ in range(length - len(required))]
    chars = required + remaining
    secrets.SystemRandom().shuffle(chars)
    return SecretStr(''.join(chars))


def build_user_payload(test_env: str, *, overrides: dict[str, Any] | None = None) -> RedactedDict:
    """Build and validate a unique customer registration payload for PROD or BUGGY."""
    normalized_env = test_env.strip().lower()
    if normalized_env not in ('prod', 'buggy'):
        raise ValueError(f"Unsupported test_env {test_env!r}; expected 'prod' or 'buggy'.")

    address = {
        'street': 'Test Street',
        'house_number': '12',
        'city': 'Amsterdam',
        'state': 'North Holland',
        'country': 'Netherlands',
        'postal_code': '1012AB',
    }
    payload: dict[str, Any] = {
        'first_name': 'Automation',
        'last_name': 'Tester',
        'email': f'toolshop-{uuid4().hex}@example.com',
        'password': generate_strong_password(),
        'phone': '0612345678',
        'dob': '1995-05-15',
    }
    if normalized_env == 'buggy':
        payload.update({
            'address': f"{address['street']} {address['house_number']}",
            'city': address['city'],
            'state': address['state'],
            'country': address['country'],
            'postcode': address['postal_code'],
        })
    else:
        payload['address'] = address

    if overrides:
        payload.update(overrides)

    for field in _REQUIRED_USER_FIELDS:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f'Invalid user payload: field {field!r} must be a non-empty string.')
    if '@' not in payload['email']:
        raise ValueError(f"Invalid user payload email format: {payload['email']!r}.")

    return RedactedDict(payload)


def build_invalid_login_payload() -> RedactedDict:
    """Build non-existent random credentials for negative authentication tests."""
    return RedactedDict({
        'email': f'invalid-{uuid4().hex}@example.com',
        'password': generate_strong_password(),
    })


def parse_price(value: str) -> Decimal:
    """Parse a formatted currency string into a Decimal value."""
    cleaned = re.sub(r'[^0-9.]', '', value)
    if not cleaned:
        raise ValueError(f'Unable to parse numeric price from {value!r}.')
    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f'Invalid decimal price format in {value!r}.') from exc


def price_text_pattern(amount: Decimal) -> re.Pattern[str]:
    """Build an exact regex pattern matching formatted dollar prices."""
    return re.compile(r'^\s*\$?' + re.escape(format(amount, '.2f')) + r'\s*$')
