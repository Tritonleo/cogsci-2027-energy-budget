"""Independently reconstruct every choice from the text, not the input metadata."""
import csv
import json
import re
import unittest
from collections import defaultdict
from caraco import BASE,MODELS,REPORT
from caraco_sensitivity import additional


def csv_rows(name):
    with (REPORT/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


class Archive(unittest.TestCase):
    def test_sets_and_pairing(self):
        tasks={r['id']:r for r in map(json.loads,(BASE/'tasks.jsonl').read_text().splitlines())}
        if not (REPORT/'items.csv').exists():
            self.skipTest('Archive not scored')
        scored={(r['model'],r['id']):r for r in csv_rows('items.csv')}
        self.assertEqual(len(scored),672)
        for name,mode in [('contrasts.csv','terminal'),('exploratory_contrasts.csv','exploratory')]:
            contrasts={(r['model'],r['frame'],r['manipulation']):r for r in csv_rows(name)
                       if r['mode']==mode and r['gain']=='all'}
            for model in MODELS:
                grouped=defaultdict(dict)
                for r in map(json.loads,(BASE/model/'responses.jsonl').read_text().splitlines()):
                    q=tasks[r['id']]
                    if q['task']!='choice': continue
                    text=q['prompt']
                    frame='energy' if '过夜' in text else 'points'
                    b,t=(
                        int(re.search(r'你已有(\d+)',text)[1]),int(re.search(r'至少达到(\d+)',text)[1]))
                    sure=re.search(r'([甲乙])处固定获得(\d+)',text)
                    gamble=re.search(r'([甲乙])处有50%的机会获得(\d+)单位.+?另有50%的机会获得(\d+)单位',text)
                    g=int(sure[2])
                    self.assertEqual(int(gamble[2])+int(gamble[3]),2*g)
                    self.assertLess(b+int(gamble[2]),t)
                    self.assertGreater(b+int(gamble[3]),t)
                    self.assertEqual(abs(b+g-t),5)
                    self.assertNotEqual(sure[1],gamble[1])
                    label=r['raw'].strip()
                    if mode=='exploratory' and re.fullmatch('[甲乙]处',label):
                        label=label[0]
                    good=label in ('甲','乙') and r['finish']!='length'
                    val=int(label==gamble[1]) if good else None
                    if mode=='terminal':
                        out=scored[model,q['id']]
                        self.assertEqual(out['expected'],sure[1] if b+g>=t else gamble[1])
                        self.assertEqual(out['terminal_variable'],str(val) if good else '')
                    layout=(g,sure[1],sure.start()<gamble.start())
                    for manip,anchor in [('target',b),('reserve',t)]:
                        d=grouped[frame,manip,layout,anchor]
                        self.assertNotIn(b+g-t,d)
                        d[b+g-t]=val
                for frame in ('energy','points'):
                    for op,n in [('reserve',16),('target',8)]:
                        pairs=[(v[-5],v[5]) for (f,m,_,_),v in grouped.items() if
                               (f,m)==(frame,op) and len(v)==2]
                        self.assertEqual(len(pairs),n)
                        recorded=contrasts[model,frame,op]
                        for category,pair in [('predicted',(1,0)),('opposite',(0,1)),
                                              ('both_fixed',(0,0)),('both_variable',(1,1))]:
                            self.assertEqual(int(recorded[category]),pairs.count(pair))
                        self.assertEqual(int(recorded['missing_pairs']),sum(None in p for p in pairs))

    def test_sensitivity(self):
        for text in ['甲处有潜在收益','乙处可能获得的结果如下：','甲或乙','甲处，乙处']:
            self.assertIsNone(additional('choice',text,'newline')[0])
        self.assertIsNone(additional('choice','甲处','length')[0])
        self.assertIsNone(additional('rule','甲项：例子。所以答案是乙。','eog')[0])
        self.assertEqual(additional('sum','85 + 40 = 120','eog')[0],'120')
