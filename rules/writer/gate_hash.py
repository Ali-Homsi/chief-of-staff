"""Shared post identity, Ryan templates and fail closed receipt validation."""
import hashlib
import hmac
import json
import os
import re
import secrets
import stat
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ('text', 'image_text', 'image_path', 'format', 'dashboard_format', 'hook', 'quote_url',
          'why', 'facts', 'sources', 'source_excerpt')
MODEL = 'gpt-6.2-sol'
CHECKS = {
    'b': 'RYAN_HOOK_MATCH HOOK_PAYOFF ONE_POINT_CONCRETE_EXAMPLE ORIGINAL_VALUE_ADD VOICE_AND_CORRECTIONS NATURAL_CLOSER PUBLIC_SAFE'.split(),
    'c': 'COLD_READ_CLARITY SCROLL_STOP_PULL NATURAL_HUMAN_TONE'.split(),
}


def draft_hash(d, *, image_bytes=None):
    def norm(x):
        return x.replace('\r\n', '\n').replace('\r', '\n').rstrip('\n') if isinstance(x, str) else x
    obj = {k: norm(d.get(k, '')) for k in FIELDS}
    raw_path = d.get('image_path')
    path = Path(raw_path).expanduser() if raw_path else None
    image_digest = ''
    if image_bytes is not None:
        image_digest = hashlib.sha256(image_bytes).hexdigest()
    elif path and path.is_file():
        image_hash = hashlib.sha256()
        with path.open('rb') as image:
            while chunk := image.read(64 * 1024):
                image_hash.update(chunk)
        image_digest = image_hash.hexdigest()
    obj['image_sha256'] = image_digest
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(raw.encode()).hexdigest()


def _selfcheck_image_hash():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        path = Path(directory) / 'image.bin'
        draft = {'image_path': str(path)}
        missing_hash = draft_hash(draft)
        path.write_bytes(b'')
        empty_hash = draft_hash(draft)
        assert empty_hash != missing_hash

        data = b'\x00\xff' * (64 * 1024) + b'\x00'
        path.write_bytes(data)
        original_hash = draft_hash(draft)
        assert original_hash == draft_hash(draft, image_bytes=data)
        assert empty_hash == draft_hash(draft, image_bytes=b'')

        path.write_bytes(data[:-1] + b'\x01')
        assert draft_hash(draft) != original_hash
        assert draft_hash(draft, image_bytes=data) == original_hash


def status_identity(url):
    if not isinstance(url, str):
        return None
    match = re.fullmatch(
        r'https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/([0-9]{5,25})(?:[/?#]\S*)?',
        url.strip())
    return (match[1].lower(), match[2]) if match else None


def status_url(url):
    return status_identity(url) is not None


def quote_validation(d):
    """Return whether the source is the frame and any attribution errors."""
    why = str(d.get('why') or '').strip()
    prefix = re.match(r'Quote of\b', why, re.I | re.ASCII)
    declared = bool(prefix) or d.get('format') in ('quote', 'quote-post')
    url = d.get('quote_url')
    if url is None:
        return False, ['Quote of card requires quote_url'] if declared else []
    identity = status_identity(url)
    if not identity:
        return False, ['quote_url must be a valid X or Twitter status URL']
    errors = []
    sources = d.get('sources')
    if (not isinstance(sources, list) or not all(isinstance(s, str) for s in sources)
            or url.strip() not in [s.strip() for s in sources]):
        errors.append('quote_url must appear as an exact entry in sources')
    if prefix:
        attribution = re.match(r'Quote of @([A-Za-z0-9_]{1,15})\s+([0-9]{5,25})', why, re.I | re.ASCII)
        if not attribution or re.match(r'\w', why[attribution.end():]):
            errors.append('Quote of requires a complete handle and status ID')
        else:
            if attribution[1].lower() != identity[0]:
                errors.append('Quote of handle differs from quote_url')
            if attribution[2] != identity[1]:
                errors.append('Quote of status ID differs from quote_url')
    return declared, errors


def quote(d):
    declared, errors = quote_validation(d)
    return declared and not errors and 'hook' not in d and 'hooks_tested' not in d


def template(d):
    if quote(d):
        return None
    if d.get('hook') == 'direct':
        return 'direct'
    n = str(d.get('hook')).strip().removeprefix('#')
    path = Path(__file__).resolve().parents[1] / 'hooks/ryan-50-hooks.md'
    for line in path.read_text().splitlines():
        if line.startswith(n + '. ') and n not in ('4', '31'):
            return line
    raise ValueError('Missing or banned Ryan hook')


def quoted(d, value):
    return isinstance(value, str) and bool(value.strip()) and any(
        value in (d.get(k) or '') for k in ('text', 'image_text') if isinstance(d.get(k), str))


def _key():
    path = Path(os.environ.get('COS_GATE_KEY_PATH', '~/.config/cos-agent/gate-receipt.key')).expanduser()
    if path.resolve().is_relative_to(Path(__file__).resolve().parents[2]) or any(
            (parent / '.git').exists() for parent in path.resolve().parents):
        raise ValueError('Receipt key must be outside git')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as out:
            out.write(secrets.token_bytes(32))
    except FileExistsError:
        pass
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as src:
        info = os.fstat(src.fileno())
        if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600 or
                info.st_uid != os.getuid() or info.st_size != 32 or info.st_nlink != 1):
            raise ValueError('Unsafe receipt key')
        return src.read()


def signature(r):
    payload = {k: v for k, v in r.items() if k != 'signature'}
    return hmac.new(_key(), json.dumps(payload, sort_keys=True, separators=(',', ':')).encode(),
                    hashlib.sha256).hexdigest()


def receipt(d, gate='a', *, simulated=False, **data):
    r = dict(draft_id=d['id'], gate=gate, draft_hash=draft_hash(d),
             timestamp=datetime.now(timezone.utc).isoformat(), simulated=simulated,
             execution_mode='mock' if simulated else 'live', verdict='PASS', **data)
    r.setdefault('reviewer_model', 'mechanical')
    if not simulated:
        r['signature'] = signature(r)
    return r


def validate(d, stage, r, *, allow_simulated=False):
    if not isinstance(r, dict) or r.get('draft_hash') != draft_hash(d) or r.get('verdict') != 'PASS':
        raise ValueError(f'Gate {stage} failed or stale')
    if r.get('draft_id') != d['id'] or r.get('gate') != stage:
        raise ValueError('Wrong draft or gate')
    if r.get('simulated') is False and r.get('execution_mode') == 'live':
        sig = r.get('signature')
        if not isinstance(sig, str) or not sig.isascii() or not hmac.compare_digest(sig, signature(r)):
            raise ValueError('Invalid receipt signature')
    elif not (allow_simulated and r.get('simulated') is True and r.get('execution_mode') == 'mock'):
        raise ValueError('Untrusted receipt provenance')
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
        na = key == 'RYAN_HOOK_MATCH' and quote(d)
        if not isinstance(row, dict) or row.get('status') != ('NA' if na else 'PASS'):
            raise ValueError(f'Invalid verdict for {key}')
        evidence = row.get('evidence')
        if not isinstance(evidence, str) or not evidence.strip() or (not na and not quoted(d, evidence)):
            raise ValueError(f'Invalid evidence for {key}')
    if stage == 'c' and not quoted(d, r.get('weakest_line')):
        raise ValueError('Stale or missing weakest_line')


def verify(d, folder, stages='abc', marker=False, *, allow_simulated=False):
    iid = d['id']
    if not re.fullmatch(r'D[1-9][0-9]*', iid):
        raise ValueError('Unsafe draft id')
    for stage in stages:
        p = Path(folder) / f'{iid}.gate_{stage}.json'
        if p.is_symlink() or (p.exists() and not p.is_file()):
            raise ValueError('Untrusted receipt')
        validate(d, stage, json.loads(p.read_text()), allow_simulated=allow_simulated)
    if marker:
        p = Path(folder) / f'{iid}.ok'
        if p.is_symlink() or not p.is_file() or p.read_text() != draft_hash(d) + '\n':
            raise ValueError('Invalid final receipt')
