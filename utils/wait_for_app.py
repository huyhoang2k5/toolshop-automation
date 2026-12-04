import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request

_UNHEALTHY_CONTAINER_STATES = frozenset({'restarting', 'exited', 'dead', 'paused'})


def _fetch(url: str, timeout: float = 5.0) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={'Accept': 'application/json,text/html'})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.status, response.read()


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
        raise RuntimeError(f'Failed to inspect Docker Compose status: {err}')

    containers = _parse_compose_ps_json(proc.stdout)
    if not containers:
        raise RuntimeError(f'No containers found for Compose file {compose_file!r}.')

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
                f"Container crash/restart detected for service '{service}': "
                f"state={state!r}, exit_code={exit_code!r}, status={item.get('Status', '')!r}."
            )
        if health == 'unhealthy':
            raise RuntimeError(
                f"Container healthcheck failed for service '{service}': status={item.get('Status', '')!r}."
            )
    return summary


def _probe_api(api_url: str) -> tuple[bool, str, int]:
    """Check API /status and seeded /products endpoint independently from UI."""
    try:
        status_code, status_raw = _fetch(f'{api_url}/status')
        if status_code != 200:
            return False, f'API {api_url}/status returned HTTP {status_code}', 0
        try:
            status_json = json.loads(status_raw.decode('utf-8'))
            if not isinstance(status_json, dict) or not status_json.get('app_name'):
                return False, f'API {api_url}/status returned unexpected JSON payload', 0
        except (ValueError, UnicodeDecodeError):
            return False, f'API {api_url}/status returned non-JSON payload', 0

        products_code, products_raw = _fetch(f'{api_url}/products')
        if products_code != 200:
            return False, f'API {api_url}/products returned HTTP {products_code}', 0

        products_payload = json.loads(products_raw.decode('utf-8'))
        items = products_payload.get('data') if isinstance(products_payload, dict) else None
        if not isinstance(items, list) or not items:
            return False, f'API {api_url}/products returned empty catalog data', 0
        return True, f'OK (catalog={len(items)} items)', len(items)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return False, f'API {api_url} connection/response error: {exc}', 0


def _probe_ui(base_url: str) -> tuple[bool, str]:
    """Check UI root URL responds with HTTP 200 HTML shell."""
    try:
        ui_code, ui_raw = _fetch(f'{base_url}/')
        if ui_code != 200:
            return False, f'UI {base_url} returned HTTP {ui_code}'
        if b'<html' not in ui_raw.lower():
            return False, f'UI {base_url} did not return HTML document'
        return True, 'OK (HTTP 200 HTML)'
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return False, f'UI {base_url} connection/response error: {exc}'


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

    while time.monotonic() < deadline:
        attempt += 1
        container_summary: list[str] = []
        if compose_file:
            # Fail fast if any Docker container entered restarting/exited/unhealthy state.
            container_summary = check_compose_containers(compose_file, project_name)

        api_ok, last_api_state, catalog_count = _probe_api(normalized_api)
        ui_ok, last_ui_state = _probe_ui(normalized_base)
        if api_ok and ui_ok:
            summary_note = f" | containers=[{', '.join(container_summary)}]" if container_summary else ''
            print(
                f'Toolshop ready after {attempt} attempt(s): '
                f'API={normalized_api} (catalog={catalog_count} items), UI={normalized_base}{summary_note}'
            )
            return

        if attempt == 1 or attempt % 10 == 0:
            remaining = max(0, int(deadline - time.monotonic()))
            print(
                f'Waiting for Toolshop ({remaining}s remaining): '
                f'API=[{last_api_state}] | UI=[{last_ui_state}]'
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
