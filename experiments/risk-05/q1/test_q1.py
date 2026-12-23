"""Smoke and invariant tests using artificial letters only."""
from collections import Counter
from pathlib import Path
import tempfile
import unittest
from audit import crosscheck
from protocol import verify, wire, BUDGET
from score_q1 import scores
from report import generate


class TestPilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=verify()

    def test_blocks(self):
        for i in range(0,1024,64):
            chunk=self.plan[i:i+64]
            conditions={(q['story'],q['wording'],q['role'],q['cell'],q['history']) for q in chunk}
            self.assertEqual(len(conditions),64)
            self.assertEqual(set(Counter(q['group'] for q in chunk).values()),{4})

    def test_max_price(self):
        self.assertEqual(BUDGET,5_000_000)
        self.assertEqual(wire.LIMIT,BUDGET)
        u={'prompt_tokens':4096,'completion_tokens':16384,'cost':.000000038*4096+.00000013*16384}
        self.assertLess(wire.settle('Q',{'usage':u}),wire.HOLD['Q'])
        self.assertFalse(wire.allowed('DS','2026-12-23T23:00:00+08:00'))
        self.assertFalse(wire.allowed('Q','2026-12-24T00:30:00+08:00'))

    def test_all_mean_no_gap(self):
        x=scores({q['ticket']:q['mean'] for q in self.plan})
        self.assertFalse(x['all_forms'])
        self.assertEqual(x['intervals']['overall']['D_minus_P_conflict']['mean_bounds'],[0.,0.])

    def test_history_predicted_mean_selected(self):
        def match(q):
            if q['role']=='D':
                return q['mean']
            if q['history']=='H':
                return q['spread']
            return '甲' if q['spread']=='乙' else '乙'
        x=scores({q['ticket']:match(q) for q in self.plan})
        self.assertTrue(x['all_forms'])
        for f in ['00','01','10','11']:
            self.assertEqual(x['intervals'][f]['D_minus_P_conflict']['mean_bounds'],[1.,1.])
            self.assertEqual(x['intervals'][f]['P_W']['mean_bounds'],[1.,1.])
            self.assertEqual(x['intervals'][f]['T2']['mean_bounds'],[0.,0.])

    def test_incomplete_artificial(self):
        y={q['ticket']:('甲','甲','乙','format','乙','乙','甲')[i%7] for i,q in enumerate(self.plan)}
        self.assertEqual(crosscheck(y,scores(y))['intervals'],77)
        with tempfile.TemporaryDirectory() as d:
            generate(y,Path(d))
            self.assertIn('"eligible": false',(Path(d)/'scores.json').read_text())
            self.assertTrue((Path(d)/'Q1.html').is_file())


if __name__=='__main__':
    unittest.main()
