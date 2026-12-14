import json
import unittest
from audit_pretest import recount
from check import key
from design import ROOT,parse
from pretest import config
from power import RUNS
from summarize import read_jsonl

class TestCandidatePretests(unittest.TestCase):
    def test_frozen_materials(self):
        rows=read_jsonl(ROOT/'results/design-v1.3/pilot.jsonl')
        for sigma,cost in [(20,10),(30,5)]:
            for cond in ('N','C'):
                window=[r for r in rows if r['kind']=='choice' and r['sigma']==sigma
                        and r['condition']==cond and -cost<r['s']<0]
                self.assertEqual(len(window),12)
                self.assertEqual(len({(r['template'],r['variable_first'],r['variable_label']) for r in window}),12)
        for r in rows:
            for text in ['甲','乙','能','不能','不能。','甲乙','']:
                audit=recount(r['prompt'],text)
                status,choice=parse(r,text)
                self.assertEqual(audit['valid'],status=='valid')
                self.assertEqual(audit['gold'],key(r))
                self.assertEqual(audit['hit'],key(r)==choice)

    def test_candidate_settings(self):
        for size in RUNS:
            plan,cfg=config(size)
            self.assertEqual(cfg['sampling'],json.loads((ROOT/'config/technical.json').read_text())['sampling'])
            self.assertIn(size,cfg['model'])
            self.assertIn('Q4_K_M',cfg['model'])
            self.assertEqual(cfg['parallel'],int(cfg['server_args'][1]))
            self.assertEqual(len(cfg['weights']['files']),2 if size=='7B' else 1)
            self.assertEqual(plan['stage'],'candidate_pretest_only')
