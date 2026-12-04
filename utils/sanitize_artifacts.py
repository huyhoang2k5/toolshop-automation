import argparse
import json
import os
import re
import sys
import tempfile
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any

_REDACTED = '***REDACTED***'
_REDACTED_JWT = '***REDACTED_JWT***'

_SENSITIVE_KEYS = frozenset({
    'password',
    'password_hash',
    'passwd',
    'pwd',
    'current_password',
    'new_password',
    'new_password_confirmation',
    'access_token',
    'refresh_token',
    'id_token',
    'auth_token',
    'token',
    'secret',
    'client_secret',
    'api_key',
    'apikey',
    'authorization',
})
_SENSITIVE_HEADER_NAMES = frozenset({
    'authorization',
    'proxy-authorization',
    'cookie',
    'set-cookie',
    'x-auth-token',
    'x-api-key',
    'x-xsrf-token',
    'x-csrf-token',
})
_SENSITIVE_QUERY_KEYS = frozenset({
    'password',
    'passwd',
    'pwd',
    'token',
    'access_token',
    'refresh_token',
    'id_token',
    'auth',
    'auth_token',
    'secret',
    'client_secret',
    'api_key',
    'apikey',
    'session',
    'session_id',
})
_SENSITIVE_SELECTOR_KEYWORDS = ('password', 'passwd', 'passphrase', 'secret', 'token', 'apikey', 'api_key')
_BENIGN_VALUES = frozenset({'', _REDACTED, _REDACTED_JWT, 'bearer', 'null', 'none', 'undefined', 'true', 'false'})

_KEYS_ALTERNATION = '|'.join(sorted(_SENSITIVE_KEYS))
_QUERY_KEYS_ALTERNATION = '|'.join(sorted(_SENSITIVE_QUERY_KEYS))

_JWT_PATTERN = re.compile(r'eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}')
_BEARER_PATTERN = re.compile(r'(Bearer\s+)(?!\*\*\*REDACTED\*\*\*)([A-Za-z0-9._-]{8,})', re.IGNORECASE)
_JSON_KV_PATTERN = re.compile(
    rf'("(?P<k>{_KEYS_ALTERNATION})"\s*:\s*")(?!\*\*\*REDACTED)(?P<v>(?:[^"\\]|\\.)*)(")',
    re.IGNORECASE,
)
_ESCAPED_JSON_KV_PATTERN = re.compile(
    rf'(\\"(?P<k>{_KEYS_ALTERNATION})\\"\s*:\s*\\")(?!\*\*\*REDACTED)(?P<v>[^"\\]*(?:\\\\.[^"\\]*)*)(\\")',
    re.IGNORECASE,
)
_UNICODE_JSON_KV_PATTERN = re.compile(
    rf'(\\u0022(?P<k>{_KEYS_ALTERNATION})\\u0022\s*:\s*\\u0022)(?!\*\*\*REDACTED)(?P<v>[^"\\]*(?:\\\\.[^"\\]*)*)(\\u0022)',
    re.IGNORECASE,
)
_FORM_KV_PATTERN = re.compile(
    rf'((?:^|[?&;\s])(?P<k>{_QUERY_KEYS_ALTERNATION})=)(?!\*\*\*REDACTED)(?P<v>[^&#\s"\']+)',
    re.IGNORECASE,
)
_HEADER_LINE_PATTERN = re.compile(
    r'^(\s*(?:authorization|proxy-authorization|cookie|set-cookie|x-auth-token|x-api-key)\s*:\s*)(?!\*\*\*REDACTED)(.+)$',
    re.IGNORECASE | re.MULTILINE,
)

_TRACE_TEXT_EXTENSIONS = ('.trace', '.network', '.json', '.txt', '.stacks', '.html')
_VERIFY_TEXT_EXTENSIONS = ('.trace', '.network', '.json', '.stacks')
_REPORT_AND_LOG_EXTENSIONS = ('.html', '.log', '.txt')


def _is_sensitive_key(name: Any) -> bool:
    return isinstance(name, str) and name.strip().lower() in _SENSITIVE_KEYS


def _is_sensitive_storage_key(name: Any) -> bool:
    if not isinstance(name, str):
        return False
    lower = name.strip().lower()
    return any(tok in lower for tok in ('token', 'auth', 'secret', 'password', 'session', 'cookie', 'key'))


def _is_sensitive_selector_or_attr(attrs: dict[str, Any]) -> bool:
    if str(attrs.get('type', '')).strip().lower() == 'password':
        return True
    for attr_key in ('id', 'name', 'data-test', 'placeholder', 'aria-label'):
        val = str(attrs.get(attr_key, '')).strip().lower()
        if any(kw in val for kw in _SENSITIVE_SELECTOR_KEYWORDS):
            return True
    return False


def _is_nonempty_secret(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    stripped = value.strip()
    return bool(stripped) and not stripped.startswith('***REDACTED')


def sanitize_url(url: str) -> str:
    """Redact sensitive query parameters embedded inside URLs."""
    parsed = urllib.parse.urlsplit(url)
    if not parsed.query:
        return url
    pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    changed = False
    cleaned_pairs: list[tuple[str, str]] = []
    for k, v in pairs:
        if k.strip().lower() in _SENSITIVE_QUERY_KEYS and _is_nonempty_secret(v):
            cleaned_pairs.append((k, _REDACTED))
            changed = True
        else:
            cleaned_pairs.append((k, v))
    if not changed:
        return url
    new_query = '&'.join(f'{urllib.parse.quote_plus(k)}={v if v == _REDACTED else urllib.parse.quote_plus(v)}' for k, v in cleaned_pairs)
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, new_query, parsed.fragment))


def sanitize_text(content: str, *, extra_literals: tuple[str, ...] = ()) -> str:
    """Redact credentials, JWTs, sensitive headers, URL params, and known secret literals."""
    sanitized = _JWT_PATTERN.sub(_REDACTED_JWT, content)
    sanitized = _BEARER_PATTERN.sub(rf'\1{_REDACTED}', sanitized)
    sanitized = _HEADER_LINE_PATTERN.sub(rf'\g<1>{_REDACTED}', sanitized)
    sanitized = _JSON_KV_PATTERN.sub(rf'\g<1>{_REDACTED}\4', sanitized)
    sanitized = _ESCAPED_JSON_KV_PATTERN.sub(rf'\g<1>{_REDACTED}\4', sanitized)
    sanitized = _UNICODE_JSON_KV_PATTERN.sub(rf'\g<1>{_REDACTED}\4', sanitized)
    sanitized = _FORM_KV_PATTERN.sub(rf'\g<1>{_REDACTED}', sanitized)
    for literal in extra_literals:
        if literal and literal in sanitized:
            sanitized = sanitized.replace(literal, _REDACTED)
    return sanitized


def _collect_trace_secrets(trace_lines: list[str]) -> tuple[set[str], list[str]]:
    """Collect Playwright callIds and runtime secret values correlated with sensitive actions."""
    secret_call_ids: set[str] = set()
    secret_values: set[str] = set()

    def _add_secret(val: Any) -> None:
        if isinstance(val, str):
            stripped = val.strip()
            if len(stripped) >= 6 and stripped.lower() not in _BENIGN_VALUES and not stripped.startswith('***REDACTED'):
                secret_values.add(stripped)

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            if node.get('type') == 'before' and node.get('method') in ('fill', 'type', 'pressSequentially'):
                params = node.get('params') or {}
                selector = str(params.get('selector', '')).lower()
                if any(kw in selector for kw in _SENSITIVE_SELECTOR_KEYWORDS):
                    if node.get('callId'):
                        secret_call_ids.add(str(node['callId']))
                    _add_secret(params.get('value'))
            for k, v in node.items():
                if _is_sensitive_key(k):
                    _add_secret(v)
                else:
                    _walk(v)
        elif isinstance(node, list):
            if len(node) >= 2 and node[0] == 'INPUT' and isinstance(node[1], dict):
                attrs = node[1]
                if _is_sensitive_selector_or_attr(attrs):
                    if attrs.get('__playwright_target__'):
                        secret_call_ids.add(str(attrs['__playwright_target__']))
                    _add_secret(attrs.get('__playwright_value_'))
                    _add_secret(attrs.get('value'))
            for item in node:
                _walk(item)

    for line in trace_lines:
        if not line.strip():
            continue
        try:
            _walk(json.loads(line))
        except ValueError:
            continue

    return secret_call_ids, sorted(secret_values, key=len, reverse=True)


def _sanitize_json_string_payload(raw_str: str, extra_literals: tuple[str, ...]) -> str:
    stripped = raw_str.strip()
    if stripped.startswith(('{', '[')):
        try:
            nested = json.loads(raw_str)
            cleaned_nested = _sanitize_json_obj(nested, extra_literals=extra_literals)
            return json.dumps(cleaned_nested, ensure_ascii=False, separators=(',', ':'))
        except ValueError:
            pass
    if stripped.startswith(('http://', 'https://')) and '?' in stripped:
        raw_str = sanitize_url(raw_str)
    return sanitize_text(raw_str, extra_literals=extra_literals)


def _sanitize_json_obj(
    obj: Any,
    *,
    secret_call_ids: set[str] | None = None,
    extra_literals: tuple[str, ...] = (),
) -> Any:
    if isinstance(obj, dict):
        cleaned: dict[str, Any] = {}
        is_before_secret = (
            obj.get('type') == 'before'
            and secret_call_ids is not None
            and str(obj.get('callId', '')) in secret_call_ids
        )
        for k, v in obj.items():
            key_lower = k.lower()
            if _is_sensitive_key(k) and isinstance(v, str) and _is_nonempty_secret(v):
                cleaned[k] = _REDACTED
            elif key_lower in ('cookies', 'localstorage', 'sessionstorage') and isinstance(v, list):
                items = []
                for entry in v:
                    if isinstance(entry, dict) and 'value' in entry:
                        entry_copy = dict(entry)
                        if key_lower == 'cookies' or _is_sensitive_storage_key(entry.get('name')):
                            if _is_nonempty_secret(str(entry_copy.get('value', ''))):
                                entry_copy['value'] = _REDACTED
                        items.append(_sanitize_json_obj(entry_copy, secret_call_ids=secret_call_ids, extra_literals=extra_literals))
                    else:
                        items.append(_sanitize_json_obj(entry, secret_call_ids=secret_call_ids, extra_literals=extra_literals))
                cleaned[k] = items
            elif key_lower == 'headers' and isinstance(v, list):
                headers_out = []
                for hdr in v:
                    if isinstance(hdr, dict) and str(hdr.get('name', '')).strip().lower() in _SENSITIVE_HEADER_NAMES:
                        hdr_copy = dict(hdr)
                        if _is_nonempty_secret(str(hdr_copy.get('value', ''))):
                            hdr_copy['value'] = _REDACTED
                        headers_out.append(hdr_copy)
                    else:
                        headers_out.append(_sanitize_json_obj(hdr, secret_call_ids=secret_call_ids, extra_literals=extra_literals))
                cleaned[k] = headers_out
            elif key_lower in ('querystring', 'params') and isinstance(v, list):
                params_out = []
                for param in v:
                    if isinstance(param, dict) and (
                        str(param.get('name', '')).strip().lower() in _SENSITIVE_QUERY_KEYS
                        or _is_sensitive_key(param.get('name'))
                    ):
                        p_copy = dict(param)
                        if _is_nonempty_secret(str(p_copy.get('value', ''))):
                            p_copy['value'] = _REDACTED
                        params_out.append(p_copy)
                    else:
                        params_out.append(_sanitize_json_obj(param, secret_call_ids=secret_call_ids, extra_literals=extra_literals))
                cleaned[k] = params_out
            elif is_before_secret and key_lower == 'params' and isinstance(v, dict):
                p_copy = dict(v)
                if 'value' in p_copy and isinstance(p_copy['value'], str):
                    p_copy['value'] = _REDACTED
                cleaned[k] = _sanitize_json_obj(p_copy, secret_call_ids=secret_call_ids, extra_literals=extra_literals)
            elif key_lower in ('url', 'frameurl') and isinstance(v, str):
                cleaned[k] = sanitize_text(sanitize_url(v), extra_literals=extra_literals)
            elif key_lower in ('jsondata', 'text', 'source') and isinstance(v, str):
                cleaned[k] = _sanitize_json_string_payload(v, extra_literals)
            elif isinstance(v, str):
                cleaned[k] = sanitize_text(v, extra_literals=extra_literals)
            else:
                cleaned[k] = _sanitize_json_obj(v, secret_call_ids=secret_call_ids, extra_literals=extra_literals)
        return cleaned

    if isinstance(obj, list):
        if len(obj) >= 2 and obj[0] == 'INPUT' and isinstance(obj[1], dict):
            attrs = dict(obj[1])
            is_secret_input = _is_sensitive_selector_or_attr(attrs) or (
                secret_call_ids is not None and str(attrs.get('__playwright_target__', '')) in secret_call_ids
            )
            if is_secret_input:
                for val_key in ('__playwright_value_', 'value'):
                    if val_key in attrs and isinstance(attrs[val_key], str) and _is_nonempty_secret(attrs[val_key]):
                        attrs[val_key] = _REDACTED
            sanitized_attrs = _sanitize_json_obj(attrs, secret_call_ids=secret_call_ids, extra_literals=extra_literals)
            return ['INPUT', sanitized_attrs] + [
                _sanitize_json_obj(child, secret_call_ids=secret_call_ids, extra_literals=extra_literals)
                for child in obj[2:]
            ]
        return [
            _sanitize_json_obj(item, secret_call_ids=secret_call_ids, extra_literals=extra_literals)
            for item in obj
        ]

    if isinstance(obj, str):
        return sanitize_text(obj, extra_literals=extra_literals)
    return obj


def _sanitize_ndjson_lines(
    lines: list[str],
    *,
    secret_call_ids: set[str],
    extra_literals: tuple[str, ...],
) -> tuple[str, bool]:
    out_lines: list[str] = []
    changed = False
    for line in lines:
        if not line.strip():
            out_lines.append(line)
            continue
        try:
            parsed = json.loads(line)
            sanitized_obj = _sanitize_json_obj(
                parsed,
                secret_call_ids=secret_call_ids,
                extra_literals=extra_literals,
            )
            serialized = json.dumps(sanitized_obj, ensure_ascii=False, separators=(',', ':'))
        except ValueError:
            serialized = sanitize_text(line, extra_literals=extra_literals)
        if serialized != line:
            changed = True
        out_lines.append(serialized)
    return '\n'.join(out_lines) + ('\n' if lines else ''), changed


def _verify_json_obj(obj: Any, path_prefix: str = '$') -> list[str]:
    issues: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = k.lower()
            if _is_sensitive_key(k) and isinstance(v, str) and _is_nonempty_secret(v):
                issues.append(f'unredacted sensitive field {path_prefix}.{k}')
            elif kl == 'cookies' and isinstance(v, list):
                for entry in v:
                    if isinstance(entry, dict) and _is_nonempty_secret(str(entry.get('value', ''))):
                        issues.append(f'unredacted cookie {entry.get("name", "?")} at {path_prefix}')
                        break
            elif kl == 'headers' and isinstance(v, list):
                for hdr in v:
                    if (
                        isinstance(hdr, dict)
                        and str(hdr.get('name', '')).strip().lower() in _SENSITIVE_HEADER_NAMES
                        and _is_nonempty_secret(str(hdr.get('value', '')))
                    ):
                        issues.append(f'unredacted header {hdr.get("name")} at {path_prefix}')
                        break
            elif kl in ('localstorage', 'sessionstorage') and isinstance(v, list):
                for item in v:
                    if (
                        isinstance(item, dict)
                        and _is_sensitive_storage_key(item.get('name'))
                        and _is_nonempty_secret(str(item.get('value', '')))
                    ):
                        issues.append(f'unredacted storage key {item.get("name")} at {path_prefix}')
                        break
            elif kl in ('querystring', 'params') and isinstance(v, list):
                for param in v:
                    if (
                        isinstance(param, dict)
                        and (str(param.get('name', '')).strip().lower() in _SENSITIVE_QUERY_KEYS or _is_sensitive_key(param.get('name')))
                        and _is_nonempty_secret(str(param.get('value', '')))
                    ):
                        issues.append(f'unredacted query/form param {param.get("name")} at {path_prefix}')
                        break
            elif kl in ('url', 'frameurl') and isinstance(v, str) and '?' in v:
                for qk, qv in urllib.parse.parse_qsl(urllib.parse.urlsplit(v).query):
                    if qk.strip().lower() in _SENSITIVE_QUERY_KEYS and _is_nonempty_secret(qv):
                        issues.append(f'unredacted URL query param {qk} at {path_prefix}')
                        break
            elif kl in ('jsondata', 'text', 'source') and isinstance(v, str):
                if v.strip().startswith(('{', '[')):
                    try:
                        issues.extend(_verify_json_obj(json.loads(v), f'{path_prefix}.{k}'))
                        continue
                    except ValueError:
                        pass
                for text_issue in find_residual_secrets(v):
                    issues.append(f'{text_issue} at {path_prefix}.{k}')
            else:
                issues.extend(_verify_json_obj(v, f'{path_prefix}.{k}'))
    elif isinstance(obj, list):
        if len(obj) >= 2 and obj[0] == 'INPUT' and isinstance(obj[1], dict):
            attrs = obj[1]
            if _is_sensitive_selector_or_attr(attrs):
                for val_key in ('__playwright_value_', 'value'):
                    if val_key in attrs and isinstance(attrs[val_key], str) and _is_nonempty_secret(attrs[val_key]):
                        issues.append(f'unredacted password input attribute {val_key} at {path_prefix}')
        for idx, item in enumerate(obj):
            issues.extend(_verify_json_obj(item, f'{path_prefix}[{idx}]'))
    return issues


def find_residual_secrets(content: str, *, extra_literals: tuple[str, ...] = ()) -> list[str]:
    """Return descriptions of any unredacted credential or token patterns."""
    findings: list[str] = []
    if _JWT_PATTERN.search(content):
        findings.append('unredacted JWT')
    if _BEARER_PATTERN.search(content):
        findings.append('unredacted Bearer token')
    if _HEADER_LINE_PATTERN.search(content):
        findings.append('unredacted header line')
    for label, pattern in (
        ('JSON sensitive key', _JSON_KV_PATTERN),
        ('escaped JSON sensitive key', _ESCAPED_JSON_KV_PATTERN),
        ('unicode-escaped JSON sensitive key', _UNICODE_JSON_KV_PATTERN),
        ('query/form sensitive param', _FORM_KV_PATTERN),
    ):
        for match in pattern.finditer(content):
            if _is_nonempty_secret(match.group('v')):
                findings.append(label)
                break
    for literal in extra_literals:
        if literal and literal in content:
            findings.append('unredacted tracked credential literal')
            break
    return findings


def _should_sanitize_zip_entry(entry_name: str) -> bool:
    return not entry_name.startswith('src/') and entry_name.endswith(_TRACE_TEXT_EXTENSIONS)


def sanitize_trace_zip(zip_path: Path) -> tuple[bool, tuple[str, ...]]:
    """Sanitize trace, network, snapshot, and resource entries inside a Playwright trace ZIP."""
    modified = False
    fd, tmp_name = tempfile.mkstemp(prefix='.sanitize-', suffix='.zip', dir=str(zip_path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    tracked_literals: tuple[str, ...] = ()

    try:
        with zipfile.ZipFile(zip_path, 'r') as src:
            trace_lines: list[str] = []
            if 'trace.trace' in src.namelist():
                trace_lines = src.read('trace.trace').decode('utf-8', errors='surrogateescape').splitlines()
            extra_lines = list(trace_lines)
            if 'trace.network' in src.namelist():
                extra_lines.extend(src.read('trace.network').decode('utf-8', errors='surrogateescape').splitlines())
            for name in src.namelist():
                if name.startswith('resources/') and name.endswith('.json'):
                    extra_lines.append(src.read(name).decode('utf-8', errors='surrogateescape'))

            secret_call_ids, secret_values = _collect_trace_secrets(extra_lines)
            tracked_literals = tuple(secret_values)

            with zipfile.ZipFile(tmp_path, 'w') as dst:
                for info in src.infolist():
                    raw = src.read(info.filename)
                    if _should_sanitize_zip_entry(info.filename):
                        decoded = raw.decode('utf-8', errors='surrogateescape')
                        if info.filename in ('trace.trace', 'trace.network'):
                            cleaned, line_changed = _sanitize_ndjson_lines(
                                decoded.splitlines(),
                                secret_call_ids=secret_call_ids,
                                extra_literals=tracked_literals,
                            )
                            if line_changed:
                                modified = True
                                raw = cleaned.encode('utf-8', errors='surrogateescape')
                        elif info.filename.endswith('.json'):
                            try:
                                parsed_json = json.loads(decoded)
                                cleaned_obj = _sanitize_json_obj(
                                    parsed_json,
                                    secret_call_ids=secret_call_ids,
                                    extra_literals=tracked_literals,
                                )
                                cleaned_str = json.dumps(cleaned_obj, ensure_ascii=False, separators=(',', ':'))
                            except ValueError:
                                cleaned_str = sanitize_text(decoded, extra_literals=tracked_literals)
                            if cleaned_str != decoded:
                                modified = True
                                raw = cleaned_str.encode('utf-8', errors='surrogateescape')
                        else:
                            cleaned_str = sanitize_text(decoded, extra_literals=tracked_literals)
                            if cleaned_str != decoded:
                                modified = True
                                raw = cleaned_str.encode('utf-8', errors='surrogateescape')

                    new_info = zipfile.ZipInfo(filename=info.filename, date_time=info.date_time)
                    new_info.compress_type = info.compress_type
                    new_info.external_attr = info.external_attr
                    dst.writestr(new_info, raw)

        if modified:
            tmp_path.replace(zip_path)
        else:
            tmp_path.unlink(missing_ok=True)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    return modified, tracked_literals


def verify_trace_zip(zip_path: Path, *, extra_literals: tuple[str, ...] = ()) -> list[str]:
    """Verify ZIP integrity and ensure no unredacted secrets remain structurally or textually."""
    issues: list[str] = []
    with zipfile.ZipFile(zip_path, 'r') as zf:
        corrupt = zf.testzip()
        if corrupt is not None:
            return [f'corrupt zip entry: {corrupt}']
        for name in zf.namelist():
            if name.startswith('src/') or not name.endswith(_VERIFY_TEXT_EXTENSIONS):
                continue
            decoded = zf.read(name).decode('utf-8', errors='replace')
            if name in ('trace.trace', 'trace.network'):
                for idx, line in enumerate(decoded.splitlines(), 1):
                    if not line.strip():
                        continue
                    try:
                        parsed = json.loads(line)
                    except ValueError as exc:
                        issues.append(f'{name}:{idx}: invalid JSON after sanitization ({exc})')
                        continue
                    for struct_issue in _verify_json_obj(parsed, f'line[{idx}]'):
                        issues.append(f'{name}:{idx}: {struct_issue}')
                    for text_issue in find_residual_secrets(line, extra_literals=extra_literals):
                        issues.append(f'{name}:{idx}: {text_issue}')
            elif name.endswith('.json'):
                try:
                    parsed_json = json.loads(decoded)
                    for struct_issue in _verify_json_obj(parsed_json):
                        issues.append(f'{name}: {struct_issue}')
                except ValueError:
                    pass
                for text_issue in find_residual_secrets(decoded, extra_literals=extra_literals):
                    issues.append(f'{name}: {text_issue}')
            else:
                for text_issue in find_residual_secrets(decoded, extra_literals=extra_literals):
                    issues.append(f'{name}: {text_issue}')
    return issues


def sanitize_and_verify_directory(target_dir: Path, *, strict: bool = False) -> tuple[int, int, list[str]]:
    """Sanitize trace ZIPs, HTML reports, and logs in target_dir and verify zero residual secrets."""
    if not target_dir.exists():
        raise FileNotFoundError(f'Artifact directory not found: {target_dir}')

    zip_count = 0
    text_count = 0
    all_issues: list[str] = []
    global_literals: list[str] = []

    for zip_path in sorted(target_dir.rglob('*.zip')):
        if not zip_path.is_file():
            continue
        zip_count += 1
        _, tracked_literals = sanitize_trace_zip(zip_path)
        global_literals.extend(tracked_literals)
        for issue in verify_trace_zip(zip_path, extra_literals=tracked_literals):
            all_issues.append(f'{zip_path.relative_to(target_dir)}: {issue}')

    unique_literals = tuple(sorted(set(global_literals), key=len, reverse=True))
    for text_path in sorted(target_dir.rglob('*')):
        if not text_path.is_file() or text_path.suffix.lower() not in _REPORT_AND_LOG_EXTENSIONS:
            continue
        text_count += 1
        original = text_path.read_text(encoding='utf-8', errors='surrogateescape')
        cleaned = sanitize_text(original, extra_literals=unique_literals)
        if cleaned != original:
            text_path.write_text(cleaned, encoding='utf-8', errors='surrogateescape')
        for issue in find_residual_secrets(cleaned, extra_literals=unique_literals):
            all_issues.append(f'{text_path.relative_to(target_dir)}: {issue}')

    if strict and all_issues:
        raise RuntimeError('Artifact secret verification failed:\n- ' + '\n- '.join(all_issues[:25]))

    return zip_count, text_count, all_issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Sanitize and verify Playwright/Pytest CI artifacts.')
    parser.add_argument('artifact_dir', type=Path, help='Directory containing report.html, logs, and trace ZIPs')
    parser.add_argument('--strict', action='store_true', help='Fail non-zero if any residual secret pattern remains')
    args = parser.parse_args(argv)

    try:
        zips, texts, issues = sanitize_and_verify_directory(args.artifact_dir, strict=args.strict)
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1

    print(
        f'Sanitized and verified {zips} trace archive(s) and {texts} HTML/log file(s) '
        f'in {args.artifact_dir} ({len(issues)} issue(s)).'
    )
    if issues:
        for issue in issues[:25]:
            print(f'WARN: {issue}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
