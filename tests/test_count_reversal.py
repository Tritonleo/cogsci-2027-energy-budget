import csv
from collections import Counter
import unittest
from test_goal_switch import oracle
from count_reversal import FILE,PLAN,OUT,DIR,old,verify_material
from summarize import read_jsonl

class CountReversal(unittest.TestCase):
    def test_frozen_counterfactuals(self):
        verify_material()
        base={r['id']:r for r in read_jsonl(old.FILE)}
        added=read_jsonl(FILE)
        self.assertEqual(len(added),32)
        self.assertEqual(Counter(x['rule'] for x in added),{0:16,1:16})
        self.assertEqual(Counter(x['board'] for x in added),{j:4 for j in range(1,9)})
        for x in added:
            orig=base[x['anchor']]
            self.assertNotEqual(oracle(x),oracle(orig))
            self.assertEqual(oracle(x),x['gold'])
            self.assertEqual(orig['seed'],x['seed'])
            a=orig['prompt'].splitlines()
            b=x['prompt'].splitlines()
            self.assertEqual(a[:2]+a[-1:],b[:2]+b[-1:])
            self.assertEqual(a[2][1:],b[3][1:])
            self.assertEqual(a[3][1:],b[2][1:])
            self.assertEqual(a[2][0]+a[3][0],b[2][0]+b[3][0])
