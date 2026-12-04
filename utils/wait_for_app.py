import argparse
import json
import sys
import time
import urllib.error
import urllib.request


def _fetch(url: str, timeout: float = 5.0) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={'Accept': 'application/json,text/html'})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.status, response.read()


def wait_for_toolshop(
    base_url: str,
    api_url: str,
    *,
    timeout: float = 240.0,
    interval: float = 2.0,
) -> None:
    """Poll API health, seeded catalog products, and UI availability until ready."""
    normalized_base = base_url.rstrip('/')
    normalized_api = api_url.rstrip('/')
    deadline = time.monotonic() + timeout
    attempt = 0
    last_error = 'not checked yet'

    while time.monotonic() < deadline:
        attempt += 1
        try:
            status_code, _ = _fetch(f'{normalized_api}/status')
            if status_code != 200:
                last_error = f'API /status returned HTTP {status_code}'
                raise RuntimeError(last_error)

            products_code, products_raw = _fetch(f'{normalized_api}/products')
            if products_code != 200:
                last_error = f'API /products returned HTTP {products_code}'
                raise RuntimeError(last_error)

            products_payload = json.loads(products_raw.decode('utf-8'))
            items = products_payload.get('data') if isinstance(products_payload, dict) else None
            if not isinstance(items, list) or not items:
                last_error = 'API /products returned empty catalog data'
                raise RuntimeError(last_error)

            ui_code, ui_raw = _fetch(f'{normalized_base}/')
            if ui_code != 200 or b'<html' not in ui_raw.lower():
                last_error = f'UI root returned HTTP {ui_code}'
                raise RuntimeError(last_error)

            print(
                f'Toolshop ready after {attempt} attempt(s): '
                f'API={normalized_api} (catalog={len(items)} items), UI={normalized_base}'
            )
            return
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, RuntimeError) as exc:
            last_error = str(exc)
            if attempt == 1 or attempt % 10 == 0:
                remaining = max(0, int(deadline - time.monotonic()))
                print(f'Waiting for Toolshop ({remaining}s remaining): {last_error}')
            time.sleep(interval)

    raise TimeoutError(
        f'Toolshop did not become ready within {timeout:.0f}s (last error: {last_error}).'
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Wait for Toolshop API and UI readiness.')
    parser.add_argument('--base-url', required=True, help='Frontend base URL')
    parser.add_argument('--api-url', required=True, help='Backend API base URL')
    parser.add_argument('--timeout', type=float, default=240.0, help='Maximum wait seconds')
    parser.add_argument('--interval', type=float, default=2.0, help='Poll interval seconds')
    args = parser.parse_args(argv)

    try:
        wait_for_toolshop(
            args.base_url,
            args.api_url,
            timeout=args.timeout,
            interval=args.interval,
        )
    except TimeoutError as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
