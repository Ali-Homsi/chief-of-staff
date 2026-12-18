import contextlib
import os
import subprocess
import copy
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import cosctl
from state import post_gate_runner as runner
from rules.writer import gate_hash as gh

lint = runpy.run_path(str(ROOT / 'rules/ideas/lint-ideas.py'))
vague = lint['find_vague_claims']


class Gates(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        key = patch.dict(os.environ, COS_GATE_KEY_PATH=str(self.path / 'test.key'))
        key.start()
        self.addCleanup(key.stop)
        self.d = dict(id='D123', text='Stop waiting for inspiration to strike. Start writing about your last bug.', hook=10,
                      format='text', why='No source post', topic_source='desk',
                      point='write', audience='builders', forward_test='a friend who writes',
                      angles_tested=['a','b','c'], cta='none', idea_version=2)
        self.d['hooks_tested'] = [self.d['text'], 'a', 'b', 'c', 'd']

    def issues(self, **fields):
        return ' '.join(lint['check'](dict(self.d, **fields), lint['lint_mod']()))

    def test_editor_facts_and_cold_read_inputs(self):
        cases = json.loads(Path(__file__).with_name('cases.json').read_text())
        d = next(case['draft'] for case in cases if case['draft']['id'] == 'D23')
        for field in ('facts', 'sources', 'source_excerpt'):
            self.assertTrue(d[field])
        self.assertEqual(runner.inputs(d, 'b')['facts'], d['facts'])
        self.assertEqual(runner.inputs(d, 'c'), {k: d[k] for k in ('text', 'image_text')})

    def test_regression_reasons(self):
        import run_eval as ev
        cases = json.loads(Path(__file__).with_name('cases.json').read_text())

        def change(reads, key, *failures):
            changed = copy.deepcopy(reads)
            row = changed[key]
            for name, check in row['checks'].items():
                check['status'] = 'FAIL' if name in failures else 'PASS'
            row.update(verdict='FAIL' if failures else 'PASS', failed_checks=list(failures))
            return changed

        for case in cases:
            d = case['draft']
            iid = d['id']
            for spec in ev.paths(case):
                production = [(s, spec['required'].get(s, [])) for s, verdict in
                              zip('bc', spec['vector'][1:]) if verdict != 'Held']
                diagnostics = [(s, case['diagnostic_'+s].get('required', [])) for s in 'bc'
                               if 'na' not in case['diagnostic_'+s]]
                script = production + diagnostics
                calls = []

                def fixture(stage, data):
                    expected, codes = script[len(calls)]
                    calls.append(stage)
                    self.assertEqual(stage, expected)
                    if stage == 'c':
                        self.assertEqual(data, {k: d.get(k, '') for k in ('text', 'image_text')})
                    row = runner.mock(stage, data)
                    for key in codes:
                        row['checks'][key]['status'] = 'FAIL'
                    return row

                with self.subTest(card=iid, path=spec['vector']), patch.object(
                        ev.runner, 'live', side_effect=fixture), contextlib.redirect_stdout(__import__('io').StringIO()):
                    outcome = ev.evaluate(case)
                    status, missing = ev.score(case, outcome)
                    self.assertEqual(missing, [])
                    self.assertEqual(status, spec['vector'])
                    self.assertEqual(calls, [s for s, _ in script])
                    rc, mechanics, reads = outcome
                    self.assertEqual([s for s in 'bc' if s in reads], [s for s, _ in production])

                    def miss(changed=case, m=mechanics, r=reads, code=rc):
                        self.assertTrue(ev.score(changed, (code, m, r))[1])

                    miss(m={})
                    miss(code=3)
                    for stage in 'abc':
                        if stage in reads:
                            miss(r=dict(reads, **{stage: dict(reads[stage], signature='tampered')}))
                    miss(r=dict(reads, unknown={}))
                    for key in ('diagnostic_b', 'diagnostic_c'):
                        if case[key] != {'observe': True}:
                            miss(dict(case, **{key: {'observe': True}}))
                    if iid not in ev.PAIRED:
                        miss(dict(case, production_alternative=spec))
                    if 'diagnostic_c' in reads:
                        miss(r={k: v for k, v in reads.items() if k != 'diagnostic_c'})
                        miss(r=dict(reads, diagnostic_c={}))
                        miss(r=dict(reads, diagnostic_c=dict(reads['diagnostic_c'], weakest_line='')))
                        miss(r=dict(reads, diagnostic_c=dict(reads['diagnostic_c'], verdict='ERROR')))
                    if iid in ev.AUDITS:
                        self.assertEqual(reads['diagnostic_c']['verdict'], 'PASS')
                        observed = change(reads, 'diagnostic_c', 'COLD_READ_CLARITY')
                        self.assertEqual(ev.score(case, (rc, mechanics, observed))[1], [])
                        miss(r=dict(reads, diagnostic_b=reads['diagnostic_c']))
                        miss(r=change(reads, 'diagnostic_b', 'NATURAL_CLOSER'))
                        miss(r=change(reads, 'diagnostic_b'))
                        changed = copy.deepcopy(case)
                        changed['diagnostic_b']['required'].append('NATURAL_CLOSER')
                        miss(changed)
                        miss(dict(case, diagnostic_c=dict(verdict='FAIL', required=['NATURAL_HUMAN_TONE'])))
                        miss(m=dict(mechanics, **{'lint-ideas': (1, mechanics['lint-ideas'][1]+' RYAN_HOOK_MATCH')}),
                             r={'diagnostic_c': reads['diagnostic_c']})
                        if iid == 'D67':
                            miss(m=dict(mechanics, **{'lint-ideas': (1, "FAIL D67: 'a week'")}))
                    if status == ['PASS']*3:
                        for step in ('lint-drafts', 'lint-images'):
                            miss(m=dict(mechanics, **{step: (1, 'FAIL')}))
                        miss(r=dict(reads, b={'error': 'review unavailable'}))
                    if iid in ev.PAIRED:
                        target = ev.PAIRED[iid]
                        other = next(x for x in ev.PAIRED.values() if x != target)
                        self.assertEqual(calls, ['b', 'c', 'c'] if 'c' in reads else ['b', 'c'])
                        self.assertEqual(reads['diagnostic_c']['failed_checks'], [target])
                        miss(r=change(reads, 'diagnostic_c'))
                        miss(r=change(reads, 'diagnostic_c', other))
                        miss(r=dict(reads, diagnostic_c=reads['b']))
                        miss(r=dict(reads, a={'verdict': 'FAIL'}))
                        miss(dict(case, diagnostic_c=dict(verdict='FAIL', required=[other])))
                        miss(dict(case, production_alternative=None))
                        miss(dict(case, production=dict(vector=['PASS']*3, required={})))
                        if 'c' in reads:
                            miss(r=change(reads, 'c', other))
                            miss(r=dict(reads, b=reads['c'], c=reads['b']))
                        else:
                            miss(r=change(reads, 'b', 'NATURAL_CLOSER'))
                            miss(r=dict(reads, c=reads['diagnostic_c']))
                    if iid in ev.EDITORS:
                        miss(r=change(reads, 'b', 'VOICE_AND_CORRECTIONS'))
                    if iid in ev.HISTORICAL:
                        miss(m=dict(mechanics, **{'lint-ideas': (1, mechanics['lint-ideas'][1].replace('OPENER_UNTESTED', ''))}))

    def test_claims(self):
        for phrase in ['in five minutes','ten minutes','two hours','three days','took a week',
                       'thirty seconds','hundred','thousand','five followers','twenty-one sales',
                       'five subscribers','twenty users','ten installs','two more customers',
                       'twice as fast','half the time','3x faster','ten times faster']:
            self.assertTrue(vague(phrase), phrase)
        for phrase in ['one thing','first line','a second model','a user']:
            self.assertFalse(vague(phrase), phrase)
        self.assertFalse(vague('in five minutes', {'5'}))
        self.assertTrue(vague('five minutes', {'50'}))
        self.assertTrue(vague('five minutes', {'5 followers'}))
        self.assertFalse(vague('five minutes', {'5 minutes'}))
        self.assertTrue(vague('twice as fast', {'2 customers'}))
        self.assertFalse(vague('half the time', {'2x speed'}))
        self.assertFalse(vague('ten times faster', {'10x'}))
        self.assertIn('unbacked', self.issues(text='five minutes', facts=['num:5 followers|https://example.org']))
        self.assertNotIn('unbacked', self.issues(text='In five minutes', sources=['num:5|https://example.org']))
        self.assertIn('unbacked', self.issues(image_text='In five minutes', sources=['https://example.org/5']))

        v = lint['_vcm']
        self.assertEqual(v.speed_value('six times faster'), '6')
        ld = lint['lint_mod']()
        lp = lint['_lp']
        bank, algo = lint['_bank_algo']()
        image = self.path / 'fixture.png'
        lint['_im'].write_png(image, 640, 640)
        source = 'https://example.org/study'
        for phrase, ref in [('saves 6.3 minutes','F36'), ('2,026 installs','F17'), ('saves five minutes','algo:reply')]:
            for field in ('facts', 'sources'):
                for attrs in [dict(text=self.d['text']+'\n'+phrase),
                              dict(format='graphic',image_path=str(image),image_text=phrase,alt='Study',source_line=source)]:
                    card = dict(self.d, **attrs)
                    card[field] = [ref]
                    self.assertIn('unbacked',' '.join(lint['check'](card, ld)))
        for phrase in v.UNKNOWN_RESULTS:
            for field in ('facts', 'sources'):
                refs = [f'num:{value}|{source}' for value in ('10x speed', '10x', '10', phrase)]
                for attrs in [dict(text=self.d['text']+'\n'+phrase),
                              dict(format='graphic',image_path=str(image),image_text=phrase,alt='Study',source_line=source)]:
                    card = dict(self.d, **attrs)
                    card[field] = refs
                    for errors in (lint['check'](card, ld), lint['check_legacy_saved'](card, ld),
                                   lp.check(card, bank, algo, ld)):
                        self.assertIn('unbacked', ' '.join(errors), phrase)
        for phrase, good, wrong in v.CLAIM_CASES:
            self.assertTrue(vague(phrase))
            self.assertFalse(vague(phrase, {good}))
            for value in wrong:
                self.assertTrue(vague(phrase, {value}))
            for field in ('facts', 'sources'):
                for visual in (False, True):
                    with self.subTest(phrase=phrase, field=field, visual=visual):
                        card = dict(self.d)
                        if visual:
                            card.update(format='graphic', image_path=str(image), alt='Study',
                                        image_text=phrase, source_line=source)
                        else:
                            card['text'] += '\n\nThe sample shows ' + phrase + '.'
                        for value in (None, good, *wrong):
                            card[field] = [f'num:{value}|{source}'] if value else []
                            issues = lint['check'](card, ld)
                            if value == good:
                                self.assertEqual(issues, [])
                            else:
                                self.assertIn('unbacked', ' '.join(issues), value)
                            for errors in (lint['check_legacy_saved'](card, ld),
                                           lp.check(card, bank, algo, ld)):
                                self.assertEqual('unbacked' in ' '.join(errors), value != good, errors)
        for phrase in ('saves 5 minutes', 'in five minutes'):
            text = self.d['text'] + '\n' + phrase
            self.assertFalse(vague(phrase, {'num:5 minutes'}))
            self.assertFalse(self.issues(text=text, facts=['num:5|' + source]))
            for ref in ('num:5 minutes', 'num:5 minutes|invalid', 'num:5 minutes|https:///',
                        'https://example.org/5', 'F99999', 'algo:five', 'num:5 minutes metadata|' + source):
                self.assertIn('unbacked', self.issues(text=text, facts=[ref]))
        mixed = self.d['text'] + '\nsaves 5 minutes and adds five new subscribers'
        self.assertIn('unbacked', self.issues(text=mixed, facts=['num:5 minutes|' + source]))
        self.assertFalse(self.issues(text=mixed, facts=['num:5 minutes|' + source],
                                     sources=['num:5 new subscribers|' + source]))
        self.assertIn('unbacked', self.issues(text=mixed, why='No source post, 5 minutes and 5 new subscribers'))
        self.assertEqual(lp.backed_numbers(['F01'], {'F01':'5 minutes | source: https://example.org/5'}, algo), set())
        for prose in ('one thing', 'first line', 'a second model', 'a user', 'one more step', 'office hours'):
            self.assertFalse(self.issues(text=self.d['text'] + '\n' + prose))

    def test_bank_delegation(self):
        script = ROOT / 'rules/writer/lint-posts.py'
        bank = ROOT / 'rules/reply-bot/numbers-bank.md'
        custom = self.path / 'bank.md'
        custom.write_text('- [F90] 5 minutes | source: https://example.org/10\n')
        file = self.path / 'draft.json'
        file.write_text(json.dumps([dict(self.d, text='Saves 5 minutes.', facts=['F90'])]))
        gate = self.path / 'receipts'

        def invoke(*args):
            result = subprocess.run([sys.executable, script, file, *args], cwd=self.path,
                                    text=True, capture_output=True, timeout=15)
            self.assertNotIn('Traceback', result.stderr)
            return result

        for opts in (['--bank', custom], [f'--bank={custom}']):
            self.assertNotIn('unbacked', invoke(*opts).stdout)
            for request in (['--gate-dir', gate], [f'--gate-dir={gate}'], ['--gate-a-only']):
                result = invoke(*opts, *request)
                self.assertEqual(result.returncode, 2)
                self.assertIn('canonical', result.stderr)
                self.assertFalse(gate.exists())
        for opts in (['--bank'], ['--bank='], ['--gate-dir'], ['--gate-dir='],
                     ['--bank', '--gate-a-only'], ['--bank', bank, f'--bank={bank}'],
                     ['--gate-dir', gate, f'--gate-dir={gate}'], ['--unknown'],
                     ['--gate-a-only', '--gate-a-only']):
            self.assertEqual(invoke(*opts).returncode, 2)
        self.assertFalse(gate.exists())
        self.assertFalse(list(self.path.rglob('*.gate_a.json')))
        self.assertIn('unbacked', invoke().stdout)
        file.write_text(json.dumps([self.d]))
        for opts in (['--bank', bank, f'--gate-dir={gate}'], [f'--bank={bank}', '--gate-dir', gate]):
            self.assertEqual(invoke(*opts, '--gate-a-only').returncode, 0)
            self.assertTrue((gate / 'D123.gate_a.json').exists())
            self.assertEqual(invoke(*opts).returncode, 1)

    def test_opener(self):
        self.assertFalse(self.issues())
        self.assertIn('OPENER_UNTESTED', self.issues(text='Missing'))
        self.assertNotIn('OPENER_UNTESTED', self.issues(text='“Aren’t  you?”',
            hooks_tested=['"Aren\'t you?"','x','y','z','w']))
        for text in ['How cooked is your project?', 'I’d quit.']:
            self.assertIn('banned frame', self.issues(text=text))
        for text in ['a 20x. b 0.7x.', 'My stats:']:
            self.assertIn('teaser', self.issues(text=text))
        for n in [0,4,31,51,True]:
            self.assertIn('hook', self.issues(hook=n))
        with self.assertRaises(ValueError):
            gh.template(dict(self.d, hook=4))
        self.assertTrue(gh.template(self.d).startswith('10. Stop'))
        self.assertIn('STALE_JUDGE', self.issues(blind_judge={'weakest_line':'old'}))
        self.assertIn('thread requires', self.issues(format='thread'))

    def test_identity(self):
        h = gh.draft_hash(self.d)
        self.assertEqual(h, gh.draft_hash(dict(self.d, text=self.d['text']+'\r\n')))
        image = self.path / 'test.png'
        image.write_bytes(b'old')
        card = dict(self.d, image_path=str(image))
        before = gh.draft_hash(card)
        image.write_bytes(b'new')
        self.assertNotEqual(before, gh.draft_hash(card))
        for k in gh.FIELDS:
            self.assertNotEqual(h, gh.draft_hash(dict(self.d, **{k:'changed'})))

    def test_interrupted_fact_edit(self):
        cos = cosctl.cos
        folder = self.path / 'state/gate'
        folder.mkdir(parents=True)
        db = folder.parent / 'drafts.json'
        d = dict(self.d, text=self.d['text']+'\n\nThe sample shows 5 minutes.',
                 facts=['num:5 minutes|https://example.org/first'])
        edit = self.path / 'edit.json'
        change = dict(facts=['num:5 minutes|https://example.org/second'])
        edit.write_text(json.dumps(change))
        db.write_text(json.dumps([d]))
        for card in (d, dict(d, **change)):
            self.assertEqual(lint['check'](card, lint['lint_mod']()), [])
        with patch.object(runner, 'live', side_effect=runner.mock):
            self.assertTrue(runner.run(d, folder))
        gh.verify(d, folder, marker=True)
        with patch.object(gh, 'FIELDS', tuple(k for k in gh.FIELDS if k != 'facts')):
            legacy = gh.receipt(d)
        with self.assertRaisesRegex(ValueError, 'stale'):
            gh.validate(d, 'a', legacy)
        with contextlib.ExitStack() as stack:
            for field, value in dict(DIR=self.path, DRAFTS=db, RDIR=self.path/'locks',
                                     DRAFTS_LOCK=self.path/'.lock').items():
                stack.enter_context(patch.object(cos, field, value))
            with patch.object(cosctl, '_invalidate_receipt', side_effect=OSError):
                self.assertEqual(cosctl.update_draft_cmd('D123', edit)[0], 1)
            saved, = json.loads(db.read_text())
            self.assertEqual(saved['facts'], change['facts'])
            self.assertEqual((folder/'D123.ok').read_text(), gh.draft_hash(d)+'\n')
            for stage in 'abc':
                with self.assertRaisesRegex(ValueError, 'stale'):
                    gh.verify(saved, folder, stages=stage)
            with patch.object(cos, '_deliver_draft') as send:
                self.assertEqual(cosctl.push_cmd('D123', approved_by_ali=True)[0], 1)
                send.assert_not_called()

    def test_offline_key_safety(self):
        path = self.path / 'test.key'
        with patch.dict(os.environ, COS_GATE_KEY_PATH=str(ROOT/'state/test.key')):
            with self.assertRaises(ValueError):
                gh.receipt(self.d)
        gh.receipt(self.d)
        path.chmod(0o644)
        with self.assertRaises(ValueError):
            gh.receipt(self.d)

    def test_diagnostic_retries_only_invalid_output(self):
        module = runpy.run_path(str(Path(__file__).with_name('run_eval.py')))
        rejected = runner.mock('b', runner.inputs(self.d, 'b'))
        rejected['checks']['RYAN_HOOK_MATCH']['status'] = 'FAIL'
        invalid = copy.deepcopy(rejected)
        invalid['checks']['RYAN_HOOK_MATCH']['evidence'] = 'absent'
        for answers in ([rejected], [invalid, rejected]):
            with patch.object(module['runner'], 'live', side_effect=answers) as read:
                result = module['diagnostic'](self.d, 'b')
                self.assertEqual(read.call_count, len(answers))
                self.assertEqual(result['failed_checks'], ['RYAN_HOOK_MATCH'])
                self.assertEqual(result['verdict'], 'FAIL')
                self.assertNotIn('signature', result)

    def test_isolation(self):
        self.assertEqual(set(runner.inputs(self.d,'c')), {'text','image_text'})
        editor = runner.inputs(self.d,'b')
        self.assertEqual(editor['template'], gh.template(self.d))
        self.assertNotIn('## Archive',editor['corrections'])
        self.assertNotIn('blind_judge',editor)
        self.assertTrue(runner.run(self.d, self.path, dry=True))
        self.assertFalse(list(self.path.glob("*.json")))

    def test_sequence(self):
        calls = []
        def reject(stage, data):
            calls.append(stage)
            result = runner.mock(stage, data)
            result['checks']['RYAN_HOOK_MATCH']['status'] = 'FAIL'
            return result
        with self.assertRaises(OSError):
            runner.review(self.d, self.path, reject)
        self.assertFalse(calls)
        self.assertFalse(runner.pipeline(self.d,self.path,reject))
        self.assertEqual(calls,['b'])
        self.assertFalse((self.path/'D123.gate_c.json').exists())
        self.assertFalse((self.path/'D123.ok').exists())

    def test_bad_reader(self):
        def stale(stage, data):
            return dict(runner.mock(stage, data), weakest_line="Old version.")
        self.assertFalse(runner.pipeline(self.d, self.path, stale))
        self.assertEqual(json.loads((self.path / "D123.gate_c.json").read_text())["verdict"], "FAIL")
        self.assertFalse((self.path / "D123.ok").exists())

    def test_self_certification(self):
        file = self.path / 'test.json'
        folder = self.path / 'receipts'
        d = dict(self.d, blind_judge={'score':20, 'weakest_line':self.d['text']},
                 gate_b={'verdict':'PASS'}, gate_c={'verdict':'PASS'})
        file.write_text(json.dumps({'items':[d]}))
        argv = [str(file), '--gate-dir', str(folder)]
        self.assertEqual(lint['main'](argv + ['--gate-a-only']), 0)
        self.assertEqual(lint['main'](argv), 1)
        self.assertFalse((folder/'D123.ok').exists())

    def test_quote_frame(self):
        url = 'https://x.com/foo/status/12345'
        d = dict(self.d, why='Quote of @FOO 12345 with context', quote_url=url,
                 sources=[' ' + url + ' '], source_excerpt='An opening line')
        del d['hook'], d['hooks_tested']
        self.assertTrue(runner.pipeline(d, self.path, runner.mock))
        gh.verify(d, self.path, allow_simulated=True)
        self.assertIsNone(gh.template(d))
        self.assertEqual(gh.status_identity('https://mobile.twitter.com/Foo/status/012345?s=1#x'),
                         ('foo', '012345'))
        with self.assertRaises(ValueError):
            gh.verify(dict(d, sources=[url, 'changed']), self.path, allow_simulated=True)
        for invalid in ('https://example.org', 'https://x.com/foo/status/123', 'https://x.com/foo',
                        'https://evilx.com/foo/status/12345', url + 'a', url + '٦', url + '1' * 21):
            self.assertFalse(gh.quote(dict(d, quote_url=invalid, sources=[invalid])))
        for why in ('Quote of @foo 123', 'Quote of @foo 123456', 'Quote of @bar 12345',
                    'Quote of @foo 12345abc', 'Quote of @foo 12345٦'):
            self.assertFalse(gh.quote(dict(d, why=why)))
            self.assertIn('Quote of', self.issues(why=why, quote_url=url, sources=[url]))
        for sources in ([], None, [url + '6'], ['https://example.org'], url, [url, None]):
            bad = dict(d, sources=sources, quote_sources=[url], source_excerpt=url)
            self.assertFalse(gh.quote(bad))
            self.assertIn('exact entry in sources', ' '.join(lint['schema_fails'](bad)))
        for fields in (dict(hook=None), dict(hook=10), dict(hooks_tested=self.d['hooks_tested'])):
            partial = dict(d, **fields)
            self.assertFalse(gh.quote(partial))
            self.assertTrue(lint['check'](partial, lint['lint_mod']()))
        self.assertFalse(self.issues(why=d['why'], quote_url=url, sources=[url]))
        self.assertFalse(self.issues(quote_url=None))
        self.assertIn('exact entry', self.issues(quote_url=url))
        ordinary = dict(d, why='No source post')
        self.assertFalse(gh.quote(ordinary))
        self.assertIn('needs a Ryan hook', ' '.join(lint['check'](ordinary, lint['lint_mod']())))
        for fmt in ('quote', 'quote-post'):
            self.assertTrue(gh.quote(dict(ordinary, format=fmt)))
        for hook in (4, 31):
            self.assertIn('banned', self.issues(hook=hook, why=d['why'], quote_url=url, sources=[url]))
        self.assertIn('requires quote_url', self.issues(why='Quote of @foo 12345'))
        self.assertTrue(cosctl._v2_format_problem(dict(d, format='quote', dashboard_format='text')))
        image = self.path / 'sheet.png'
        lint['_im'].write_png(image, 640, 640)
        graphic = dict(d, format='graphic', image_path=str(image), image_text='Study',
                       alt='Study', source_line=url)
        self.assertEqual(lint['check'](graphic, lint['lint_mod']()), [])

    def test_receipts(self):
        self.assertTrue(runner.pipeline(self.d,self.path,runner.mock))
        gh.verify(self.d,self.path,allow_simulated=True)
        with self.assertRaises(ValueError):
            gh.verify(self.d,self.path)
        self.assertEqual((self.path / 'test.key').stat().st_mode & 0o777, 0o600)
        file = self.path / 'card.json'
        file.write_text(json.dumps({'items': [self.d]}))
        folder = self.path / 'mock'
        self.assertTrue(runner.pipeline(self.d, folder, runner.mock))
        self.assertEqual(lint['main']([str(file), '--gate-dir', str(folder)]), 1)
        self.assertFalse((folder/'D123.ok').exists())
        for stage in 'bc':
            r = json.loads((self.path/f'D123.gate_{stage}.json').read_text())
            for key, value in [('verdict','FAIL'),('draft_hash','bad'),('checks',{}),
                               ('failed_checks',['x']), ('reviewer_model','writer')]:
                with self.assertRaises(ValueError):
                    gh.validate(self.d, stage, dict(r, **{key:value}), allow_simulated=True)
            for key in gh.CHECKS[stage]:
                for field, value in [('status','NA'),('status','FAIL'),('evidence','stale')]:
                    bad = copy.deepcopy(r)
                    bad['checks'][key][field] = value
                    with self.assertRaises(ValueError):
                        gh.validate(self.d, stage, bad, allow_simulated=True)
        with self.assertRaises(ValueError):
            gh.validate(self.d,'c',dict(r,weakest_line='stale'), allow_simulated=True)

    def test_cosctl_end_to_end(self):
        root = self.path
        (root/'state').mkdir()
        db = root/'state/drafts.json'
        db.write_text(json.dumps([self.d]))
        def offline(argv):
            return subprocess.run(argv, capture_output=True, text=True, cwd=ROOT)
        with patch.object(cosctl.cos,'DIR',root), patch.object(cosctl.cos,'DRAFTS',db), \
             patch.object(cosctl,'_idea_cli_lock',lambda _: contextlib.nullcontext()), \
             patch.object(cosctl, '_default_runner', offline), patch.object(runner,'live',side_effect=runner.mock) as review:
            rc, log = cosctl.gate_cmd('D123', runner=offline)
            self.assertEqual(rc, 0, log)
            self.assertIn("Manual review active", log)
            gh.verify(self.d, root/'state/gate', marker=True)
            sent = []
            self.assertIn('MANUAL_REVIEW_MODE', cosctl.cos.push_draft('D123'))
            self.assertEqual(cosctl.main(['push','D123']), 1)
            with patch.object(cosctl.cos, '_deliver_draft', return_value=cosctl.cos.Delivery.ACCEPTED) as send:
                self.assertEqual(cosctl.main(['push','D123','--approved-by-ali']), 0)
                send.assert_called_once_with('D123')
            rc, log = cosctl.push_cmd('D123',runner=offline, approved_by_ali=True,
                push=lambda card: sent.append(card) or cosctl.cos.Delivery.ACCEPTED)
            self.assertEqual(rc, 0, log)
            self.assertEqual(sent, ['D123'])
            self.assertEqual(review.call_count, 2)

    def test_chat_approval(self):
        cos = cosctl.cos
        (self.path/'state').mkdir()
        with patch.object(cos,'DIR',self.path), patch.object(cos,'_append'), patch.object(cos,'push_draft') as send:
            for msg in ['/push','/push D0','/push D01','/push D2 junk','/push D2\nD3','/push\nD2','"/push D2"']:
                cos.turn(msg)
            send.assert_not_called()
            cos.turn(' /PUSH\td3 ')
            send.assert_called_once_with('D3',approved_by_ali=True)
            self.assertEqual(cosctl._sanitize_push_outcome('D3','D3 pushed to the dashboard.')[0],1)

    def test_delivery_metadata(self):
        root = self.path
        folder = root / 'state/gate'
        folder.mkdir(parents=True)
        db = root / 'state/drafts.json'
        url = 'https://x.com/foo/status/12345'
        d = dict(self.d, quote_url=url, sources=[url], why='Quote of @foo 12345', replaces_idea_id=851)
        d['text'] += '\n\nCheck the café receipt.'
        db.write_text(json.dumps([d]))
        with patch.object(runner, 'live', side_effect=runner.mock):
            self.assertTrue(runner.run(d, folder))
        cos = cosctl.cos
        sends, result = [], {}
        def fake(argv, **kwargs):
            if 'cos-status' not in argv:
                raw = kwargs['input']
                self.assertIn('café'.encode(), raw)
                sends.append(raw)
                doc = json.loads(raw)
                item, = doc['items']
                self.assertRegex(item['id'], r'^vpscos-D123-[a-f0-9]{8}$')
                self.assertEqual((item['draft_id'], item['quote_url'], item['images'], item['replaces_idea_id']),
                                 ('D123', url, [], 851))
                result.update(version=1, area='ideas', bot='vps-cos', batch_id=doc['batch_id'], status='accepted',
                              reason='accepted', ext_id=item['id'], row_ref='851', file_sha=cos.hashlib.sha256(raw).hexdigest())
                return subprocess.CompletedProcess(argv,0,b'',b'')
            self.assertEqual(argv[-2:], [json.loads(sends[-1])['items'][0]['id'],cos.hashlib.sha256(sends[-1]).hexdigest()])
            if isinstance(response,Exception):
                raise response
            return subprocess.CompletedProcess(argv,exit_code,json.dumps(dict(result,**response)).encode()
                                               if isinstance(response,dict) else response,b'')
        with contextlib.ExitStack() as stack:
            for field, value in dict(DIR=root, DRAFTS=db, RDIR=root/'locks', DRAFTS_LOCK=root/'.lock').items():
                stack.enter_context(patch.object(cos, field, value))
            stack.enter_context(patch.object(cos.subprocess, 'run', side_effect=fake))
            claim = cos.RDIR/'claims/idea-851.json'
            cos.jsave(claim,dict(state='open',token='original'))
            response, exit_code = b'', 0
            self.assertIs(cos._deliver_draft('D123'),cos.Delivery.PENDING)
            self.assertEqual(cos.reservation(d).stat().st_mode & 0o777,0o600)
            # A pre-upgrade reservation cannot be reconciled or replaced using a new hash.
            path = cos.reservation(d)
            original = path.read_bytes()
            attempt = json.loads(original)
            with patch.object(gh, 'FIELDS', tuple(k for k in gh.FIELDS if k != 'facts')):
                attempt['reviewed'] = gh.draft_hash(d)
            del attempt['checksum']
            attempt['checksum'] = cos._checksum(attempt)
            path.write_text(json.dumps(attempt))
            reserved = path.read_bytes()
            with patch.object(cos, '_lookup') as lookup:
                self.assertEqual(cosctl.delivery_status_cmd('D123')[0], 1)
                self.assertEqual(cosctl.push_cmd('D123', approved_by_ali=True)[0], 1)
                lookup.assert_not_called()
            self.assertEqual(path.read_bytes(), reserved)
            self.assertEqual(len(sends), 1)
            path.write_bytes(original)
            change = root/'edit'
            change.write_text(json.dumps({'text':'late edit'}))
            self.assertEqual(cosctl.update_draft_cmd('D123',change)[0],1)
            for response in [b'',b'bad',b'{}{}',subprocess.TimeoutExpired('lookup',1),dict(status='pending'),
                             dict(status='duplicate'),dict(row_ref='0851'),dict(row_ref='9'),dict(extra=True),
                             *[{k:'wrong'} for k in ('ext_id','file_sha','area','bot','batch_id')]]:
                self.assertNotEqual(cosctl.push_cmd('D123',approved_by_ali=True)[0],0)
                self.assertFalse(json.loads(db.read_text())[0].get('pushed'))
            response, exit_code = {}, 1
            self.assertEqual(cosctl.delivery_status_cmd('D123')[0],3)
            exit_code = 0
            response = dict(status='rejected',row_ref=None,reason='active_queue')
            self.assertEqual(cosctl.delivery_status_cmd('D123')[0],1)
            self.assertFalse(cos.reservation(d).exists())
            self.assertEqual(cos.idea_claim(851)['state'],'open')
            response = b''
            self.assertIs(cos._deliver_draft('D123'),cos.Delivery.PENDING)
            response = {}
            cos.jsave(claim,dict(state='open',token='new'))
            self.assertEqual(cosctl.delivery_status_cmd('D123')[0],1)
            self.assertEqual(cos.idea_claim(851)['token'],'new')
            cos.jsave(claim,dict(state='open',token='original'))
            with patch.object(cos,'_claim_close',side_effect=OSError):
                self.assertEqual(cosctl.delivery_status_cmd('D123')[0],3)
            self.assertEqual(json.loads(db.read_text())[0]['accepted_ext_id'],result['ext_id'])
            self.assertEqual(cosctl.delivery_status_cmd('D123')[0],0)
            self.assertEqual(cos.idea_claim(851)['state'],'replaced_manually')
            self.assertEqual(len(sends),2)
            self.assertFalse(cos.reservation(d).exists())

    def test_reserved_media_and_recovery(self):
        cos = cosctl.cos
        root = self.path
        gate = root/'state/gate'
        gate.mkdir(parents=True)
        db = root/'state/drafts.json'
        image = root/'proof.png'
        image.write_bytes(b'local proof')
        d = dict(self.d, image_path=str(image), format='graphic')
        db.write_text(json.dumps([d]))
        for stage in 'abc':
            fields = {} if stage == 'a' else dict(reviewer_model=gh.MODEL, failed_checks=[],
                                                  **runner.mock(stage, runner.inputs(d,stage)))
            (gate/f'D123.gate_{stage}.json').write_text(json.dumps(gh.receipt(d,stage,**fields)))
        (gate/'D123.ok').write_text(gh.draft_hash(d)+'\n')
        media = 'a'*32+'.png'
        actions = []
        proof = {}
        def fake(argv, **kwargs):
            if 'cos-status' in argv:
                if not confirmed:
                    raise subprocess.TimeoutExpired('status',1)
                return subprocess.CompletedProcess(argv,0,json.dumps(proof).encode(),b'')
            if '--forced' not in argv:
                return subprocess.CompletedProcess(argv,0,'OK','')
            actions.append(kwargs['env']['SSH_ORIGINAL_COMMAND'])
            raw = kwargs['input']
            if actions[-1] == 'media':
                self.assertEqual(raw,b'local proof')
                return subprocess.CompletedProcess(argv,0,media.encode(),b'')
            doc = json.loads(raw)
            item, = doc['items']
            self.assertEqual(item['images'],[media])
            proof.update(version=1, area='ideas', bot='vps-cos', batch_id=doc['batch_id'], status='accepted',
                         reason='accepted', ext_id=item['id'], row_ref='101', file_sha=cos.hashlib.sha256(raw).hexdigest())
            raise subprocess.TimeoutExpired('drop',1)
        with contextlib.ExitStack() as stack:
            for field, value in dict(DIR=root, DRAFTS=db, RDIR=root/'locks', DRAFTS_LOCK=root/'.lock').items():
                stack.enter_context(patch.object(cos, field, value))
            stack.enter_context(patch.object(cos.subprocess, 'run', side_effect=fake))
            confirmed = False
            self.assertIs(cos._deliver_draft('D123'),cos.Delivery.PENDING)
            self.assertEqual(cosctl.push_cmd('D123',approved_by_ali=True)[0],3)
            path = cos.reservation(d)
            raw = path.read_bytes()
            path.write_bytes(b'{')
            self.assertEqual(cosctl.delivery_status_cmd('D123')[0],1)
            path.write_bytes(raw)
            db.write_text(json.dumps([dict(d,pillar='changed')]))
            self.assertEqual(cosctl.delivery_status_cmd('D123')[0],1)
            db.write_text(json.dumps([d]))
            confirmed = True
            self.assertEqual(cosctl.delivery_status_cmd('D123')[0],0)
            self.assertEqual(json.loads(db.read_text())[0]['media'],media)
            self.assertEqual(actions,['media','drop'])
            db.write_text(json.dumps([d]))
            def lost_media(argv, **kwargs):
                if '--forced' in argv:
                    actions.append(kwargs['env']['SSH_ORIGINAL_COMMAND'])
                    raise subprocess.TimeoutExpired('media',1)
                return subprocess.CompletedProcess(argv,0,'OK','')
            cos.subprocess.run.side_effect = lost_media
            self.assertEqual(cosctl._dispatch('D123',d)[0],3)
            self.assertEqual(cosctl.push_cmd('D123',approved_by_ali=True)[0],3)
            self.assertEqual(actions,['media','drop','media'])
            self.assertTrue(path.exists())

    def test_all_modes_recheck(self):
        root = self.path
        folder = root / 'state/gate'
        folder.mkdir(parents=True)
        db = root / 'state/drafts.json'
        for mode, fields in [('post', {}), ('legacy', {'why':'Repurpose of @foo 123'}), ('v2', {'idea_version':2})]:
            d = dict(id='D123', text='An untested opener.', hook=10, format='text', **fields)
            self.assertEqual(cosctl.draft_mode(d), mode)
            db.write_text(json.dumps([d]))
            for stage in 'abc':
                payload = {} if stage == 'a' else dict(reviewer_model=gh.MODEL, failed_checks=[], **runner.mock(stage, runner.inputs(d, stage)))
                (folder / f'D123.gate_{stage}.json').write_text(json.dumps(gh.receipt(d, stage, **payload)))
            (folder/'D123.ok').write_text(gh.draft_hash(d) + '\n')
            def offline(argv):
                return subprocess.run(argv, capture_output=True, text=True, cwd=ROOT)
            with patch.object(cosctl.cos, 'DIR', root), patch.object(cosctl.cos, 'DRAFTS', db), patch.object(
                    cosctl, '_idea_cli_lock', lambda _: contextlib.nullcontext()):
                rc, log = cosctl.push_cmd('D123', runner=offline, approved_by_ali=True, push=lambda _: self.fail())
                self.assertEqual(rc, 1)
                self.assertIn('OPENER_UNTESTED', log)
                self.assertFalse((folder/'D123.ok').exists())

    def test_push_boundary(self):
        root = self.path
        (root/'state').mkdir()
        db = root/'state/drafts.json'
        db.write_text(json.dumps([self.d]))
        with patch.object(cosctl.cos,'DIR',root), patch.object(cosctl.cos,'DRAFTS',db), \
             patch.object(cosctl,'_idea_cli_lock',lambda _: contextlib.nullcontext()):
            folder = root/'state/gate'
            self.assertTrue(runner.pipeline(self.d,folder,runner.mock))
            marker = folder/'D123.ok'
            marker.write_text(gh.draft_hash(self.d) + '\n')
            with patch.object(cosctl.cos, '_deliver_draft') as send:
                self.assertIn('Refused', cosctl.cos.push_draft('D123', approved_by_ali=True))
                send.assert_not_called()
            with patch.object(runner,'live',side_effect=runner.mock):
                self.assertTrue(runner.run(self.d,folder))
            gh.verify(self.d,folder,marker=True)
            saved = {p:p.read_bytes() for p in folder.iterdir()}
            for stage in 'abc':
                path = folder / f'D123.gate_{stage}.json'
                r = json.loads(saved[path])
                self.assertFalse(r['simulated'])
                self.assertEqual(r['execution_mode'], 'live')
                with self.assertRaises(ValueError):
                    gh.validate(dict(self.d, id='D124'), stage, r)
                with self.assertRaises(ValueError):
                    gh.validate(dict(self.d, sources=['new']), stage, r)
                with self.assertRaises(ValueError):
                    gh.validate(self.d, stage, dict(r, timestamp='forged'))
                del r['signature']
                path.write_text(json.dumps(r))
                with self.assertRaises(ValueError):
                    gh.verify(self.d,folder)
                with patch.object(cosctl.cos, '_deliver_draft') as send:
                    self.assertIn('Refused', cosctl.cos.push_draft('D123', approved_by_ali=True))
                    send.assert_not_called()
                for p, data in saved.items():
                    p.write_bytes(data)
            for missing in saved:
                for p, data in saved.items():
                    p.write_bytes(data)
                missing.unlink()
                with self.subTest(missing=missing):
                    self.assertNotEqual(0, cosctl.push_cmd('D123',approved_by_ali=True,push=lambda _: self.fail())[0])
            for p, data in saved.items():
                p.write_bytes(data)
            db.write_text(json.dumps([dict(self.d, image_text='edited')]))
            self.assertNotEqual(0, cosctl.push_cmd('D123',approved_by_ali=True,push=lambda _: self.fail())[0])
            self.assertFalse(list(folder.iterdir()))


if __name__ == '__main__':
    unittest.main()
