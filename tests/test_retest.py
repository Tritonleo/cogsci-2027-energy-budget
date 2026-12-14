import unittest
from retest_design import build, SOURCE, DIR
from retest_verify import verify,check
from score_retest import decode,evaluate_choices
from summarize import read_jsonl
from design import ROOT
from check import sha
import json

class TestRetest(unittest.TestCase):
    def test_archive(self):
        questions=build()
        self.assertEqual(questions,read_jsonl(SOURCE))
        self.assertTrue(verify(questions))
        for p,d in json.loads((DIR/'manifest.json').read_text()).items():
            self.assertEqual(sha(ROOT/p),d)

    def test_corruption(self):
        x=next(t for t in build() if t['block']=='given')
        x['prompt']=x['prompt'].replace('结算后为','结算后为9')
        with self.assertRaises(AssertionError):check(x)
        x=next(t for t in build() if t['block']=='ID')
        x['variable_first']=not x['variable_first']
        with self.assertRaises(AssertionError):check(x)

    def test_parser(self):
        self.assertEqual(decode({'block':'number'},' 119\n继续'), '119')
        for s in ('119个单位','119。','计算结果是119','120 + 1'):
            self.assertIsNone(decode({'block':'number'},s))
        self.assertEqual(decode({'block':'raw'},'固定'),'fixed')
        self.assertIsNone(decode({'block':'raw'},'波动。'))
        self.assertEqual(decode({'block':'ID','variable_label':'乙'},'甲'),'fixed')

    def synthetic(self,policy):
        rows=[]
        for q in build():
            if q['block'] not in ('ID','given','raw'):continue
            y=check(q) if policy=='oracle' else ('variable' if q['variable_first'] else 'fixed')
            text='波动' if y=='variable' else '固定'
            if q['block']=='ID':
                ch=q['variable_label']
                text=ch if y=='variable' else ('甲' if ch=='乙' else '乙')
                if policy=='label':text='乙'
                if policy=='tail':text='甲' if q['cue']=='BA' else '乙'
            answer=decode(q,text)
            first=(answer=='variable')==q['variable_first']
            rows.append(q|dict(token=text,answer=answer,first=first,correct=answer==check(q)))
        return {k['version']:k for k in evaluate_choices('synthetic',rows)}

    def test_gates_do_not_confuse_aggregate_balance_with_stability(self):
        for k in self.synthetic('oracle').values():
            self.assertTrue(k['gate'])
        first=self.synthetic('first')
        self.assertEqual(first['raw']['position_same'],0)
        self.assertFalse(first['raw']['gate'])
        label=self.synthetic('label')['AB']
        self.assertEqual(label['label_same'],0)
        self.assertEqual(label['variable'],8)
        self.assertFalse(label['gate'])
        tail=self.synthetic('tail')['mixed']
        self.assertEqual(tail['yi'],16)
        self.assertEqual(tail['cue_same'],0)
        self.assertFalse(tail['gate'])
