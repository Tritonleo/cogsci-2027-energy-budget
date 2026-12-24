"""Local tests. No API access."""
from report import generate
from score_b0 import scores,normalize
from protocol import verify,wire,BUDGET
from pathlib import Path
import tempfile,unittest,json
class Preliminary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=verify()
    def test_budget(self):
        self.assertEqual(wire.LIMIT,BUDGET)
        self.assertEqual(BUDGET,1000000)
        u={'prompt_tokens':4096,'completion_tokens':16384,'cost':.000000038*4096+.00000013*16384}
        self.assertLess(wire.settle('Q',{'usage':u}),wire.HOLD['Q'])
        self.assertFalse(wire.allowed('DS','2026-12-24T01:59:00+08:00'))
        self.assertFalse(wire.allowed('Q','2026-12-24T03:56:00+08:00'))
    def test_balance(self):
        self.assertEqual(len(self.plan),192)
        self.assertEqual(len({q['sha256'] for q in self.plan}),144)
        for i,q in enumerate(self.plan):
            if q['kind']=='repeat':
                j=int(q['repeat_of'][3:])-1
                self.assertGreater(i-j,48)
                self.assertEqual(self.plan[j]['messages'],q['messages'])
    def test_words(self):
        q=next(p for p in self.plan if p['kind']=='control')
        self.assertEqual(normalize(q,' 不能。\n'),'不能')
        for v in ['能。不能','不能。。','不能.','不 能','是','不能 的','不能 。']:
            self.assertFalse(normalize(q,v))
    def test_contrast_and_gate(self):
        a={q['ticket']:q['correct']+'。' for q in self.plan}
        self.assertTrue(scores(a)['gate'])
        for q in self.plan:
            if q['source']=='random' and q['kind']=='control':a[q['ticket']]='能'
        v=scores(a)
        self.assertEqual(v['failed'],['random_control'])
        self.assertEqual(v['contrasts']['control_false_yes']['mean_bounds'],[1,1])
        self.assertEqual(v['contrasts']['repeat_false_yes']['mean_bounds'],[0,0])
    def test_incomplete(self):
        a={q['ticket']:q['correct'] if i%5 else 'length' for i,q in enumerate(self.plan)}
        with tempfile.TemporaryDirectory() as d:
            generate(a,Path(d))
            self.assertFalse(json.loads((Path(d)/'scores.json').read_text())['gate'])
if __name__=='__main__':unittest.main()
