"""Exercise the actual Pi boundary without contacting a reviewer."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import cosctl
import run_eval

runner = cosctl.post_gate


class Verbatim(unittest.TestCase):
    def setUp(self):
        self.card = dict(id='D1', text='First line.\n\nLast line.', image_text='Sheet\nNo period',
                         hook=10, facts=['private fact'], sources=['private URL'], source_excerpt='private source')

    def answer(self, stage):
        result = dict(checks={name: dict(status='PASS', evidence_id='T1', reason='Opening')
                              for name in runner.gh.CHECKS[stage]})
        if stage == 'c':
            result['weakest_line_id'] = 'T3'
        return result

    def pi(self, response):
        return subprocess.CompletedProcess([], 0, stdout=json.dumps(response))

    def test_public_inputs_and_receipts(self):
        for stage in 'bc':
            data = runner.inputs(self.card, stage)
            response = self.answer(stage)
            key = 'PUBLIC_SAFE' if stage == 'b' else 'COLD_READ_CLARITY'
            response['checks'][key].update(evidence_id='I2', reason='Sheet ending')
            with patch.object(runner.shutil, 'which', return_value='/mock/pi'), patch.object(
                    runner.subprocess, 'run', return_value=self.pi(response)) as call:
                answer = runner.live(stage, data)
            payload = call.call_args.kwargs['input']
            raw, index = payload.split('\nPublic line index (same copy):\n')
            self.assertEqual(json.loads(raw), data)
            self.assertEqual(json.loads(index), {'T1': 'First line.', 'T3': 'Last line.',
                                                  'I1': 'Sheet', 'I2': 'No period'})
            self.assertEqual('private' in payload, stage == 'b')
            if stage == 'c':
                self.assertEqual(set(data), {'text', 'image_text'})
                self.assertEqual(answer['weakest_line'], 'Last line.')
            self.assertEqual(answer['checks'][key]['evidence'], 'No period')
            receipt = runner.gh.receipt(self.card, stage, simulated=True, reviewer_model=runner.gh.MODEL,
                                        failed_checks=[], **answer)
            runner.gh.validate(self.card, stage, receipt, allow_simulated=True)
            receipt['checks'][key]['evidence'] += '.'
            with self.assertRaises(ValueError):
                runner.gh.validate(self.card, stage, receipt, allow_simulated=True)

    def test_bad_selections(self):
        data = runner.inputs(self.card, 'c')
        for ref in (None, True, 1, [], ['T1'], {}, 'T2', 'I3', 'I02', 'T1 I1', ' T1', 'T1.',
                    'No period.', 'No period', 'private source', 'T１'):
            for field in ('weakest_line_id', 'evidence_id'):
                answer = self.answer('c')
                row = answer['checks']['COLD_READ_CLARITY']
                row['status'] = 'FAIL'
                (row if field == 'evidence_id' else answer)[field] = ref
                with self.subTest(field=field, ref=ref), self.assertRaises(runner.InvalidSelection):
                    runner.resolve('c', data, json.dumps(answer))
        raw = json.dumps(self.answer('c'))
        for malformed in (raw.replace('"evidence_id":', '"evidence_id":"I1","evidence_id":', 1),
                          raw.replace('"evidence_id":', '"evidence":"No period.","evidence_id":', 1),
                          raw.replace('"weakest_line_id":', '"weakest_line":"Invented","weakest_line_id":'),
                          raw.replace('"evidence_id": "T1", ', '', 1),
                          raw.replace('"checks":', '"verdict":"FAIL","checks":')):
            with self.assertRaises(runner.InvalidSelection):
                runner.resolve('c', data, malformed)

    def test_diagnostic_failure_and_retry_limit(self):
        response = self.answer('c')
        response['checks']['NATURAL_HUMAN_TONE'].update(status='FAIL', evidence_id='I2', reason='Hype')
        invalid = self.pi(dict(response, weakest_line_id='I3'))
        with patch.object(runner.shutil, 'which', return_value='/mock/pi'), patch.object(
                runner.subprocess, 'run', side_effect=[invalid, self.pi(response)]) as call:
            result = run_eval.diagnostic(self.card, 'c')
            self.assertEqual(call.call_count, 2)
            self.assertEqual(result['verdict'], 'FAIL')
            self.assertEqual(result['failed_checks'], ['NATURAL_HUMAN_TONE'])
            self.assertEqual(result['checks']['NATURAL_HUMAN_TONE']['evidence'], 'No period')
            run_eval.validate_read(self.card, 'c', result)
        with patch.object(runner.shutil, 'which', return_value='/mock/pi'), patch.object(
                runner.subprocess, 'run', return_value=invalid) as call:
            with self.assertRaises(runner.InvalidSelection):
                run_eval.diagnostic(self.card, 'c')
            self.assertEqual(call.call_count, 2)

    def test_quote_frame(self):
        url = 'https://x.com/foo/status/12345'
        quote = dict(self.card, why='Quote of @foo 12345', quote_url=url, sources=[url])
        del quote['hook']
        data = runner.inputs(quote, 'b')
        answer = self.answer('b')
        hook = answer['checks']['RYAN_HOOK_MATCH']
        hook.update(status='NA', evidence_id=None, reason='The quote supplies the opening.')
        resolved = runner.resolve('b', data, json.dumps(answer))
        self.assertEqual(resolved['checks']['RYAN_HOOK_MATCH']['evidence'], hook['reason'])
        with self.assertRaises(runner.InvalidSelection):
            runner.resolve('b', runner.inputs(self.card, 'b'), json.dumps(answer))
        hook.update(status='FAIL', evidence_id='T1', reason='Missing frame')
        failed = runner.resolve('b', data, json.dumps(answer))
        self.assertEqual(failed['checks']['RYAN_HOOK_MATCH']['status'], 'FAIL')
        self.assertEqual(failed['checks']['RYAN_HOOK_MATCH']['evidence'], 'First line.')
        answer['checks']['PUBLIC_SAFE'].update(status='NA', evidence_id=None)
        with self.assertRaises(runner.InvalidSelection):
            runner.resolve('b', data, json.dumps(answer))
