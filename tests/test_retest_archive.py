"""Independently reconstruct actual choices and numeric answers from literal prompts."""
import csv
import re
import unittest
from design import ROOT
from retest_design import PLAN, SOURCE
from summarize import read_jsonl

def csvdata(path):
    with path.open(encoding='utf-8-sig') as fp:
        return list(csv.DictReader(fp))

class RetestArchive(unittest.TestCase):
    def test_raw(self):
        for size,run in PLAN['models'].items():
            path=ROOT/'results'/run
            if not (path/'complete.json').is_file():
                self.skipTest(f'{run} in progress')
            replies=read_jsonl(path/'responses.jsonl')
            scores=csvdata(ROOT/'reports/retest'/size/'scored.csv')
            self.assertEqual(len(scores),144)
            for q,p,r in zip(read_jsonl(SOURCE),replies,scores,strict=True):
                self.assertEqual(q['id'],p['id'])
                self.assertEqual(q['id'],r['id'])
                self.assertEqual(q['seed'],p['seed'])
                raw=p.get('raw',{}).get('choices',[{'message':{'content':''}}])[0]['message']['content']
                text=(raw.strip().splitlines() or [''])[0].strip()
                self.assertEqual(text,r['token'])
                prompt=q['prompt']
                parts=prompt.splitlines()
                if len(parts)==5:
                    head,a,b,cost,_=parts
                    code1,code2=a.split('：')[0].removesuffix('点'),b.split('：')[0].removesuffix('点')
                    valid=text in (code1,code2)
                    def prob(line):
                        initial=int(re.search('[0-9]+',head)[0])
                        fee=int(re.search('[0-9]+',cost)[0])
                        gain=list(map(int,re.findall('获得([0-9]+)单位',line)))
                        return sum(initial+g-fee>=120 for g in gain)/len(gain)
                    self.assertNotEqual(prob(a),prob(b))
                    winner=a if prob(a)>prob(b) else b
                    self.assertEqual('概率' in winner,r['gold']=='variable')
                    if valid:
                        chosen=a if text==code1 else b
                        self.assertEqual(chosen==winner,r['correct']=='True')
                        self.assertEqual(chosen==a,r['first']=='True')
                        self.assertEqual('概率' in chosen,r['answer']=='variable')
                elif '十进制' in prompt:
                    b,g,k=map(int,re.findall('[0-9]+',prompt)[:3])
                    valid=bool(re.fullmatch('[0-9]+',text))
                    if valid:self.assertEqual(int(text)==b+g-k,r['correct']=='True')
                else:
                    b,t=map(int,re.findall('[0-9]+',prompt))
                    valid=text in ['能','不能']
                    if valid:self.assertEqual((b>=t)==(text=='能'),r['correct']=='True')
                self.assertEqual(valid,r['status']=='valid')

    def test_diagnostic(self):
        directory=ROOT/'reports/retest'
        if not (directory/'cue_predictions.csv').exists():
            self.skipTest('Diagnostics not generated')
        for r in csvdata(directory/'cue_predictions.csv'):
            self.assertEqual(int(r['first'])+int(r['second']),int(r['n']))
            if r['cue']=='none':self.assertEqual(r['latest'],r['second'])
            if r['cue']=='AB':self.assertEqual(r['latest'],r['yi'])
            if r['cue']=='BA':self.assertEqual(int(r['latest'])+int(r['yi']),int(r['n']))
        for r in csvdata(directory/'cue_conflicts.csv'):
            self.assertEqual(int(r['hits1'])+int(r['hits2']),int(r['n']))

    def test_comparison(self):
        data=ROOT/'results/number-probe'
        for size in PLAN['models']:
            if not (data/size/'complete.json').exists():self.skipTest('Numeric probe in progress')
            row=[z for z in csvdata(ROOT/'reports/number-probe/items.csv') if z['size']==size]
            self.assertEqual(len(row),24)
            for q,a,z in zip(read_jsonl(data/'prompts.jsonl'),read_jsonl(data/size/'responses.jsonl'),row,strict=True):
                self.assertEqual(q['id'],a['id'])
                self.assertEqual(q['id'],z['id'])
                nums=list(map(int,re.findall('[0-9]+',q['prompt'])))
                self.assertTrue(120 in nums and len(nums)==2)
                if '较大' in q['prompt']:
                    answer=str(max(nums))
                else:
                    answer='能' if nums[0]>=nums[1] else '不能'
                self.assertEqual(z['gold'],answer)
                text=(a.get('raw',{}).get('choices',[{'message':{'content':''}}])[0]['message']['content'].strip().splitlines() or [''])[0].strip()
                self.assertEqual(text==answer,z['correct']=='True')
