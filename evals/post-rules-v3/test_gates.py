import contextlib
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
                if case["expected"] == "PASS":
                    self.assertFalse(issues)
                elif d["id"] in {"D18", "D20"}:
                    self.assertIn("needs a Ryan hook", issues)
                else:
                    self.assertIn(case["expected_codes"][0], issues)

    def test_claims(self):
        for phrase in ['in five minutes','ten minutes','two hours','three days','took a week',
                       'thirty seconds','hundred','thousand','five followers','twenty-one sales']:
            self.assertTrue(vague(phrase), phrase)
        for phrase in ['one thing','first line','a second model','a user']:
            self.assertFalse(vague(phrase), phrase)
        self.assertFalse(vague('in five minutes', {'5'}))
        self.assertTrue(vague('five minutes', {'50'}))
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
        for n in [0,31,51,True]:
            self.assertIn('hook', self.issues(hook=n))
        self.assertTrue(gh.template(self.d).startswith('10. Stop'))
        self.assertIn('STALE_JUDGE', self.issues(blind_judge={'weakest_line':'old'}))
        self.assertIn('thread requires', self.issues(format='thread'))

    def test_identity(self):
        h = gh.draft_hash(self.d)
        self.assertEqual(h, gh.draft_hash(dict(self.d, text=self.d['text']+'\r\n')))
        for k in gh.FIELDS:
            self.assertNotEqual(h, gh.draft_hash(dict(self.d, **{k:'changed'})))

    def test_isolation(self):
        self.assertEqual(set(runner.inputs(self.d,'c')), {'text','image_text'})
        editor = runner.inputs(self.d,'b')
        self.assertEqual(editor['template'], gh.template(self.d))
        self.assertNotIn('## Archive',editor['corrections'])
        self.assertNotIn('blind_judge',editor)
        self.assertTrue(runner.run(self.d, self.path, dry=True))
        self.assertFalse(list(self.path.iterdir()))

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
        d = dict(self.d, why="Quote of @foo 123", quote_url="https://x.com/foo/status/123")
        del d["hook"], d["hooks_tested"]
        self.assertTrue(runner.pipeline(d,self.path,runner.mock))
        gh.verify(d,self.path,marker=True)
        self.assertIn("requires quote_url",self.issues(why="Quote of @foo 123"))

    def test_receipts(self):
        self.assertTrue(runner.pipeline(self.d,self.path,runner.mock))
        gh.verify(self.d,self.path,marker=True)
        for stage in 'bc':
            r = json.loads((self.path/f'D123.gate_{stage}.json').read_text())
            for key, value in [('verdict','FAIL'),('draft_hash','bad'),('checks',{}),
                               ('failed_checks',['x']), ('reviewer_model','writer')]:
                with self.assertRaises(ValueError):
                    gh.validate(self.d, stage, dict(r, **{key:value}))
            for key in gh.CHECKS[stage]:
                for field, value in [('status','NA'),('status','FAIL'),('evidence','stale')]:
                    bad = copy.deepcopy(r)
                    bad['checks'][key][field] = value
                    with self.assertRaises(ValueError):
                        gh.validate(self.d, stage, bad)
        with self.assertRaises(ValueError):
            gh.validate(self.d,'c',dict(r,weakest_line='stale'))

    def test_cosctl_end_to_end(self):
        root = self.path
        (root/'state').mkdir()
        db = root/'state/drafts.json'
        db.write_text(json.dumps([self.d]))
        def offline(argv):
            return subprocess.run(argv, capture_output=True, text=True, cwd=ROOT)
        real_review = runner.review
        def fake(d, folder):
            return real_review(d, folder, runner.mock)
        with patch.object(cosctl.cos,'DIR',root), patch.object(cosctl.cos,'DRAFTS',db), \
             patch.object(cosctl,'_idea_cli_lock',lambda _: contextlib.nullcontext()), \
             patch.object(runner,'review',side_effect=fake) as review:
            rc, log = cosctl.gate_cmd('D123', runner=offline)
            self.assertEqual(rc, 0, log)
            self.assertIn("Manual review active", log)
            gh.verify(self.d, root/'state/gate', marker=True)
            sent = []
            rc, log = cosctl.push_cmd('D123',runner=offline,
                push=lambda card: sent.append(card) or "D123 pushed to the dashboard (Ideas).")
            self.assertEqual(rc, 0, log)
            self.assertEqual(sent, ['D123'])
            self.assertEqual(review.call_count, 1)

    def test_push_boundary(self):
        root = self.path
        (root/'state').mkdir()
        db = root/'state/drafts.json'
        db.write_text(json.dumps([self.d]))
        with patch.object(cosctl.cos,'DIR',root), patch.object(cosctl.cos,'DRAFTS',db), \
             patch.object(cosctl,'_idea_cli_lock',lambda _: contextlib.nullcontext()):
            folder = root/'state/gate'
            self.assertTrue(runner.pipeline(self.d,folder,runner.mock))
            saved = {p:p.read_bytes() for p in folder.iterdir()}
            for missing in saved:
                for p, data in saved.items():
                    p.write_bytes(data)
                missing.unlink()
                with self.subTest(missing=missing):
                    self.assertNotEqual(0, cosctl.push_cmd('D123',push=lambda _: self.fail())[0])
            self.assertTrue(runner.pipeline(self.d,folder,runner.mock))
            db.write_text(json.dumps([dict(self.d, image_text='edited')]))
            self.assertNotEqual(0, cosctl.push_cmd('D123',push=lambda _: self.fail())[0])
            self.assertFalse(list(folder.iterdir()))


if __name__ == '__main__':
    unittest.main()
