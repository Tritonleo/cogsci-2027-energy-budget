import unittest
import csv
import json
from design import ROOT
from audit_pretest import audit
from check import sha
from power import RUNS,P
from format_check import summarize
from summarize import read_jsonl

class ArchivedResults(unittest.TestCase):
    def test_recount(self):
        for size,run in RUNS.items():
            m,contrasts=audit(size,run)
            self.assertEqual(m['total'],192)
            self.assertEqual(len(contrasts),4)
            raw=read_jsonl(ROOT/'results'/run/'responses.jsonl')
            self.assertEqual(len({r['raw']['id'] for r in raw}),192)
            metrics,effects,loss=summarize(size,run)
            self.assertEqual(sum(r['valid'] for r in metrics if r['mode']=='strict'),192-m['missing'])
            self.assertTrue(all(r['D_low']<=r['D_high'] for r in effects))
            for r in metrics:
                if r['mode']=='strict' and r['kind']=='choice':
                    self.assertEqual(r['jia'],m['jia'])
                    self.assertEqual(r['variable'],m['var_first_hits']+m['var_last_hits'])

    def test_simulations(self):
        base=ROOT/'reports/power-v1.3'
        manifest=json.loads((base/'manifest.json').read_text())
        self.assertEqual(manifest['source_sha256'],sha(ROOT/'src/power.py'))
        self.assertEqual(manifest['plan_sha256'],sha(ROOT/'config/pretest.json'))
        for run,digest in manifest['inputs'].items():
            self.assertEqual(digest,sha(ROOT/'reports'/run/'scored.csv'))
        self.assertEqual(manifest['replicates'],7*4*6*P['mc'])
        self.assertLess(manifest['largest_endpoint_error'],.01)
        scenarios=['balanced']+[f'{size}-{s}' for size in RUNS for s in [20,30]]
        for x in scenarios:
            with (base/(x+'.csv')).open(encoding='utf-8-sig') as fp:
                rows=list(csv.DictReader(fp))
            self.assertEqual(len(rows),48)
            self.assertTrue(all(0<=float(r['detection'])<=1 and 0<=float(r['coverage'])<=1 for r in rows))
            self.assertEqual(len({(z['method'],z['n'],z['delta']) for z in rows}),48)

    def test_matched_label_check(self):
        from label_check import prepare
        group=ROOT/'results/label-20261214-3b-01'
        originals,altered=prepare()
        self.assertEqual(altered,read_jsonl(group/'diagnostics.jsonl'))
        self.assertEqual(len(originals),24)
        self.assertEqual(len(altered),48)
        original={r['id']:r for r in originals}
        totals={}
        for s,r in zip(altered,read_jsonl(group/'responses.jsonl'),strict=True):
            a=original[s['original_id']]
            self.assertEqual(a['seed'],r['seed'])
            self.assertEqual(s['id'],r['id'])
            self.assertEqual(s['prompt'].split('只输出')[0],a['prompt'].split('只输出')[0])
            ans=r['raw']['choices'][0]['message']['content'].strip()
            self.assertIn(ans,['甲','乙'])
            if s['version']=='unlisted':
                self.assertEqual(ans,s['prompt'].splitlines()[2][0])
            totals[s['version']]=totals.get(s['version'],0)+int(ans=='甲')
        self.assertEqual(totals,{'reversed':13,'unlisted':12})
