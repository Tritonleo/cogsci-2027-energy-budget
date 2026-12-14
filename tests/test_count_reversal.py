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

    def test_exploratory_boards(self):
        from reversal_boards import summarize_boards
        with (OUT / 'reversal_boards.csv').open(encoding='utf-8-sig') as f:
            archived = list(csv.DictReader(f))
        with (OUT / 'reversal_items.csv').open(encoding='utf-8-sig') as f:
            rewards = [r for r in csv.DictReader(f) if r['kind'] == 'reward']
        for m in PLAN['models']:
            boards = summarize_boards(m)
            self.assertEqual([r for r in archived if r['size'] == m],
                             [{k: str(v) for k, v in b.items()} for b in boards])
            for b in boards:
                rows = [r for r in rewards if r['size'] == m and int(r['board']) == b['board']]
                self.assertEqual(len(rows), 2)
                self.assertEqual({r['prediction'] == r['new_gold'] for r in rows},
                                 {b['prediction_matches_gold']})
                self.assertEqual(b['predicted_new'] if b['prediction_matches_gold']
                                 else b['valid_new'] - b['predicted_new'], b['correct_new'])
                for key, field in [('rule_changes', 'rule_reply'), ('number_changes', 'reversed')]:
                    self.assertEqual(b[key], sum(r[field] != r['baseline'] for r in rows
                                                if r['triple'] == 'True'))
