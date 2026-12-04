import argparse
import json
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from utils.wait_for_app import detect_cloudflare_marker

EXPECTED_BUGGY_DEFECTS: dict[str, str] = {
    'tests/api/test_auth.py::test_profile_valid_token_user_details_returned': 'BUG-001',
    'tests/api/test_registration.py::test_registration_valid_data_account_created': 'BUG-001',
    'tests/ui/test_product.py::test_product_quantity_increase_decrease_value_updated': 'BUG-002',
    'tests/ui/test_cart.py::test_cart_add_product_correct_item_displayed': 'BUG-003',
    'tests/ui/test_cart.py::test_cart_quantity_update_recalculates_line_and_total': 'BUG-003',
    'tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[pliers-Cash on Delivery]': 'BUG-003',
    'tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[hammer-Bank Transfer]': 'BUG-003',
    'tests/ui/test_cart.py::test_cart_remove_product_clears_cart': 'BUG-004',
    'tests/ui/test_account.py::test_account_profile_displays_registered_user_details': 'BUG-005',
    'tests/ui/test_contact.py::test_contact_form_valid_submission_with_empty_attachment_succeeds': 'BUG-006',
    'tests/api/test_auth.py::test_profile_update_first_name_persists_changes': 'BUG-007',
}

_ANSI_ESCAPE_RE = re.compile(r'\x1b\[[0-9;]*m')
_FAILED_NODE_RE = re.compile(r'^(?:\[gw\d+\]\s+\[\s*\d+%\]\s+)?(?:FAILED|ERROR)\s+(.+?)(?:\s+-\s+.+)?$')
_SUMMARY_COUNTS_RE = re.compile(r'(\d+)\s+(passed|failed|error|errors|skipped|xfailed|xpassed)\b')

_LOG_INFRA_SIGNATURES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ('DNS_FAILURE', re.compile(r'DNS_FAILURE|gaierror|ERR_NAME_NOT_RESOLVED|Name or service not known', re.IGNORECASE)),
    ('TLS_FAILURE', re.compile(r'TLS_FAILURE|SSLError|SSLCertVerificationError|ERR_CERT_|ERR_SSL_', re.IGNORECASE)),
    ('CONNECTION_REFUSED', re.compile(r'CONNECTION_REFUSED|ConnectionRefusedError|ERR_CONNECTION_REFUSED|ECONNREFUSED', re.IGNORECASE)),
    ('CONNECTION_TIMEOUT', re.compile(r'CONNECTION_TIMEOUT|ERR_CONNECTION_TIMED_OUT|ReadTimeoutError|ConnectTimeoutError|Page\.goto:\s*Timeout', re.IGNORECASE)),
    ('CLOUDFLARE_BLOCK', re.compile(r'CLOUDFLARE_BLOCK|just a moment|attention required! \| cloudflare|cf-turnstile|/cdn-cgi/challenge-platform|error code:\s*(?:1010|1015|1020)', re.IGNORECASE)),
    ('DOCKER_ERROR', re.compile(r'CONTAINER_CRASH|CONTAINER_UNHEALTHY|DOCKER_ERROR|exec format error', re.IGNORECASE)),
    ('INFRA_HTTP_STATUS', re.compile(r'HTTP_(?:403|429|502|503|522)\b|HTTP Error (?:403|429|502|503|522)\b', re.IGNORECASE)),
)
_INFRA_HTTP_CODES = frozenset({403, 429, 502, 503, 522})


@dataclass
class ClassificationResult:
    category: str
    headline: str
    passed_count: int | None = None
    failed_count: int | None = None
    error_count: int | None = None
    failed_nodes: list[str] = field(default_factory=list)
    matched_defects: list[str] = field(default_factory=list)
    unexpected_nodes: list[str] = field(default_factory=list)
    infra_evidence: list[str] = field(default_factory=list)
    public_blocked: bool = False


def normalize_node_id(node_id: str) -> str:
    """Strip matrix browser suffix (e.g. [chromium], [firefox], [webkit]) while keeping BDD params."""
    stripped = re.sub(r'\[(?:chromium|firefox|webkit)(?:-([^\]]+))?\]$', lambda m: f'[{m.group(1)}]' if m.group(1) else '', node_id)
    return stripped


def parse_pytest_log(log_text: str) -> tuple[list[str], dict[str, int]]:
    """Extract failing/erroring node IDs and summary counts from pytest console log."""
    failed_nodes: list[str] = []
    seen: set[str] = set()
    counts: dict[str, int] = {}

    for raw_line in log_text.splitlines():
        line = _ANSI_ESCAPE_RE.sub('', raw_line).strip()
        m = _FAILED_NODE_RE.match(line)
        if m:
            node = m.group(1)
            if node not in seen:
                seen.add(node)
                failed_nodes.append(node)
        if line.startswith('=') and any(tok in line for tok in ('passed', 'failed', 'error')):
            for cm in _SUMMARY_COUNTS_RE.finditer(line):
                val = int(cm.group(1))
                key = cm.group(2)
                if key == 'errors':
                    key = 'error'
                counts[key] = val

    return failed_nodes, counts


def scan_logs_for_infra(text: str, source_label: str) -> list[str]:
    """Find concrete transport/HTTP/Cloudflare infrastructure signatures in logs without guessing."""
    findings: list[str] = []
    for label, pattern in _LOG_INFRA_SIGNATURES:
        match = pattern.search(text)
        if match:
            snippet = match.group(0).strip().replace('\n', ' ')[:120]
            findings.append(f'{source_label}: {label} ({snippet})')
    return findings


def inspect_trace_archives(artifact_dir: Path) -> list[str]:
    """Inspect Playwright trace ZIPs (network statuses, headers, and console/trace errors) for infra blocks."""
    findings: list[str] = []
    if not artifact_dir.exists():
        return findings

    for zip_path in sorted(artifact_dir.rglob('*.zip')):
        rel_zip = zip_path.relative_to(artifact_dir).as_posix()
        try:
            with zipfile.ZipFile(zip_path, 'r') as zf:
                names = set(zf.namelist())
                if 'trace.network' in names:
                    for line in zf.read('trace.network').decode('utf-8', errors='replace').splitlines():
                        if not line.strip():
                            continue
                        try:
                            entry = json.loads(line)
                        except ValueError:
                            continue
                        if entry.get('type') != 'resource-snapshot':
                            continue
                        snap = entry.get('snapshot') or {}
                        req = snap.get('request') or {}
                        resp = snap.get('response') or {}
                        status = int(resp.get('status') or 0)
                        req_url = str(req.get('url') or '').split('?', 1)[0]
                        resp_headers = {
                            str(h.get('name', '')): str(h.get('value', ''))
                            for h in (resp.get('headers') or [])
                            if isinstance(h, dict)
                        }
                        content_meta = resp.get('content') or {}
                        body_ref = str(content_meta.get('_file') or '')
                        if not body_ref and content_meta.get('_sha1'):
                            body_ref = f"resources/{content_meta['_sha1']}"
                        body_text = ''
                        if body_ref and body_ref in names:
                            body_text = zf.read(body_ref)[:16384].decode('utf-8', errors='replace')
                        is_cf, cf_evidence = detect_cloudflare_marker(resp_headers, body_text, status_code=status)
                        if is_cf and (status in _INFRA_HTTP_CODES or status == 200):
                            findings.append(
                                f'{rel_zip}: CLOUDFLARE_BLOCK on {req_url} HTTP {status} ({cf_evidence})'
                            )
                        elif status in _INFRA_HTTP_CODES:
                            lower_h = {k.lower(): v for k, v in resp_headers.items()}
                            srv = lower_h.get('server', '')
                            ray = lower_h.get('cf-ray', '')
                            note = ', '.join(x for x in (f'server={srv}' if srv else '', f'cf-ray={ray}' if ray else '') if x)
                            findings.append(
                                f'{rel_zip}: HTTP_{status} on {req_url}' + (f' ({note})' if note else '')
                            )

                if 'trace.trace' in names:
                    trace_text = zf.read('trace.trace').decode('utf-8', errors='replace')
                    findings.extend(scan_logs_for_infra(trace_text, rel_zip))
        except zipfile.BadZipFile:
            findings.append(f'{rel_zip}: CORRUPT_TRACE_ZIP')

    deduped: list[str] = []
    seen: set[str] = set()
    for item in findings:
        if item not in seen:
            seen.add(item)
            deduped.append(item)
    return deduped


def classify_ci_run(
    *,
    target_env: str,
    buggy_target: str,
    pytest_outcome: str,
    readiness_text: str = '',
    pytest_text: str = '',
    artifact_dir: Path | None = None,
) -> ClassificationResult:
    """Classify a CI job outcome into INFRASTRUCTURE FAILURE, EXPECTED PRODUCT DEFECT, UNEXPECTED TEST FAILURE, or SUCCESS."""
    norm_env = target_env.strip().lower()
    norm_buggy_target = buggy_target.strip().lower()
    norm_outcome = pytest_outcome.strip().lower()

    infra_evidence: list[str] = []
    if readiness_text:
        infra_evidence.extend(scan_logs_for_infra(readiness_text, 'readiness.log'))
    if pytest_text:
        infra_evidence.extend(scan_logs_for_infra(pytest_text, 'pytest.log'))
    if artifact_dir is not None:
        infra_evidence.extend(inspect_trace_archives(artifact_dir))

    failed_nodes, counts = parse_pytest_log(pytest_text) if pytest_text else ([], {})
    passed_count = counts.get('passed')
    failed_count = counts.get('failed')
    error_count = counts.get('error')

    # Pytest did not complete or never ran -> infrastructure failure before/during setup
    if norm_outcome not in ('success', 'failure'):
        public_blocked = (
            norm_env == 'buggy'
            and norm_buggy_target == 'public'
            and bool(infra_evidence or 'INFRASTRUCTURE ERROR' in readiness_text)
        )
        headline = (
            'BUGGY PUBLIC CI BLOCKED BY INFRASTRUCTURE (readiness/network/anti-bot check prevented pytest execution)'
            if public_blocked
            else 'INFRASTRUCTURE FAILURE (pytest did not execute; inspect setup, Docker/Nginx, or readiness logs)'
        )
        return ClassificationResult(
            category='INFRASTRUCTURE FAILURE',
            headline=headline,
            passed_count=passed_count,
            failed_count=failed_count,
            error_count=error_count,
            infra_evidence=infra_evidence,
            public_blocked=public_blocked,
        )

    if norm_outcome == 'success' and not failed_nodes and (error_count or 0) == 0:
        return ClassificationResult(
            category='SUCCESS',
            headline=f'SUCCESS ({passed_count or 0} passed, 0 failed)',
            passed_count=passed_count,
            failed_count=0,
            error_count=0,
        )

    # Pytest failed or errored: check traces & logs for infrastructure causes BEFORE assuming defect
    if infra_evidence or (error_count or 0) > 0:
        public_blocked = norm_env == 'buggy' and norm_buggy_target == 'public' and bool(infra_evidence)
        headline = (
            'BUGGY PUBLIC CI BLOCKED BY INFRASTRUCTURE (network/HTTP/anti-bot block detected in test logs or traces)'
            if public_blocked
            else 'INFRASTRUCTURE FAILURE (transport, HTTP gateway, or fixture setup error detected during test run)'
        )
        return ClassificationResult(
            category='INFRASTRUCTURE FAILURE',
            headline=headline,
            passed_count=passed_count,
            failed_count=failed_count,
            error_count=error_count,
            failed_nodes=failed_nodes,
            infra_evidence=infra_evidence,
            public_blocked=public_blocked,
        )

    if norm_env == 'buggy':
        matched: list[str] = []
        unexpected: list[str] = []
        for node in failed_nodes:
            base_node = normalize_node_id(node)
            bug_id = EXPECTED_BUGGY_DEFECTS.get(base_node)
            if bug_id:
                matched.append(f'{bug_id}: {node}')
            else:
                unexpected.append(node)

        expected_keys = set(EXPECTED_BUGGY_DEFECTS.keys())
        actual_keys = {normalize_node_id(n) for n in failed_nodes}
        if not unexpected and actual_keys == expected_keys:
            return ClassificationResult(
                category='EXPECTED PRODUCT DEFECT',
                headline=f'EXPECTED PRODUCT DEFECT ({passed_count or 0} passed, {len(failed_nodes)} failed matching all 7 confirmed bugs)',
                passed_count=passed_count,
                failed_count=failed_count,
                error_count=error_count,
                failed_nodes=failed_nodes,
                matched_defects=matched,
            )

        return ClassificationResult(
            category='UNEXPECTED TEST FAILURE',
            headline=(
                f'UNEXPECTED TEST FAILURE on BUGGY ({passed_count or 0} passed, {len(failed_nodes)} failed; '
                f'{len(unexpected)} unexpected failure(s), expected {len(expected_keys)} baseline defect failures)'
            ),
            passed_count=passed_count,
            failed_count=failed_count,
            error_count=error_count,
            failed_nodes=failed_nodes,
            matched_defects=matched,
            unexpected_nodes=unexpected,
        )

    return ClassificationResult(
        category='UNEXPECTED TEST FAILURE',
        headline=f'UNEXPECTED TEST FAILURE on PROD ({passed_count or 0} passed, {len(failed_nodes)} failed)',
        passed_count=passed_count,
        failed_count=failed_count,
        error_count=error_count,
        failed_nodes=failed_nodes,
        unexpected_nodes=failed_nodes,
    )


def format_markdown_report(result: ClassificationResult, *, title: str) -> str:
    lines = [
        f'### {title}',
        f'- **Category:** `{result.category}`',
        f'- **Summary:** {result.headline}',
    ]
    if result.public_blocked:
        lines.append('- **Status Flag:** `BUGGY PUBLIC CI BLOCKED BY INFRASTRUCTURE` (manual fallback available via `workflow_dispatch` with `buggy_target=docker`).')
    if result.matched_defects:
        lines.append(f'- **Matched Known Defects ({len(result.matched_defects)}):**')
        lines.extend(f'  - `{item}`' for item in result.matched_defects)
    if result.unexpected_nodes:
        lines.append(f'- **Unexpected Failures ({len(result.unexpected_nodes)}):**')
        lines.extend(f'  - `{node}`' for node in result.unexpected_nodes)
    if result.infra_evidence:
        lines.append(f'- **Infrastructure Evidence ({len(result.infra_evidence)}):**')
        lines.extend(f'  - `{ev}`' for ev in result.infra_evidence[:15])
    return '\n'.join(lines) + '\n'


def _read_text_auto(path: Path | None) -> str:
    """Read UTF-8 or UTF-16 (e.g. PowerShell Tee-Object) log files cleanly."""
    if path is None or not path.exists():
        return ''
    raw = path.read_bytes()
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        return raw.decode('utf-16', errors='replace')
    return raw.decode('utf-8-sig', errors='replace')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Classify CI pytest/readiness outcomes accurately.')
    parser.add_argument('--title', required=True, help='Markdown report heading')
    parser.add_argument('--target-env', required=True, choices=('prod', 'buggy'))
    parser.add_argument('--buggy-target', default='public', help='public or docker')
    parser.add_argument('--pytest-outcome', required=True, help='GitHub step outcome of pytest_run')
    parser.add_argument('--readiness-log', type=Path, default=None)
    parser.add_argument('--pytest-log', type=Path, default=None)
    parser.add_argument('--artifact-dir', type=Path, default=None)
    parser.add_argument('--summary-file', type=Path, default=None)
    parser.add_argument('--output-file', type=Path, default=None)
    args = parser.parse_args(argv)

    readiness_text = _read_text_auto(args.readiness_log)
    pytest_text = _read_text_auto(args.pytest_log)

    res = classify_ci_run(
        target_env=args.target_env,
        buggy_target=args.buggy_target,
        pytest_outcome=args.pytest_outcome,
        readiness_text=readiness_text,
        pytest_text=pytest_text,
        artifact_dir=args.artifact_dir,
    )
    report = format_markdown_report(res, title=args.title)
    print(report)

    if args.summary_file:
        args.summary_file.parent.mkdir(parents=True, exist_ok=True)
        with args.summary_file.open('a', encoding='utf-8') as fh:
            fh.write('\n' + report)
    if args.output_file:
        args.output_file.parent.mkdir(parents=True, exist_ok=True)
        args.output_file.write_text(report, encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
