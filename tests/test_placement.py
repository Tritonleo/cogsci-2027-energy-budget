import csv
import re
import unittest
from design import ROOT
from retest_design import PLAN,SOURCE
from summarize import read_jsonl
from placement import FILE,DIR,OUT,verify_material

def load(path):
    with path.open(encoding='utf-8-sig') as src:
        return list(csv.DictReader(src))

class TestPlacement(unittest.TestCase):
    def test_only_instruction_moved(self):
        verify_material()
        original=[r for r in read_jsonl(SOURCE) if r['block']=='ID' and r['cue']!='none']
        seen=set()
        for old,new in zip(original,read_jsonl(FILE),strict=True):
            self.assertEqual(old['id'],new['anchor'])
            self.assertEqual(old['seed'],new['seed'])
            front=re.match(r'只输出一个字，(甲或乙|乙或甲)。',new['prompt'])
            self.assertIsNotNone(front)
            self.assertEqual(old['prompt'],new['prompt'][front.end():]+front.group(0))
            first,second=[r[0] for r in new['prompt'].splitlines()[1:3]]
            seen.add((new['sigma'],new['condition'],new['variable_first'],first,front.group(1)))
            self.assertEqual(set((first,second)),set('甲乙'))
        self.assertEqual(len(seen),32)

    def test_recount(self):
        if not (OUT/'summary.csv').exists():self.skipTest('Placement check in progress')
        for size,run in PLAN['models'].items():
            before={r['id']:r for r in read_jsonl(ROOT/'results'/run/'responses.jsonl')}
            after=read_jsonl(DIR/size/'responses.jsonl')
            scores=[s for s in load(OUT/'items.csv') if s['size']==size]
            def output(r):
                return (r.get('raw',{}).get('choices',[{'message':{'content':''}}])[0]['message']['content'].strip().splitlines() or [''])[0].strip()
            pairs=[]
            for q,p,s in zip(read_jsonl(FILE),after,scores,strict=True):
                self.assertEqual(p['id'],s['id'])
                self.assertEqual(p['seed'],before[q['anchor']]['seed'])
                x,y=output(before[q['anchor']]),output(p)
                self.assertEqual((x,y),(s['tail'],s['head']))
                text=q['prompt']
                symbols=re.findall('[甲乙]',text)
                self.assertEqual(len(symbols),4)
                relation='agree' if symbols[1]==symbols[3] else 'conflict'
                self.assertEqual(relation,s['group'])
                if x in ('甲','乙') and y in ('甲','乙'):
                    pairs.append((relation,x==symbols[2],y==symbols[2]))
            for r in load(OUT/'summary.csv'):
                if r['size']!=size:continue
                sub=[(a,b) for k,a,b in pairs if k==r['group'] or r['group']=='all']
                self.assertEqual(len(sub),int(r['complete']))
                self.assertEqual(sum(a and not b for a,b in sub),int(r['first_to_second']))
                self.assertEqual(sum(b and not a for a,b in sub),int(r['second_to_first']))
                self.assertEqual(sum(a!=b for a,b in sub),int(r['changed']))
