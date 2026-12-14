import unittest
import re
from collections import Counter,defaultdict
from design import ROOT
from reconcile_runs import audit_branch,audit_windows,csvread,rawtext
from score_transfer import get_trials,summarize,verify_questions
from summarize import read_jsonl
from transfer import PLAN,MODES,DIR,FILE,OUT

class BranchAudit(unittest.TestCase):
    def test_windows(self):
        p=audit_windows()
        self.assertEqual(len(p),144)
        self.assertEqual([r['id'] for r in p if not r['same']],['retest-003','retest-025','retest-088','retest-137'])

    def test_threshold(self):
        comps,summary=audit_branch()
        self.assertEqual(len(comps),72)
        self.assertEqual([r['comp_valid'] for r in summary if r['variant']=='base'],[11,3,0])
        self.assertEqual([r['all_four'] for r in summary if r['variant']=='given'],[0,5,12])
        self.assertEqual(sum(r['correct'] for r in comps),0)

    def test_transfer_material(self):
        verify_questions()
        states=defaultdict(dict)
        inputs=read_jsonl(FILE)
        self.assertEqual(len(inputs),96)
        self.assertEqual(Counter(r['mode'] for r in inputs),Counter(dict(old_count=24,new_count=8,**{k:16 for k in MODES})))
        for q in inputs:
            if q['mode'] not in MODES:continue
            key=(q['state'],q['first'],q['labels'])
            states[key][q['mode']]=q
        self.assertEqual(len(states),16)
        for d in states.values():
            a,b,c,e=(d[k] for k in MODES)
            self.assertEqual(len({q['seed'] for q in d.values()}),1)
            self.assertEqual(b['prompt'].replace('能达标','印蓝色'),c['prompt'])
            self.assertEqual(len(c['prompt']),len(e['prompt']))
            for r in (b,c,e):
                self.assertEqual(a['prompt'],re.sub(r' 其中(?:能达标|印蓝色)的卡有[0-9]+张。','',r['prompt']))
            self.assertEqual(re.findall('印蓝色的卡有([0-9]+)张',c['prompt']),
                             re.findall('印蓝色的卡有([0-9]+)张',e['prompt'])[::-1])
        for m in (k for k in inputs if k['mode']=='old_count'):
            for folder in ('15b','3b','7b'):
                old=read_jsonl(ROOT/'results'/f'pilot-energy-{folder}-01/responses_base.jsonl')
                self.assertEqual([r['seed'] for r in old if r['id']==m['anchor']],[m['seed']])

    def test_transfer_observations(self):
        if not (OUT/'items.csv').exists():self.skipTest('New runs pending')
        for size in PLAN['models']:
            scored=get_trials(size)
            summary=summarize(size,scored)
            raw=read_jsonl(DIR/size/'count/responses.jsonl')+read_jsonl(DIR/size/'choice/responses.jsonl')
            items=[r for r in csvread(OUT/'items.csv') if r['size']==size]
            self.assertEqual(len(items),96)
            for q,r,z in zip(read_jsonl(FILE),raw,items,strict=True):
                self.assertEqual((q['id'],q['seed']),(r['id'],r['seed']))
                self.assertEqual(q['id'],z['id'])
                first=(rawtext(r).strip().splitlines() or [''])[0].strip()
                parts=q['prompt'].splitlines()
                b,k,t=map(int,re.findall('[0-9]+',parts[0])[:3])
                totals=[sum(int(w) for v,w in re.findall('收益([0-9]+)有([0-9]+)张',s) if int(v)>=t+k-b) for s in parts[1:-1]]
                if len(totals)==2:
                    gold=parts[1+int(totals[1]>totals[0])][0]
                else:
                    gold=str(totals[0])
                self.assertEqual(first,z['token'])
                self.assertEqual(first==gold,z['correct']=='True')
            for name,rows in zip(('counts','choices','changes','states','directions'),summary,strict=True):
                found=[r for r in csvread(OUT/(name+'.csv')) if r['size']==size]
                self.assertEqual(found,[{k:str(v) if v is not None else '' for k,v in row.items()} for row in rows])

    def test_cost_pair_table(self):
        from transfer_pairs import pair_table
        data=pair_table()
        self.assertEqual(len(data),96)
        for r in data:
            self.assertNotEqual(r['no_cost_gold'],r['cost_gold'])
            self.assertEqual(r['both_right'], r['no_cost_gold']==r['no_cost_reply'] and r['cost_gold']==r['cost_reply'])
        self.assertEqual(csvread(OUT/'cost_pairs.csv'),[{k:str(v) for k,v in r.items()} for r in data])
