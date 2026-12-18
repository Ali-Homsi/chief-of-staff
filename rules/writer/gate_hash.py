"""Shared post identity, Ryan templates and fail closed receipt validation."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ('text', 'image_text', 'format', 'hook', 'quote_url')
MODEL = 'commandcode/deepseek/deepseek-v4.1-flash'
CHECKS = {
    'b': 'RYAN_HOOK_MATCH HOOK_PAYOFF ONE_POINT_CONCRETE_EXAMPLE ORIGINAL_VALUE_ADD VOICE_AND_CORRECTIONS NATURAL_CLOSER PUBLIC_SAFE'.split(),
    'c': 'COLD_READ_CLARITY SCROLL_STOP_PULL NATURAL_HUMAN_TONE'.split(),
}


def draft_hash(d):
    def norm(x):
        return x.replace('\r\n', '\n').replace('\r', '\n').rstrip('\n') if isinstance(x, str) else x
    obj = {k: norm(d.get(k, '')) for k in FIELDS}
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(raw.encode()).hexdigest()


def template(d):
    if d.get('hook') is None and d.get('quote_url'):
        return None
    n = str(d.get('hook')).strip().removeprefix('#')
    path = Path(__file__).resolve().parents[1] / 'hooks/ryan-50-hooks.md'
    for line in path.read_text().splitlines():
        if line.startswith(n + '. ') and n != '31':
            return line
    raise ValueError('Missing or banned Ryan hook')


def quoted(d, value):
    return isinstance(value, str) and bool(value.strip()) and any(
        value in (d.get(k) or '') for k in ('text', 'image_text') if isinstance(d.get(k), str))


def receipt(d, **data):
    return dict(draft_hash=draft_hash(d), timestamp=datetime.now(timezone.utc).isoformat(),
                verdict='PASS', **data)


def validate(d, stage, r):
    if not isinstance(r, dict) or r.get('draft_hash') != draft_hash(d) or r.get('verdict') != 'PASS':
        raise ValueError(f'Gate {stage} failed or stale')
    if stage == 'a':
        return
    if r.get('failed_checks'):
        raise ValueError('Failed checks: ' + str(r['failed_checks']))
    if r.get('reviewer_model') != MODEL or not r.get('timestamp') or r.get('failed_checks') != []:
        raise ValueError('Invalid reviewer metadata')
    checks = r.get('checks')
    if not isinstance(checks, dict) or set(checks) != set(CHECKS[stage]):
        raise ValueError('Missing or unexpected review checks')
    for key, row in checks.items():
        na = key == 'RYAN_HOOK_MATCH' and d.get('hook') is None and bool(d.get('quote_url'))
        if not isinstance(row, dict) or row.get('status') != ('NA' if na else 'PASS'):
            raise ValueError(f'Invalid verdict for {key}')
        evidence = row.get('evidence')
        if not isinstance(evidence, str) or not evidence.strip() or (not na and not quoted(d, evidence)):
            raise ValueError(f'Invalid evidence for {key}')
    if stage == 'c' and not quoted(d, r.get('weakest_line')):
        raise ValueError('Stale or missing weakest_line')


def verify(d, folder, stages='abc', marker=False):
    iid = d['id']
    if not re.fullmatch(r'D[1-9][0-9]*', iid):
        raise ValueError('Unsafe draft id')
    for stage in stages:
        p = Path(folder) / f'{iid}.gate_{stage}.json'
        if p.is_symlink() or (p.exists() and not p.is_file()):
            raise ValueError('Untrusted receipt')
        validate(d, stage, json.loads(p.read_text()))
    if marker:
        p = Path(folder) / f'{iid}.ok'
        if p.is_symlink() or not p.is_file() or p.read_text() != draft_hash(d) + '\n':
            raise ValueError('Invalid final receipt')
