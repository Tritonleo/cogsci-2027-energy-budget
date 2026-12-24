"""Artificial test cases, never contacts a service."""
import unittest,json,tempfile
from pathlib import Path
from collections import Counter
from protocol import verify,wire,BUDGET
from score_exact import scores
from report import analyse

class TestQ3A(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=verify()
    def test_balance(self):
        self.assertEqual(len(self.plan),288)
        self.assertEqual({q['phase'] for q in self.plan},{'A'})
        for b in range(1,7):
            chunk=[q for q in self.plan if q['block']==b]
            self.assertEqual(Counter(q['version'] for q in chunk),dict.fromkeys(range(1,7),8))
            self.assertEqual(len({(q['group'],q['source']) for q in chunk}),48)
    def test_budget_and_route(self):
        self.assertEqual(BUDGET,1_000_000)
        self.assertEqual(wire.LIMIT,BUDGET)
        u={'prompt_tokens':4096,'completion_tokens':16384,'cost':.000000038*4096+.00000013*16384}
        self.assertLess(wire.settle('Q',{'usage':u}),wire.HOLD['Q'])
        self.assertFalse(wire.allowed('DS','2026-12-23T23:43:00+08:00'))
        self.assertFalse(wire.allowed('Q','2026-12-24T01:42:00+08:00'))
    def test_perfect(self):
        a={q['ticket']:q['correct'] for q in self.plan}
        x=scores(a)
        self.assertTrue(x['gate'])
        self.assertFalse(x['conversion_signal'])
        self.assertAlmostEqual(x['estimates']['all_direct_minus_code']['mean_bounds'][0],0.)
    def test_constant_word(self):
        a={q['ticket']:q['correct'] if q['kind']=='direct' else '乙' for q in self.plan}
        x=scores(a)
        self.assertTrue(x['conversion_signal'])
        self.assertAlmostEqual(x['estimates']['all_yi_minus_jia']['mean_bounds'][0],1.)
        self.assertAlmostEqual(x['estimates']['all_second_minus_first']['mean_bounds'][0],0.)
    def test_second_position(self):
        a={q['ticket']:q['correct'] if q['kind']=='direct' else ('甲' if q['first']=='乙' else '乙') for q in self.plan}
        x=scores(a)
        self.assertAlmostEqual(x['estimates']['all_second_minus_first']['mean_bounds'][0],1.)
        self.assertAlmostEqual(x['estimates']['all_yi_minus_jia']['mean_bounds'][0],0.)
    def test_gate(self):
        a={q['ticket']:q['correct'] for q in self.plan}
        for i,q in enumerate([q for q in self.plan if q['source']=='random' and q['kind']=='direct' and q['first']=='能'][:3]):
            a[q['ticket']]='format'
            if i>=1:self.assertEqual(scores(a)['gate'],i==1)
    def test_crosscheck(self):
        a={q['ticket']:'length' if i%9==1 else q['correct'] for i,q in enumerate(self.plan)}
        with tempfile.TemporaryDirectory() as d:
            analyse(a,Path(d))
            self.assertEqual(json.loads((Path(d)/'audit.json').read_text())['group_bounds'],384)
if __name__=='__main__':unittest.main()
