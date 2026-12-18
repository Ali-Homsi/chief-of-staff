"""Run regression cards in isolated directories. No dashboard operations."""
import contextlib
from concurrent.futures import ProcessPoolExecutor
import io
import re
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'state'))
import post_gate_runner as runner
from gate_hash import draft_hash, template


def measure(label, texts):
    return f"| {label} | {len(texts)} | {sum(len(s.splitlines()) for s in texts)} | {sum(len(s.split()) for s in texts)} | {(sum(map(len, texts)) + 3) // 4} |"


def footprint():
    w = ROOT / 'rules/writer'
    old = list((ROOT / 'rules/archive/post-rules-v2').glob('*.md'))
    old = [p for p in old if p.name != 'README.md']
    old += [ROOT / 'rules' / p for p in (
        'ideas/learned-ideas.md', 'ideas/swipe-file.md', 'writer/story-bible.md',
        'writer/content-pillars.md', 'hooks/ryan-50-hooks.md', 'writer/slop-banlist.md',
        'research/x-growth-playbook-2026-12-06.md', 'research/ryan-denche-voice-patterns-2026-12-06.md')]
    base = [(w / p).read_text().split('## Archive')[0] for p in (
        'POST-ROUTER.md', 'VOICE-AND-COPY.md', 'voice-examples.md', 'corrections.md')]
    return ['## Context', '', 'Rule text only, rounded up at four characters per token. Excludes variable copy and source data.', '',
            '| Stage | Files | Lines | Words | Est. tokens |', '| :--- | ---: | ---: | ---: | ---: |',
            measure('Legacy comparison', [p.read_text() for p in old]),
            *[measure(p.stem, base + [p.read_text()]) for p in sorted((w / 'formats').glob('*.md'))],
            measure('Hook', [(ROOT / 'rules/hooks/ryan-50-hooks.md').read_text()]),
            measure('Editor', base[1:] + [(w / 'gate-b-editor.md').read_text()]),
            measure('Reader', [(w / 'gate-c-reader.md').read_text()])]


def diagnostic(d, stage):
    for attempt in range(2):
        try:
            answer = runner.live(stage, runner.inputs(d, stage))
            checks = answer['checks']
            if set(checks) != set(runner.gh.CHECKS[stage]) or any(
                    row['status'] not in ('PASS', 'FAIL') or not runner.gh.quoted(d, row['evidence'])
                    for row in checks.values()):
                raise ValueError(f"Malformed diagnostic {d['id']} {stage}")
            if stage == 'c' and not runner.gh.quoted(d, answer.get('weakest_line')):
                raise ValueError('Missing cold read evidence')
            break
        except (ValueError, KeyError, TypeError):
            if attempt:
                raise
            print(f"Retrying invalid diagnostic output for {d['id']} {stage}", flush=True)
    failed = [key for key, row in checks.items() if row['status'] == 'FAIL']
    return dict(answer, attempts=attempt + 1, failed_checks=failed, verdict='FAIL' if failed else 'PASS',
                reviewer_model=runner.gh.MODEL, timestamp=datetime.now(timezone.utc).isoformat())


def evaluate(case):
    """Separate process per concurrent pipeline so logs and temporary receipts stay isolated."""
    d = case['draft']
    iid = d['id']
    print('Evaluating', iid, flush=True)
    results = {}
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work) / 'gate'
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            passed = runner.run(d, folder)
        print(log.getvalue(), flush=True)
        for stage in 'abc':
            path = folder / f'{iid}.gate_{stage}.json'
            if path.exists():
                results[stage] = json.loads(path.read_text())
    if case.get('diagnostic'):
        for stage in 'bc':
            results['diagnostic ' + stage] = diagnostic(d, stage)
    return passed, results, log.getvalue()


def main():
    rows, details = [], []
    groups = {}
    cases = json.loads((HERE / 'cases.json').read_text())
    with ProcessPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(evaluate, cases))
    for case, (passed, results, log) in zip(cases, outcomes, strict=True):
        d = case['draft']
        iid = d['id']
        fails = [line for line in log.splitlines() if line.startswith('FAIL ' + iid + ':')]
        # A diagnostic failure cannot satisfy a production target, or the reverse.
        target = case.get('expected_gate')
        observed = set(results.get('diagnostic b' if case.get('diagnostic') else target, {}).get('failed_checks', []))
        missing = [key for key in case.get('expected_codes', [])
                   if key not in observed and not any(key in line for line in fails)]
        status = [results.get(k, {}).get('verdict', 'FAIL' if k == 'a' and fails else 'Held') for k in 'abc']
        expected = ['PASS' if not target or k < target
                    else 'FAIL' if k == target else 'Held' for k in 'abc']
        match = passed == (case['expected'] == 'PASS') and status == expected and not missing
        group = 'Positive' if not target else 'Audit' if case.get('diagnostic') else 'Negative at ' + target.upper()
        groups.setdefault(group, []).append(match)
        desc = []
        for stage in ('diagnostic b', 'diagnostic c'):
            r = results.get(stage, {})
            desc.append(', '.join(r.get('failed_checks', [])) or r.get('verdict', 'n/a'))
        rows.append('| ' + ' | '.join([iid, case['expected'], *status, 'PASS' if passed else 'FAIL',
                                       *desc, 'yes' if match else 'NO']) + ' |')
        details.extend(['', '## ' + iid, '', case['source'], case.get('posted',''), case.get('annotation',''),
                        'Hash ' + draft_hash(d), 'Opening ' + d['text'].splitlines()[0]])
        if d.get('hook'):
            details.append('Template ' + template(d))
        if case.get('expected_codes'):
            details.append('Expected checks ' + ', '.join(case['expected_codes']))
        if missing:
            details.append('Missing ' + ', '.join(missing))
        details.extend('* ' + line for line in fails)
        for stage, r in results.items():
            if stage == 'a':
                continue
            details.extend(['', f"Gate {stage.upper()} {r['verdict']} {r['reviewer_model']} {r['timestamp']}"])
            if r.get('attempts', 1) > 1:
                details.append('Retried malformed diagnostic output.')
            for key, check in r['checks'].items():
                details.append(f"* {key} {check['status']} {check['evidence']!r} {check.get('reason','')}")
            if r.get('error'):
                details.append(r['error'])
            if 'weakest_line' in r:
                details.append('Weakest line ' + repr(r['weakest_line']))
    negatives = [hit for name, hits in groups.items() if name != 'Positive' for hit in hits]
    missed = sum(not hit for hits in groups.values() for hit in hits)
    groups['All negative'] = negatives
    summary = ' '.join(f'{name} {sum(hits)}/{len(hits)} ({sum(hits)/len(hits):.0%}).'
                       for name, hits in groups.items()) + f' Unexpected outcomes {missed}. Exit {int(bool(missed))}.'
    lines = ['# Live post regression', '', summary, '',
             'Held indicates production stopped. Diagnostic columns list failed checks from independent live reads. They issue no receipts.', '',
             '| Card | Expected | A | B | C | Result | Diagnostic B | Diagnostic C | Match |',
             '|' + ' :--- |' * 9, *rows, '', *footprint(), *details]
    report = '\n'.join(line.rstrip() for line in lines) + '\n'
    (HERE / 'report.md').write_text(re.sub(r'(?<=\s)--(?=\s)', ',', report.replace(chr(8212), ', ').replace(chr(8211), '-')))
    print(summary)
    return int(bool(missed))


if __name__ == '__main__':
    sys.exit(main())
