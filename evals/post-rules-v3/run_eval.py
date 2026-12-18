"""Run regression cards in isolated directories. No dashboard operations."""
import contextlib
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import cosctl, os, subprocess, hashlib
from unittest.mock import patch
runner = cosctl.post_gate
draft_hash, template = runner.gh.draft_hash, runner.gh.template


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
            try:
                answer = runner.live(stage, runner.inputs(d, stage))
            except (json.JSONDecodeError, runner.InvalidSelection):
                raise
            except ValueError as exc:
                raise RuntimeError('Diagnostic reviewer unavailable') from exc
            checks = answer['checks']
            if set(checks) != set(runner.gh.CHECKS[stage]) or any(
                    row['status'] not in ('PASS', 'FAIL') or not runner.gh.quoted(d, row['evidence'])
                    for row in checks.values()):
                raise ValueError(f"Malformed diagnostic {d['id']} {stage}")
            if stage == 'c' and not runner.gh.quoted(d, answer.get('weakest_line')):
                raise ValueError('Missing cold read evidence')
            failed = [k for k, v in checks.items() if v["status"] == "FAIL"]
            if answer.get("verdict", "FAIL" if failed else "PASS") != ("FAIL" if failed else "PASS"):
                raise ValueError("Invalid diagnostic verdict")
            break
        except (ValueError, KeyError, TypeError, AttributeError):
            if attempt:
                raise
            print(f"Retrying invalid diagnostic output for {d['id']} {stage}", flush=True)
    failed = [key for key, row in checks.items() if row['status'] == 'FAIL']
    return dict(answer, attempts=attempt + 1, failed_checks=failed, verdict='FAIL' if failed else 'PASS',
                reviewer_model=runner.gh.MODEL, timestamp=datetime.now(timezone.utc).isoformat())


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


def validate_read(d, stage, row):
    checks = row['checks']
    if set(checks) != set(runner.gh.CHECKS[stage]):
        raise ValueError('Incomplete checks')
    for check in checks.values():
        if check['status'] not in ('PASS', 'FAIL') or not runner.gh.quoted(d, check['evidence']):
            raise ValueError('Invalid reviewer evidence')
    if stage == 'c' and not runner.gh.quoted(d, row.get('weakest_line')):
        raise ValueError('Invalid weakest line')
    failed = [k for k, v in checks.items() if v['status'] == 'FAIL']
    if row['failed_checks'] != failed or row['verdict'] != ('FAIL' if failed else 'PASS'):
        raise ValueError('Inconsistent verdict')


def error_row(reason):
    return dict(verdict='ERROR', reviewer_model=runner.gh.MODEL, timestamp=datetime.now(timezone.utc).isoformat(),
                checks={}, failed_checks=[], error=reason)


AUDITS = dict(zip('D64 D65 D66 D67 D68'.split(),
                  ['STALE_JUDGE', 'five minutes', 'ten minutes', 'OPENER_UNTESTED', 'a month']))
PAIRED = {'D903': 'COLD_READ_CLARITY', 'D904': 'NATURAL_HUMAN_TONE'}
EDITORS = {'D901': 'RYAN_HOOK_MATCH', 'D902': 'NATURAL_CLOSER'}
POSITIVES = {'D23', 'D49', 'D50'}
HISTORICAL = {'D18', 'D20'}


def validate_case(case):
    iid = case['draft']['id']
    expected = dict(vector=['PASS'] * 3, required={})
    diagnostics = {}
    if iid in PAIRED:
        target = [PAIRED[iid]]
        expected = dict(vector=['PASS', 'PASS', 'FAIL'], required={'c': target})
        alternative = dict(vector=['PASS', 'FAIL', 'Held'], required={'b': ['VOICE_AND_CORRECTIONS']})
        if case.get('production_alternative') != alternative:
            raise ValueError('Invalid alternate path ' + iid)
        diagnostics['diagnostic_c'] = dict(verdict='FAIL', required=target)
    elif 'production_alternative' in case:
        raise ValueError('Unexpected alternate path ' + iid)
    elif iid in AUDITS or iid in HISTORICAL:
        tags = [AUDITS[iid]] if iid in AUDITS else ['needs a Ryan hook', 'OPENER_UNTESTED']
        expected = dict(vector=['FAIL', 'Held', 'Held'], required={'a': tags}, validator='lint-ideas')
        if iid in AUDITS:
            diagnostics['diagnostic_b'] = dict(verdict='FAIL', required=['RYAN_HOOK_MATCH'])
            diagnostics['diagnostic_c'] = dict(observe=True)
    elif iid in EDITORS:
        expected = dict(vector=['PASS', 'FAIL', 'Held'], required={'b': [EDITORS[iid]]})
    elif iid not in POSITIVES:
        raise ValueError('Unknown case ' + iid)
    if case.get('production') != expected:
        raise ValueError('Invalid production contract ' + iid)
    for key in ('diagnostic_b', 'diagnostic_c'):
        value = case.get(key)
        if key in diagnostics:
            if value != diagnostics[key] or ('observe' in value and value['observe'] is not True):
                raise ValueError('Invalid ' + key + ' ' + iid)
        elif (not isinstance(value, dict) or set(value) != {'na'}
              or not isinstance(value['na'], str) or not value['na'].strip()):
            raise ValueError('Invalid NA ' + key + ' ' + iid)


def paths(case):
    return [case[k] for k in ('production', 'production_alternative') if k in case]


def evaluate(case):
    validate_case(case)
    d = case['draft']
    iid = d['id']
    print('Evaluating', iid, flush=True)
    results, mechanics, calls = {}, {}, []
    with tempfile.TemporaryDirectory() as work, contextlib.ExitStack() as stack:
        root = Path(work)
        state = root / 'state'
        folder = state / 'gate'
        folder.mkdir(parents=True, mode=0o700)
        for key, value in dict(DIR=root, DRAFTS=state/'drafts.json', DRAFTS_LOCK=state/'.drafts.lock',
                               RDIR=state/'redraft').items():
            stack.enter_context(patch.object(cosctl.cos, key, value))
        stack.enter_context(patch.dict(os.environ, COS_GATE_KEY_PATH=str(root/'eval.key')))
        cosctl.cos.jsave(cosctl.cos.DRAFTS, [d])
        if cosctl.visual_needed(d) and cosctl._local_image_problem(d):
            raise ValueError('Missing asset for '+iid)
        expected = cosctl.gate_steps(d, root/'draft.json', folder)
        legacy = stack.enter_context(patch.object(cosctl, '_legacy_check', wraps=cosctl._legacy_check))
        live = runner.live

        def record(stage, data):
            calls.append(stage)
            return live(stage, data)

        stack.enter_context(patch.object(runner, 'live', record))

        def execute(argv):
            name, spec = expected[len(mechanics)]
            if (argv[:2] != spec[:2] or len(argv) != len(spec) or argv[3::2] != spec[3::2]
                    or (len(argv) > 4 and Path(argv[4]) != Path(argv[2]).parent.parent/'receipts')):
                raise ValueError('Unexpected validator')
            snapshot = json.loads(Path(argv[2]).read_text())
            if snapshot != {'items': [dict(d, draft=d['text'])]}:
                raise ValueError('Snapshot mismatch')
            proc = subprocess.run(argv, cwd=ROOT, timeout=120, capture_output=True, text=True)
            if proc.returncode == 0 and not proc.stdout.strip():
                raise ValueError('Empty validator output')
            mechanics[name] = (proc.returncode, cosctl._proc_output(proc))
            print(iid, name, *mechanics[name], flush=True)
            return proc

        rc, log = cosctl.gate_cmd(iid, runner=execute)
        print(iid, log, flush=True)
        if list(mechanics) != [n for n, _ in expected] or legacy.call_count != int(cosctl.draft_mode(d) == 'legacy'):
            raise ValueError('Missing validator ' + iid)
        for stage in 'abc':
            path = folder / f'{iid}.gate_{stage}.json'
            if not path.exists():
                continue
            r = results[stage] = json.loads(path.read_text())
            if r['verdict'] == 'PASS':
                runner.gh.validate(d, stage, r)
            elif (stage == 'a' or r['signature'] != runner.gh.signature(r) or r['gate'] != stage
                  or r['draft_id'] != iid or r['draft_hash'] != draft_hash(d) or r['simulated'] is not False
                  or r['execution_mode'] != 'live' or r['reviewer_model'] != runner.gh.MODEL):
                raise ValueError('Invalid failure receipt')
            # Bind the row checked under the disposable key to the later pure score.
            r['verified_digest'] = digest(r)
            # Signed failure evidence is scored below. Keep malformed reads visible in the report.
            if stage != 'a' and r['verdict'] == 'PASS':
                validate_read(d, stage, r)
        if any(tag in log for tag in ('image-path: FAIL','snapshot: FAIL','could not load','failed to run',
                                       'invalid result','receipt: FAIL publishing')):
            raise ValueError('Invalid gate execution '+iid)
        for stage in calls:
            if stage not in results:
                results[stage] = error_row('Reviewer returned no receipt')
        if calls != [s for s in 'bc' if s in results]:
            raise ValueError('Reviewer order '+iid)
        if not rc:
            runner.gh.verify(d, folder, marker=True)
        elif (folder / f'{iid}.ok').exists():
            raise ValueError('Unexpected pass marker')
        if legacy.called:
            mechanics['legacy-idea'] = (int('legacy-idea: OK' not in log), log.split('legacy-idea:')[-1])
        for stage in 'bc':
            key = 'diagnostic_' + stage
            if 'na' not in case[key]:
                try:
                    results[key] = diagnostic(d, stage)
                except (RuntimeError, ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.TimeoutExpired) as exc:
                    results[key] = error_row('Diagnostic failed '+type(exc).__name__)
                    results[key]['attempts'] = 1 if isinstance(exc, (RuntimeError, OSError, subprocess.TimeoutExpired)) else 2
    return rc, mechanics, results


def score(case, outcome):
    rc, mechanics, results = outcome
    d = case['draft']
    missing = []
    try:
        validate_case(case)
    except ValueError as exc:
        return [], [str(exc)]
    validators = ['lint-ideas', 'lint-drafts']
    if cosctl.visual_needed(d):
        validators.append('lint-images')
    if cosctl.draft_mode(d) == 'legacy':
        validators.append('legacy-idea')
    if list(mechanics) != validators or set(results) - set('abc') - {'diagnostic_b','diagnostic_c'}:
        missing.append('stage sequence')
    status = [results.get(s, {}).get('verdict','Held') for s in 'abc']
    if any(code for code, _ in mechanics.values()):
        if status != ['Held']*3:
            missing.append('unexpected receipt')
        status[0] = 'FAIL'
    spec = next((path for path in paths(case) if path['vector'] == status), None)
    if spec is None:
        missing.append('no allowed path')
        spec = case['production']
    expected = spec['vector']
    if rc != int('FAIL' in expected) or any(
            (stage in results) != (value != 'Held' and (stage != 'a' or value == 'PASS'))
            for stage, value in zip('abc', expected)):
        missing.append('production vector')
    for stage in 'abc':
        if stage in results:
            receipt = dict(results[stage])
            verified = receipt.pop('verified_digest', None)
            if (receipt.get('gate') != stage or receipt.get('draft_hash') != draft_hash(d)
                    or receipt.get('draft_id') != d['id'] or not receipt.get('timestamp')
                    or verified != digest(receipt)):
                missing.append(stage+' receipt')
    for name, (code, output) in mechanics.items():
        if (name in ('lint-images', 'lint-drafts') and code) or code not in (0, 1) or 'Traceback (' in output or not output.strip():
            missing.append(name)
    if expected[0] == 'FAIL':
        if spec.get('validator') != 'lint-ideas' or mechanics.get('lint-ideas',(0,))[0] != 1:
            missing.append('lint-ideas')
        lines = [line.partition(': ')[2] for line in mechanics.get('lint-ideas',(0,''))[1].splitlines()
                 if line.startswith('FAIL '+d['id']+': ')]
        if not spec['required']['a']:
            missing.append('empty A')
        for tag in spec['required']['a']:
            if not any(line.startswith(tag + ':') or repr(tag) in line or
                       (tag == 'needs a Ryan hook' and 'needs a Ryan hook #' in line) for line in lines):
                missing.append('a '+tag)
    for key in ('b','c','diagnostic_b','diagnostic_c'):
        stage = key[-1]
        if key == stage:
            verdict, required = expected['abc'.index(stage)], spec['required'].get(stage, [])
        else:
            target = case[key]
            if 'na' in target:
                if set(target) != {'na'} or not isinstance(target['na'], str) or not target['na'].strip() or key in results:
                    missing.append(key+' NA')
                continue
            verdict, required = target.get('verdict'), target.get('required', [])
        if verdict == 'Held' and key not in results:
            continue
        try:
            row = results[key]
            validate_read(d, stage, row)
            if verdict is None:  # Validated audit observation
                continue
            if verdict != row['verdict'] or bool(required) != (verdict == 'FAIL'):
                missing.append(key+' verdict')
            missing.extend(key+' '+code for code in required if code not in row['failed_checks'])
        except (ValueError, KeyError, TypeError, AttributeError):
            missing.append(key+' evidence')
    return status, missing


TRUST = ('HMAC authenticates covered fields against tampering by parties without the key. '
         'Code and processes under the VPS account must be trusted. A same-UID process can read '
         '~/.config/cos-agent/gate-receipt.key, sign fabricated results or change the runner. '
         'A signature alone cannot establish that a model ran. Stronger protection requires OS isolation, '
         'a separately controlled signer and protected verification.')


def main():
    report = HERE / 'report.md'
    stamp = datetime.now(timezone.utc).isoformat()
    report.write_text('# Incomplete regression run\n\n' + stamp + '\n')
    cases = json.loads((HERE / 'cases.json').read_text())
    ids = [case['draft']['id'] for case in cases]
    if len(set(ids)) != len(ids) or set(ids) != POSITIVES | HISTORICAL | AUDITS.keys() | EDITORS.keys() | PAIRED.keys():
        raise ValueError('Invalid manifest')
    for case in cases:
        validate_case(case)
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(evaluate, case) for case in cases]
        outcomes = []
        for job in jobs:
            try:
                outcomes.append(job.result())
            except Exception as exc:
                # A broken fixture or missing receipt must not hide the other cases.
                print('Evaluation error', type(exc).__name__, flush=True)
                outcomes.append((2, {'evaluation': (2, 'FAIL ' + type(exc).__name__)}, {}))
    rows, details, groups = [], [], {}
    missed = 0
    diagnostic_groups = {'COLD_READ_CLARITY': 'Required diagnostic clarity',
                         'NATURAL_HUMAN_TONE': 'Required diagnostic tone'}
    for case, outcome in zip(cases, outcomes, strict=True):
        rc, mechanics, results = outcome
        status, missing = score(case, outcome)
        d = case['draft']
        iid = d['id']
        group = 'Negative' if 'FAIL' in case['production']['vector'] else 'Positive'
        groups.setdefault(group, []).append(not missing)
        cold = case['diagnostic_c']
        if cold.get('observe'):
            groups.setdefault('Audit pairs', []).append(not missing)
        elif 'required' in cold:
            label = diagnostic_groups[cold['required'][0]]
            groups.setdefault(label, []).append(not any(x.startswith('diagnostic_c') for x in missing))
        missed += bool(missing)
        desc = []
        for key in ('diagnostic_b','diagnostic_c'):
            r = results.get(key)
            desc.append((r['verdict'] + ' ' + ', '.join(r['failed_checks'])).strip()
                        if r else 'NA. '+case[key].get('na', 'Missing read'))
        rows.append('| '+' | '.join([iid,*status,*desc,', '.join(missing) or 'yes'])+' |')
        details.extend(['','## '+iid,'',case['source'],case.get('posted',''),case.get('annotation',''),
                        'Hash '+draft_hash(d), 'Allowed '+json.dumps(paths(case)),
                        'Actual '+json.dumps(status)+f' exit {rc}',
                        'Diagnostics '+json.dumps({k: case[k] for k in ('diagnostic_b', 'diagnostic_c')})])
        for name, (code, output) in mechanics.items():
            details.append(f'* {name} exit {code}')
            details.extend('* '+line for line in output.splitlines() if line.startswith('FAIL '))
        if missing:
            details.append('Missing '+', '.join(missing))
        for key, r in results.items():
            if key == 'a':
                details.append('A signed '+r['timestamp'])
                continue
            details.extend(['',f"{key} {r['verdict']} {r['reviewer_model']} {r['timestamp']} retries {r.get('attempts',1)-1}",
                            'Input '+hashlib.sha256(runner.review_input(runner.inputs(d,key[-1])).encode()).hexdigest()])
            if r.get('error'):
                details.append('Review error '+r['error'])
            for name, check in r['checks'].items():
                if not isinstance(check, dict):
                    details.append(f'* {name} malformed check')
                    continue
                details.append(f"* {name} {check.get('status')} {check.get('evidence')!r} {check.get('reason','')}")
            if 'weakest_line' in r:
                details.append('Weakest line '+repr(r['weakest_line']))
    totals = ' '.join(f'{name} {sum(hits)}/{len(hits)}.' for name, hits in groups.items())
    summary = f'Matched {len(cases)-missed}/{len(cases)}. {totals} Unexpected outcomes {missed}.'
    context = footprint()
    oversized = any(int(x.split('|')[-2]) >= 2500 for x in context[7:])
    lines = ['# Live post regression','',stamp,summary,TRUST,'',
             'Held means no invocation or receipt. Independent diagnostic reads issue no receipts.',
             '| Card | A | B | C | Diagnostic B | Diagnostic C | Match or missing |','|'+' :--- |'*7,*rows,'',*context,*details]
    report.write_text('\n'.join(line.rstrip() for line in lines)+'\n')
    print(summary, 'Oversized context', oversized)
    if missed or oversized:
        return 1
    inventory = HERE/'inventory.md'
    heading = '## V3.2.1 live run'
    history = inventory.read_bytes().decode().splitlines(keepends=True)
    start = next((i for i, line in enumerate(history) if line.rstrip('\r\n') == heading), len(history))
    prefix = ''.join(history[:start])
    if prefix and not prefix.endswith('\n\n'):
        prefix += '\n' if prefix.endswith('\n') else '\n\n'
    annotation = next(c['annotation'] for c in cases if c['draft']['id']=='D49')
    updated = prefix + heading + '\n\n' + stamp + ' ' + summary + ' See [evidence](report.md).\n\n' + annotation + '\n'
    temp = inventory.with_suffix('.tmp')
    temp.write_text(updated)
    temp.replace(inventory)
    return 0


if __name__ == '__main__':
    sys.exit(main())
