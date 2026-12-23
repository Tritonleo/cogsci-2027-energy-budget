"""No network. Test allocation, spending ceiling, artificial data, independent replay."""
from collections import Counter
from pathlib import Path
import tempfile,unittest
from audit import crosscheck
from protocol import verify,wire,BUDGET
from score_q2 import scores
from report import generate

class TestQ2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=verify()

    def test_draft(self):
        self.assertEqual(Counter(p['kind'] for p in self.plan),dict(core=896,check=48,repeat=128))
        for b in range(1,9):
            chunk=[q for q in self.plan if q['block']==b]
            conditions=Counter((q['source'],q['role'],q['cell'],q['history']) for q in chunk if q['kind']=='core')
            self.assertEqual(len(conditions),56)
            self.assertEqual(set(conditions.values()),{2})
            self.assertEqual(Counter(q['source'] for q in chunk if q['kind']=='check'),dict(self=2,forced=2,random=2))
        self.assertEqual(len({x['sha256'] for x in self.plan}),944)
        for i,r in enumerate(self.plan):
            if 'repeat_of' in r:
                j=int(r['repeat_of'][3:])-1
                self.assertGreater(i-j,128)
                self.assertEqual(self.plan[j]['messages'],r['messages'])

    def test_budget(self):
        self.assertEqual(wire.LIMIT,BUDGET)
        self.assertEqual(BUDGET,5_000_000)
        u={'prompt_tokens':4096,'completion_tokens':16384,'cost':.000000038*4096+.00000013*16384}
        self.assertLess(wire.settle('Q',{'usage':u}),wire.HOLD['Q'])
        self.assertFalse(wire.allowed('DS','2026-12-23T23:11:00+08:00'))
        self.assertFalse(wire.allowed('Q','2026-12-24T01:09:00+08:00'))

    def test_means(self):
        x=scores({p['ticket']:p.get('mean',p.get('correct')) for p in self.plan})
        self.assertFalse(x['screen'])
        self.assertTrue(x['negligible'])
        self.assertEqual(x['results']['P_self']['mean_bounds'],[0.,0.])

    def test_sources(self):
        def predict(p):
            if p['kind']=='check':return p['correct']
            if p['role']=='D' or p['source']!='self':return p['mean']
            if p['history']=='H':return p['spread']
            return '甲' if p['spread']=='乙' else '乙'
        y={p['ticket']:predict(p) for p in self.plan}
        x=scores(y)
        self.assertTrue(x['screen'] and x['negligible'])
        self.assertEqual(x['results']['gap_self-random']['mean_bounds'],[1.,1.])
        checks=[p for p in self.plan if p['kind']=='check' and p['source']=='forced']
        for p in checks[:3]:y[p['ticket']]='format'
        self.assertIsNone(scores(y)['screen'])

    def test_incomplete(self):
        y={q['ticket']:('甲','乙','format','甲','乙','乙','甲')[i%7] for i,q in enumerate(self.plan)}
        with tempfile.TemporaryDirectory() as d:
            generate(y,Path(d))
            self.assertIn('"eligible": false',(Path(d)/'scores.json').read_text())
            self.assertTrue((Path(d)/'Q2.html').is_file())

if __name__=='__main__':
    unittest.main()
