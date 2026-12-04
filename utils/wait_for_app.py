import argparse
import json
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request

_UNHEALTHY_CONTAINER_STATES = frozenset({'restarting', 'exited', 'dead', 'paused'})
_NON_RETRYABLE_INFRA_CATEGORIES = frozenset({
    'DNS_FAILURE',
    'TLS_FAILURE',
    'CLOUDFLARE_BLOCK',
    'HTTP_403',
    'HTTP_429',
})
_ACTIVE_CLOUDFLARE_MARKERS = (
    'just a moment',
    'attention required! | cloudflare',
    'cf-turnstile',
    '_cf_chl_opt',
    'enable javascript and cookies to continue',
    'error code: 1010',
    'error code: 1015',
    'error code: 1020',
)
_CHALLENGE_PATH_MARKER = '/cdn-cgi/challenge-platform'
_INFRA_HTTP_CODES = frozenset({403, 429, 502, 503, 522})
_DEFAULT_HEADERS = {
    'Accept': 'application/json,text/html',
    'User-Agent': 'toolshop-automation-readiness/1.0',
}


def detect_cloudflare_marker(
    headers: dict[str, str],
    body_text: str,
    *,
    status_code: int | None = None,
) -> tuple[bool, str]:
    """Identify authentic Cloudflare challenge/block evidence without assuming every 403/503 or passive JSD beacon is a block."""
    lower_headers = {str(k).strip().lower(): str(v).strip() for k, v in headers.items()}
    server_hdr = lower_headers.get('server', '').lower()
    cf_ray = lower_headers.get('cf-ray', '')
    cf_mitigated = lower_headers.get('cf-mitigated', '')
    body_lower = body_text.lower()

    evidence: list[str] = []
    if cf_mitigated:
        evidence.append(f'cf-mitigated={cf_mitigated}')
    if cf_ray:
        evidence.append(f'cf-ray={cf_ray}')
    if server_hdr:
        evidence.append(f'server={server_hdr}')

    # Authentic Toolshop Angular HTML on HTTP 200 without cf-mitigated often embeds Cloudflare's passive
    # /cdn-cgi/challenge-platform/scripts/jsd/main.js beacon; never misclassify that as a block.
    is_authentic_app_200 = (
        status_code == 200
        and not cf_mitigated
        and '<app-root' in body_lower
        and 'practice software testing' in body_lower
    )
    if is_authentic_app_200:
        return False, ', '.join(evidence)

    matched_marker = next((m for m in _ACTIVE_CLOUDFLARE_MARKERS if m in body_lower), None)
    if not matched_marker and _CHALLENGE_PATH_MARKER in body_lower:
        if status_code != 200 or '/scripts/jsd/' not in body_lower:
            matched_marker = _CHALLENGE_PATH_MARKER
    if matched_marker:
        evidence.append(f'marker={matched_marker!r}')

    has_cf_edge = 'cloudflare' in server_hdr or bool(cf_ray) or bool(cf_mitigated)
    is_cf_block = bool(cf_mitigated) or (has_cf_edge and matched_marker is not None)
    return is_cf_block, ', '.join(evidence)


def classify_http_failure(status_code: int, headers: dict[str, str], raw_body: bytes, endpoint: str) -> tuple[str, str]:
    """Classify non-200 HTTP failures with concrete header and body evidence."""
    body_snippet = raw_body[:16384].decode('utf-8', errors='replace')
    is_cf_block, evidence = detect_cloudflare_marker(headers, body_snippet, status_code=status_code)
    detail_note = f' ({evidence})' if evidence else ''

    if is_cf_block:
        return 'CLOUDFLARE_BLOCK', f'{endpoint} blocked by Cloudflare/anti-bot HTTP {status_code}{detail_note}'
    if status_code in _INFRA_HTTP_CODES:
        return f'HTTP_{status_code}', f'{endpoint} returned HTTP {status_code}{detail_note}'
    return f'HTTP_{status_code}', f'{endpoint} returned HTTP {status_code}{detail_note}'


def classify_transport_exception(exc: BaseException, endpoint: str) -> tuple[str, str]:
    """Classify transport exceptions into DNS, TLS, connection refused, timeout, or network error."""
    reason: BaseException = exc
    while isinstance(reason, urllib.error.URLError) and getattr(reason, 'reason', None) is not None:
        inner = reason.reason
        if isinstance(inner, BaseException):
            reason = inner
        else:
            return 'NETWORK_ERROR', f'{endpoint} network error: {inner}'

    if isinstance(reason, ssl.SSLError):
        return 'TLS_FAILURE', f'{endpoint} TLS verification/handshake failed: {reason}'
    if isinstance(reason, socket.gaierror):
        return 'DNS_FAILURE', f'{endpoint} DNS resolution failed: {reason}'
    if isinstance(reason, ConnectionRefusedError):
        return 'CONNECTION_REFUSED', f'{endpoint} connection refused: {reason}'
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return 'CONNECTION_TIMEOUT', f'{endpoint} connection timed out: {reason}'
    return 'NETWORK_ERROR', f'{endpoint} connection/response error ({type(reason).__name__}): {reason}'


def _fetch(url: str, timeout: float = 8.0) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, headers=_DEFAULT_HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            headers = {k: v for k, v in response.headers.items()}
            return response.status, headers, response.read()
    except urllib.error.HTTPError as exc:
        headers = {k: v for k, v in exc.headers.items()} if exc.headers else {}
        try:
            body = exc.read(8192)
        except Exception:
            body = b''
        return exc.code, headers, body


def _parse_compose_ps_json(raw_output: str) -> list[dict]:
    text = raw_output.strip()
    if not text:
        return []
    if text.startswith('['):
        parsed = json.loads(text)
        return parsed if isinstance(parsed, list) else []
    records: list[dict] = []
    for line in text.splitlines():
        if line.strip():
            obj = json.loads(line)
            if isinstance(obj, dict):
                records.append(obj)
    return records


def check_compose_containers(compose_file: str, project_name: str | None = None) -> list[str]:
    """Inspect Docker Compose container states and report crashed, restarting, or missing services."""
    cmd = ['docker', 'compose', '-f', compose_file]
    if project_name:
        cmd.extend(['--project-name', project_name])
    cmd.extend(['ps', '--all', '--format', 'json'])

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or f'exit code {proc.returncode}'
        raise RuntimeError(f'[DOCKER_ERROR] Failed to inspect Docker Compose status: {err}')

    containers = _parse_compose_ps_json(proc.stdout)
    if not containers:
        raise RuntimeError(f'[DOCKER_ERROR] No containers found for Compose file {compose_file!r}.')

    summary: list[str] = []
    for item in containers:
        service = str(item.get('Service') or item.get('Name') or 'unknown')
        state = str(item.get('State') or '').strip().lower()
        health = str(item.get('Health') or '').strip().lower()
        exit_code = item.get('ExitCode')
        status_label = f'{service}={state}' + (f'({health})' if health else '')
        summary.append(status_label)

        if state in _UNHEALTHY_CONTAINER_STATES:
            raise RuntimeError(
                f"[CONTAINER_CRASH] Service '{service}' crashed/restarting: "
                f"state={state!r}, exit_code={exit_code!r}, status={item.get('Status', '')!r}."
            )
        if health == 'unhealthy':
            raise RuntimeError(
                f"[CONTAINER_UNHEALTHY] Healthcheck failed for service '{service}': status={item.get('Status', '')!r}."
            )
    return summary


def _probe_api(api_url: str) -> tuple[bool, str, int, str | None]:
    """Check API /status JSON structure and seeded /products endpoint independently from UI."""
    try:
        status_code, status_headers, status_raw = _fetch(f'{api_url}/status')
        if status_code != 200:
            category, detail = classify_http_failure(status_code, status_headers, status_raw, f'API {api_url}/status')
            return False, f'[{category}] {detail}', 0, category
        try:
            status_json = json.loads(status_raw.decode('utf-8'))
            has_expected_keys = isinstance(status_json, dict) and (
                bool(status_json.get('app_name'))
                or ('version' in status_json and 'environment' in status_json)
            )
            if not has_expected_keys:
                return False, f'[API_INVALID_STATUS] API {api_url}/status returned unexpected JSON payload', 0, 'API_INVALID_STATUS'
        except (ValueError, UnicodeDecodeError):
            return False, f'[API_INVALID_STATUS] API {api_url}/status returned non-JSON payload', 0, 'API_INVALID_STATUS'

        products_code, products_headers, products_raw = _fetch(f'{api_url}/products')
        if products_code != 200:
            category, detail = classify_http_failure(products_code, products_headers, products_raw, f'API {api_url}/products')
            return False, f'[{category}] {detail}', 0, category

        products_payload = json.loads(products_raw.decode('utf-8'))
        items = products_payload.get('data') if isinstance(products_payload, dict) else None
        if not isinstance(items, list) or not items:
            return False, f'[API_EMPTY_CATALOG] API {api_url}/products returned empty catalog data', 0, 'API_EMPTY_CATALOG'
        return True, f'OK (catalog={len(items)} items)', len(items), None
    except json.JSONDecodeError as exc:
        return False, f'[API_INVALID_JSON] API {api_url}/products returned invalid JSON: {exc}', 0, 'API_INVALID_JSON'
    except (urllib.error.URLError, TimeoutError, ssl.SSLError, socket.gaierror, OSError) as exc:
        category, detail = classify_transport_exception(exc, f'API {api_url}')
        return False, f'[{category}] {detail}', 0, category


def _probe_ui(base_url: str) -> tuple[bool, str, str | None]:
    """Check UI root URL responds with authentic Toolshop HTML shell (rejecting challenge pages)."""
    try:
        ui_code, ui_headers, ui_raw = _fetch(f'{base_url}/')
        ui_text = ui_raw[:16384].decode('utf-8', errors='replace')
        is_cf_block, evidence = detect_cloudflare_marker(ui_headers, ui_text, status_code=ui_code)

        if ui_code != 200:
            category, detail = classify_http_failure(ui_code, ui_headers, ui_raw, f'UI {base_url}')
            return False, f'[{category}] {detail}', category
        if is_cf_block:
            return False, f'[CLOUDFLARE_BLOCK] UI {base_url} returned challenge page on HTTP 200 ({evidence})', 'CLOUDFLARE_BLOCK'
        ui_lower = ui_text.lower()
        if '<html' not in ui_lower:
            return False, f'[UI_INVALID_HTML] UI {base_url} did not return HTML document', 'UI_INVALID_HTML'
        if '<app-root' not in ui_lower and 'practice software testing' not in ui_lower:
            return False, f'[UI_UNEXPECTED_HTML] UI {base_url} HTML shell missing Toolshop marker', 'UI_UNEXPECTED_HTML'
        return True, 'OK (HTTP 200 HTML)', None
    except (urllib.error.URLError, TimeoutError, ssl.SSLError, socket.gaierror, OSError) as exc:
        category, detail = classify_transport_exception(exc, f'UI {base_url}')
        return False, f'[{category}] {detail}', category


def wait_for_toolshop(
    base_url: str,
    api_url: str,
    *,
    timeout: float = 240.0,
    interval: float = 2.0,
    compose_file: str | None = None,
    project_name: str | None = None,
) -> None:
    """Poll container health, API catalog readiness, and UI HTML readiness until ready."""
    normalized_base = base_url.rstrip('/')
    normalized_api = api_url.rstrip('/')
    deadline = time.monotonic() + timeout
    attempt = 0
    last_api_state = 'not checked'
    last_ui_state = 'not checked'
    consecutive_hard_failures = 0

    while time.monotonic() < deadline:
        attempt += 1
        container_summary: list[str] = []
        if compose_file:
            container_summary = check_compose_containers(compose_file, project_name)

        api_ok, last_api_state, catalog_count, api_cat = _probe_api(normalized_api)
        ui_ok, last_ui_state, ui_cat = _probe_ui(normalized_base)
        if api_ok and ui_ok:
            summary_note = f" | containers=[{', '.join(container_summary)}]" if container_summary else ''
            print(
                f'Toolshop ready after {attempt} attempt(s): '
                f'API={normalized_api} (catalog={catalog_count} items), UI={normalized_base}{summary_note}'
            )
            return

        if not compose_file and (
            api_cat in _NON_RETRYABLE_INFRA_CATEGORIES or ui_cat in _NON_RETRYABLE_INFRA_CATEGORIES
        ):
            consecutive_hard_failures += 1
        else:
            consecutive_hard_failures = 0

        if attempt == 1 or attempt % 10 == 0 or consecutive_hard_failures >= 3:
            remaining = max(0, int(deadline - time.monotonic()))
            print(
                f'Waiting for Toolshop ({remaining}s remaining): '
                f'API=[{last_api_state}] | UI=[{last_ui_state}]'
            )

        if consecutive_hard_failures >= 3:
            raise RuntimeError(
                f'Public endpoint readiness aborted after {consecutive_hard_failures} consecutive '
                f'non-retryable infrastructure failures: API=[{last_api_state}] | UI=[{last_ui_state}].'
            )
        time.sleep(interval)

    raise TimeoutError(
        f'Toolshop did not become ready within {timeout:.0f}s: '
        f'API=[{last_api_state}] | UI=[{last_ui_state}].'
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Wait for Toolshop API and UI readiness.')
    parser.add_argument('--base-url', required=True, help='Frontend base URL')
    parser.add_argument('--api-url', required=True, help='Backend API base URL')
    parser.add_argument('--timeout', type=float, default=240.0, help='Maximum wait seconds')
    parser.add_argument('--interval', type=float, default=2.0, help='Poll interval seconds')
    parser.add_argument('--compose-file', default=None, help='Optional Docker Compose file for early crash detection')
    parser.add_argument('--project-name', default=None, help='Optional Docker Compose project name')
    args = parser.parse_args(argv)

    try:
        wait_for_toolshop(
            args.base_url,
            args.api_url,
            timeout=args.timeout,
            interval=args.interval,
            compose_file=args.compose_file,
            project_name=args.project_name,
        )
    except (TimeoutError, RuntimeError) as exc:
        print(f'INFRASTRUCTURE ERROR: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
