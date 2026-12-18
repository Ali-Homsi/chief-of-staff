"""Run regression cards in isolated directories. No dashboard operations."""
import contextlib
import io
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
    return ['## Context', '', 'Rule text only, rounded up at four characters per token. Excludes variable copy and source data. The comparison set uses the nine retired files plus the eight references listed in run_eval.py. The original plan estimated 100,313 tokens.', '',
            '| Stage | Files | Lines | Words | Est. tokens |', '| :--- | ---: | ---: | ---: | ---: |',
            measure('Legacy comparison', [p.read_text() for p in old]),
            *[measure(p.stem, base + [p.read_text()]) for p in sorted((w / 'formats').glob('*.md'))],
            measure('Hook', [(ROOT / 'rules/hooks/ryan-50-hooks.md').read_text()]),
            measure('Editor', base[1:] + [(w / 'gate-b-editor.md').read_text()]),
            measure('Reader', [(w / 'gate-c-reader.md').read_text()])]


def main():
    rows, details = [], []
    missed = caught = positives = 0
    for case in json.loads((HERE / 'cases.json').read_text()):
        d = case['draft']
        iid = d['id']
        print('Evaluating', iid, flush=True)
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / 'gate'
            log = io.StringIO()
            with contextlib.redirect_stdout(log):
                passed = runner.run(d, folder)
            print(log.getvalue(), flush=True)
            results = {}
            for stage in 'abc':
                path = folder / f'{iid}.gate_{stage}.json'
                if path.exists():
                    results[stage] = json.loads(path.read_text())
            status = [results.get(k, {}).get('verdict', 'FAIL' if k == 'a' else 'Held') for k in 'abc']
            audit = iid in ('D64','D65','D66','D67','D68')
            matched = not audit or case['expected_codes'][0] in log.getvalue()
            if passed != (case['expected'] == 'PASS') or not matched:
                missed += 1
            if audit:
                caught += int(not passed and matched)
            positives += int(passed and case['expected'] == 'PASS')
            before = 'PASS per audit' if int(iid[1:]) >= 64 else ('Posted' if case['expected'] == 'PASS' else 'Rejected')
            rows.append('| ' + ' | '.join([iid, before, case['expected'], *status, 'PASS' if passed else 'FAIL']) + ' |')
            details.extend(['', '## ' + iid, '', case['source'], case.get('posted',''), case.get('annotation',''),
                            'Hash ' + draft_hash(d), 'Opening ' + d['text'].splitlines()[0]])
            if d.get('hook'):
                details.append('Template ' + template(d))
            if case.get('expected_codes'):
                details.append('Audit targets ' + ', '.join(case['expected_codes']))
            details.extend('* ' + line for line in log.getvalue().splitlines() if line.startswith('FAIL'))
            for stage, r in results.items():
                if stage == 'a':
                    continue
                details.extend(['', f"Gate {stage.upper()} {r['verdict']} {r['reviewer_model']} {r['timestamp']}"])
                for key, check in r['checks'].items():
                    details.append(f"* {key} {check['status']} {check['evidence']!r} {check.get('reason','')}")
                if r.get('failed_checks'):
                    details.append("Failed checks include " + ", ".join(r['failed_checks']) + ".")
                elif r.get('error'):
                    details.append(r['error'])
                if stage == 'c':
                    details.append('Weakest line ' + repr(r.get('weakest_line')))
    summary = f'Caught {caught}/5 audit cases. Positive passes {positives}/3. Unexpected outcomes {missed}.'
    lines = ['# Live post regression', '', summary, '',
             'The first completed run caught all five negatives. D23 and D49 failed the editor because source excerpts were missing. D49 also lacked visible support for the speed claim. D50 passed. The table uses a fresh run with source excerpts from local records for all controls. Public copy and thresholds stayed fixed.', '',
             'Held means the prior gate stopped evaluation. Audit targets are historical diagnoses, never observed reviewer verdicts. Posted controls use saved card copy matched to dashboard events in learned-ideas.md. Delivery metadata is excluded. No claim of personal authorship.', '',
             '| Card | Before | Expected | A | B | C | Result |', '| :--- | :--- | :--- | :--- | :--- | :--- | :--- |', *rows, '', *footprint(), *details]
    report = '\n'.join(line.rstrip() for line in lines) + '\n'
    (HERE / 'report.md').write_text(report.replace(chr(8212), ', ').replace(chr(8211), '-').replace(' ' + '-' * 2 + ' ', ', '))
    print(summary)
    return int(bool(missed))


if __name__ == '__main__':
    sys.exit(main())
