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

    def test_regression_reasons(self):
        cases = json.loads(Path(__file__).with_name('cases.json').read_text())
        for case in cases:
            d = case["draft"]
            issues = " ".join(lint["check"](d, lint["lint_mod"]()))
            with self.subTest(card=d["id"]):
                if case.get("expected_gate") != "a":
                    self.assertFalse(issues)
                else:
                    for code in case["expected_codes"]:
                        if code not in gh.CHECKS['b']:
                            self.assertIn(code, issues)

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
        d = dict(self.d, why="Quote of @foo 123", quote_url="https://x.com/foo/status/12345")
        del d["hook"], d["hooks_tested"]
        self.assertTrue(runner.pipeline(d,self.path,runner.mock))
        gh.verify(d,self.path,allow_simulated=True)
        for url in ('https://example.org', 'https://x.com/foo/status/123', 'https://x.com/foo'):
            self.assertFalse(gh.quote(dict(d, quote_url=url)))
        ordinary = dict(d, why="No source post")
        self.assertFalse(gh.quote(ordinary))
        self.assertIn('needs a Ryan hook', ' '.join(lint['check'](ordinary, lint['lint_mod']())))
        self.assertTrue(gh.quote(dict(ordinary, format="quote-post")))
        self.assertIn("requires quote_url",self.issues(why="Quote of @foo 123"))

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
            with patch.object(cosctl.cos, '_deliver_draft', return_value='D123 pushed to the dashboard (Ideas).') as send:
                self.assertEqual(cosctl.main(['push','D123','--approved-by-ali']), 0)
                send.assert_called_once_with('D123')
            rc, log = cosctl.push_cmd('D123',runner=offline, approved_by_ali=True,
                push=lambda card: sent.append(card) or "D123 pushed to the dashboard (Ideas).")
            self.assertEqual(rc, 0, log)
            self.assertEqual(sent, ['D123'])
            self.assertEqual(review.call_count, 2)

    def test_delivery_metadata(self):
        root = self.path
        folder = root / 'state/gate'
        folder.mkdir(parents=True)
        db = root / 'state/drafts.json'
        url = 'https://x.com/foo/status/12345'
        d = dict(self.d, quote_url=url, why='Quote of @foo 12345', replaces_idea_id=851)
        db.write_text(json.dumps([d]))
        with patch.object(runner, 'live', side_effect=runner.mock):
            self.assertTrue(runner.run(d, folder))
        cos = cosctl.cos
        with contextlib.ExitStack() as stack:
            for field, value in dict(DIR=root, DRAFTS=db, RDIR=root/'locks').items():
                stack.enter_context(patch.object(cos, field, value))
            stack.enter_context(patch.object(cos, 'claim_problem', return_value=None))
            stack.enter_context(patch.object(cos, '_claim_close'))
            stack.enter_context(patch.object(cos, '_mark_pushed'))
            send = stack.enter_context(patch.object(cos.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, 'ok')))
            self.assertIn('pushed to the dashboard', cos._push_draft_locked('D123'))
            item, = json.loads(send.call_args.kwargs['input'])['items']
            self.assertRegex(item['id'], r'^vpscos-D123-[a-f0-9]{8}$')
            self.assertEqual((item['draft_id'], item['quote_url'], item['replaces_idea_id']), ('D123', url, 851))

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
