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

    def test_recount(self):
        from score_count_reversal import score
        if not (OUT/'reversal_items.csv').exists():self.skipTest('Awaiting the supplementary run')
        for m in PLAN['models']:
            rows=score(m)
            for table,name in zip(rows,['reversal_items','reversal_summary','prediction_hits','rule_and_numbers'],strict=True):
                with (OUT/(name+'.csv')).open(encoding='utf-8-sig') as f:
                    expect=[{k:str(v) for k,v in r.items()} for r in table]
                    self.assertEqual([r for r in csv.DictReader(f) if r['size']==m],expect)
            initial=read_jsonl(old.DIR/m/'responses.jsonl')
            raw={r['id']:r for r in initial+read_jsonl(DIR/m/'responses.jsonl')}
            lookup={q['id']:q for q in read_jsonl(FILE)+read_jsonl(old.FILE)}
            def token(id):
                d=raw[id].get('raw',{})
                return (d.get('choices',[{'message':{'content':''}}])[0]['message']['content'].strip().splitlines() or [''])[0].strip()
            for r in rows[0]:
                a,b,c=(r[k] for k in ('anchor','rule_id','id'))
                self.assertEqual((token(a),token(b),token(c)),(r['baseline'],r['rule_reply'],r['reversed']))
                self.assertEqual(r['both_right'],all(oracle(lookup[i])==token(i) for i in (a,c)))
                self.assertEqual(r['all_right'],all(oracle(lookup[i])==token(i) for i in (a,b,c)))
                question=lookup[c]['prompt'].splitlines()[-1]
                mapping=lookup[c]['prompt'].splitlines()[1]
                self.assertEqual('甲' if '抽到达标卡' in question or ('换到'+mapping.split('，')[0].split('可换')[1]) in question else '乙',r['prediction'])
