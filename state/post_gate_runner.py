#!/usr/bin/env python3
"""Fresh tool-free reviews. Dry runs use disposable receipts only."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WRITER = ROOT / 'rules/writer'
sys.path.insert(0, str(WRITER))
import gate_hash as gh


def inputs(d, stage):
    data = {k: d.get(k, '') for k in ('text', 'image_text')}
    if stage == 'b':
        data.update({k: d.get(k) for k in ('format', 'why', 'facts', 'sources', 'source_excerpt', 'hook', 'quote_url')})
        data['template'] = gh.template(d)
        for name in ('VOICE-AND-COPY', 'voice-examples', 'corrections'):
            data[name] = (WRITER / (name + '.md')).read_text().split('## Archive')[0]
    return data


class InvalidSelection(ValueError):
    """Malformed model output, distinct from an unavailable reviewer."""


def public_lines(data):
    return {f'{prefix}{n}': line
            for field, prefix in (('text', 'T'), ('image_text', 'I'))
            for n, line in enumerate((data.get(field) or '').splitlines(), 1)
            if line.strip()}


def review_input(data):
    # Keep the original reading order and whitespace visible alongside the lookup.
    return (json.dumps(data, ensure_ascii=False) + '\nPublic line index (same copy):\n'
            + json.dumps(public_lines(data), ensure_ascii=False))


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise InvalidSelection('Duplicate reviewer field')
    return fields


def resolve(stage, data, raw):
    lines = public_lines(data)

    def selected(ref):
        if not isinstance(ref, str) or ref not in lines:
            raise InvalidSelection('Expected one public line ID')
        return lines[ref]

    answer = json.loads(raw, object_pairs_hook=unique_fields)
    fields = {'checks', 'weakest_line_id'} if stage == 'c' else {'checks'}
    if not isinstance(answer, dict) or set(answer) - {'verdict'} != fields:
        raise InvalidSelection('Unexpected reviewer fields')
    checks = answer['checks']
    if not isinstance(checks, dict) or set(checks) != set(gh.CHECKS[stage]):
        raise InvalidSelection('Incomplete review checks')
    for key, row in checks.items():
        if not isinstance(row, dict) or set(row) != {'status', 'evidence_id', 'reason'}:
            raise InvalidSelection(f'Invalid selection fields for {key}')
        if not isinstance(row['reason'], str) or not row['reason'].strip():
            raise InvalidSelection(f'Missing reason for {key}')
        ref = row.pop('evidence_id')
        if row['status'] == 'NA':
            # inputs() obtains a null template only for a validated quote frame.
            if key != 'RYAN_HOOK_MATCH' or data['template'] is not None or ref is not None:
                raise InvalidSelection('Invalid quote frame exception')
            row['evidence'] = row['reason']
        elif row['status'] in ('PASS', 'FAIL'):
            row['evidence'] = selected(ref)
        else:
            raise InvalidSelection(f'Unknown status for {key}')
    if stage == 'c':
        answer['weakest_line'] = selected(answer.pop('weakest_line_id'))
    verdict = 'FAIL' if any(r['status'] == 'FAIL' for r in checks.values()) else 'PASS'
    if answer.get('verdict', verdict) != verdict:
        raise InvalidSelection('Inconsistent reviewer verdict')
    return answer


def live(stage, data):
    pi = shutil.which('pi') or next((str(p) for p in sorted(
        (Path.home() / '.nvm/versions/node').glob('*/bin/pi'), reverse=True)), None)
    if not pi:
        raise ValueError('Pi unavailable')
    prompt = (WRITER / ('gate-b-editor.md' if stage == 'b' else 'gate-c-reader.md')).read_text()
    shape = {'checks': {key: {'status': 'PASS or FAIL', 'evidence_id': 'line ID',
                              'reason': 'explanation'} for key in gh.CHECKS[stage]}}
    if stage == 'c':
        shape['weakest_line_id'] = 'line ID'
    elif data['template'] is None:
        shape['checks']['RYAN_HOOK_MATCH'] = dict(status='NA or FAIL', evidence_id='null for NA or line ID for FAIL',
                                                  reason='explanation')
    prompt += ('\nThe public line index repeats the copy for reference only. Use its exact T (text) '
               'or I (image_text) IDs. Never supply literal quotations in ID fields.')
    prompt += '\nUse this exact JSON shape, including the outer checks key.\n' + json.dumps(shape)
    args = [pi, '--no-session', '--no-tools', '--no-mcp', '--no-context-files',
            '--no-extensions', '--no-skills', '--model', gh.MODEL, '--system-prompt', prompt, '-p']
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run(args, cwd=work, input=review_input(data),
                                capture_output=True, timeout=180, text=True,
                                env=dict(os.environ, PATH=str(Path(pi).parent) + ':' + os.environ['PATH']))
    if result.returncode:
        raise ValueError(f'Pi review {stage} unavailable (exit {result.returncode})')
    raw = result.stdout.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip()
    return resolve(stage, data, raw)


def mock(stage, data):
    line = data['text'].splitlines()[0]
    return dict(checks={key: dict(status='NA' if key == 'RYAN_HOOK_MATCH' and
                                      not data.get('template') else 'PASS', evidence=line)
                        for key in gh.CHECKS[stage]}, weakest_line=line)


def review(d, folder, reviewer=None):
    reviewer = live if reviewer is None else reviewer
    simulated = reviewer is not live
    gh.verify(d, folder, 'a')
    for stage in 'bc':
        (folder / f"{d['id']}.gate_{stage}.json").unlink(missing_ok=True)
    for stage in 'bc':
        gh.verify(d, folder, 'a' if stage == 'b' else 'ab', allow_simulated=simulated)
        print(f"Gate {stage.upper()} reviewing {d['id']}", flush=True)
        identity = gh.draft_hash(d)
        answer = reviewer(stage, inputs(d, stage))
        checks = answer.get('checks')
        if not isinstance(checks, dict):
            raise ValueError('Missing checks from reviewer')
        extra = {'weakest_line': answer.get('weakest_line')} if stage == 'c' else {}
        failed = [k for k, row in checks.items() if row.get('status') == 'FAIL']
        r = gh.receipt(d, stage, simulated=simulated, reviewer_model=gh.MODEL,
                       checks=checks, failed_checks=failed, **extra)
        if identity != r['draft_hash']:
            raise ValueError('Draft changed during review')
        try:
            if answer.get('verdict', 'PASS') != 'PASS':
                raise ValueError('Reviewer rejected the draft')
            gh.validate(d, stage, r, allow_simulated=simulated)
        except ValueError as exc:
            r.update(verdict='FAIL', error=str(exc))
            if not simulated:
                r['signature'] = gh.signature(r)
        path = folder / f"{d['id']}.gate_{stage}.json"
        with path.open('x') as out:
            json.dump(r, out, ensure_ascii=False)
        print(f"Gate {stage.upper()} {r['verdict']} {r['failed_checks']}", flush=True)
        if r['verdict'] != 'PASS':
            return False
    gh.verify(d, folder, allow_simulated=simulated)
    return True


def run(d, folder, dry=False):
    if dry:
        with tempfile.TemporaryDirectory() as tmp:
            return pipeline(d, Path(tmp) / 'gate', mock)
    return pipeline(d, folder, live)


def pipeline(d, folder, reviewer):
    with tempfile.TemporaryDirectory() as work:
        file = Path(work) / 'input.json'
        file.write_text(json.dumps({'items': [d]}))
        command = [sys.executable, str(ROOT / 'rules/ideas/lint-ideas.py'), str(file),
                   '--gate-dir', str(folder)]
        result = subprocess.run(command + ['--gate-a-only'], capture_output=True, text=True)
        print(result.stdout or result.stderr)
        if result.returncode:
            return False
        return review(d, folder, reviewer) and (reviewer is not live or subprocess.run(command).returncode == 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--draft', type=Path, required=True)
    parser.add_argument('--gate-dir', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        d = json.loads(args.draft.read_text())
        if 'items' in d:
            d, = d['items']
        return 0 if run(d, args.gate_dir, args.dry_run) else 1
    except (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired) as exc:
        print(f'Review failed: {exc}')
        return 1


if __name__ == '__main__':
    sys.exit(main())
