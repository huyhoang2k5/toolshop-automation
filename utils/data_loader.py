import csv
import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _resolve_data_path(relative_path: str | Path, root_dir: Path | None = None) -> Path:
    base = (root_dir or PROJECT_ROOT).resolve()
    candidate = Path(relative_path)
    resolved = (candidate if candidate.is_absolute() else base / candidate).resolve()
    if not resolved.is_relative_to(base):
        raise ValueError(f'Data path {relative_path!r} escapes project root {base}.')
    if not resolved.is_file():
        raise FileNotFoundError(f'Test data file not found: {resolved}')
    return resolved


def load_json_data(relative_path: str | Path, *, root_dir: Path | None = None) -> Any:
    """Load and parse a JSON test data file with existence and syntax validation."""
    path = _resolve_data_path(relative_path, root_dir=root_dir)
    raw = path.read_text(encoding='utf-8').strip()
    if not raw:
        raise ValueError(f'JSON test data file is empty: {path}')
    return json.loads(raw)


def load_csv_data(
    relative_path: str | Path, *, root_dir: Path | None = None
) -> list[dict[str, str]]:
    """Load a CSV test data file as a list of row dicts, ensuring non-empty content."""
    path = _resolve_data_path(relative_path, root_dir=root_dir)
    with path.open('r', encoding='utf-8', newline='') as handle:
        rows = [dict(row) for row in csv.DictReader(handle)]
    if not rows:
        raise ValueError(f'CSV test data file contains no data rows: {path}')
    return rows


def load_search_keywords(
    relative_path: str | Path = 'data/search_data.json', *, root_dir: Path | None = None
) -> list[str]:
    """Load and validate product search keywords from JSON data."""
    records = load_json_data(relative_path, root_dir=root_dir)
    if not isinstance(records, list) or not records:
        raise ValueError(f'Expected a non-empty list in {relative_path}.')

    keywords: list[str] = []
    for index, item in enumerate(records):
        if not isinstance(item, dict):
            raise ValueError(f'Item #{index} in {relative_path} must be a JSON object.')
        keyword = item.get('keyword')
        if not isinstance(keyword, str) or not keyword.strip():
            raise ValueError(
                f"Item #{index} in {relative_path} must contain a non-empty string 'keyword'."
            )
        keywords.append(keyword.strip())
    return keywords


def load_contact_data(
    relative_path: str | Path = 'data/contact_data.json', *, root_dir: Path | None = None
) -> dict[str, str]:
    """Load and validate valid contact form submission data from JSON."""
    payload = load_json_data(relative_path, root_dir=root_dir)
    if not isinstance(payload, dict):
        raise ValueError(f'Expected a JSON object in {relative_path}.')

    required = ('first_name', 'last_name', 'email', 'subject', 'message')
    cleaned: dict[str, str] = {}
    for field in required:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f'Field {field!r} in {relative_path} must be a non-empty string.'
            )
        cleaned[field] = value.strip()
    if len(cleaned['message']) < 50:
        raise ValueError(
            f"Field 'message' in {relative_path} must be at least 50 characters."
        )
    return cleaned


def load_checkout_data(
    relative_path: str | Path = 'data/checkout_data.json', *, root_dir: Path | None = None
) -> dict[str, Any]:
    """Load and validate billing address and synthetic payment data from JSON."""
    payload = load_json_data(relative_path, root_dir=root_dir)
    if not isinstance(payload, dict):
        raise ValueError(f'Expected a JSON object in {relative_path}.')

    address = payload.get('billing_address')
    if not isinstance(address, dict):
        raise ValueError(f"Field 'billing_address' in {relative_path} must be a JSON object.")
    required_address_fields = (
        'country_code',
        'country_name',
        'postal_code',
        'house_number',
        'street',
        'city',
        'state',
    )
    cleaned_address: dict[str, str] = {}
    for field in required_address_fields:
        value = address.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Field 'billing_address.{field}' in {relative_path} must be a non-empty string."
            )
        cleaned_address[field] = value.strip()

    payment_methods = payload.get('payment_methods')
    if not isinstance(payment_methods, dict) or not payment_methods:
        raise ValueError(f"Field 'payment_methods' in {relative_path} must be a non-empty object.")

    return {
        'billing_address': cleaned_address,
        'payment_methods': payment_methods,
    }
