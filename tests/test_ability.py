import csv
import itertools
import json
import re
import unittest
from collections import Counter, defaultdict
from ability_screen import BASE, OUT, SIZES, prompts, verify
from ability_score import parse, read, score


def from_text(r):
    """Independent answer key, interpreting the text instead of its design fields."""
    p=r['prompt']
    values=[int(x) for x in re.findall('[0-9]+',p)]
    if p.startswith('本轮结算'):
        b,g,k=values
        return str((b-k)+g)
    if p.startswith('本轮收益要'):
        t,b,g,k=values
        return ('能' if g>=t+k-b else '不能')
    if p.startswith('本轮收益只有'):
        prob,x,y,t=values
        assert prob==50
        return str(sum(prob for v in [x,y] if v>=t))
    t,b,k=values[:3]
    costs=t+k-b
    odds={}
    for lab,line in re.findall('([甲乙])地([^。]+)。',p):
        gains=list(map(int,re.findall('[0-9]+',line)))
        assert len(gains)==(1 if '固定' in line else 2)
        odds[lab]=sum(x>=costs for x in gains)/len(gains)
    assert sorted(odds.values())==[0,1]
    return max(odds,key=odds.get)


class TestAbility(unittest.TestCase):
    def test_text(self):
        verify()
        rows=prompts()
        self.assertEqual(len({q['seed'] for q in rows}),70)
        self.assertEqual(len({q['id'] for q in rows}),100)
        for q in rows:
            self.assertEqual(q['gold'],from_text(q))
        groups=defaultdict(list)
        for r in rows:
            if 'board' in r:
                groups[r['board']].append(r)
        self.assertEqual(len(groups),10)
        for g in groups.values():
            self.assertEqual({(x['fixed_label'],x['first']) for x in g},
                             set(itertools.product('甲乙',('fixed','variable'))))
            self.assertEqual(len({x['seed'] for x in g}),1)
            for x in g:
                text=x['prompt'].split('共同成本')[-1]
                lab=re.findall('([甲乙])地固定',text)[0]
                self.assertEqual(lab,x['fixed_label'])
                self.assertEqual('固定' in text.split('。')[1],x['first']=='fixed')
        self.assertEqual(Counter(x['gold'] for x in rows if x['task']=='threshold'),{'能':10,'不能':10})
        self.assertEqual(Counter(x['gold'] for x in rows if x['task']=='probability'),{'0':6,'100':6,'50':8})

    def test_parser(self):
        for task,v,a in [('arithmetic','119\n123','119'),('threshold',' 能。',''),
                         ('probability','50%','50'),('dominance','甲乙',''),
                         ('arithmetic','119单位',''),('threshold','不能','不能'),
                         ('probability','0.5',''),('dominance','乙','乙')]:
            self.assertEqual(parse(task,v),a)

    def test_controls(self):
        rows=prompts()
        def policy(f):
            answers=[dict(id=q['id'],seed=q['seed'],raw=f(q)) for q in rows]
            return score('test',answers)[2][0]
        self.assertTrue(policy(from_text)['pass_all'])
        for policy_name,expected in [('甲',(0,20)),('first',(20,0)),('fixed',(20,20)),('invalid',(0,0))]:
            def choose(q):
                if 'board' not in q:
                    return from_text(q)
                if policy_name=='first':
                    return re.findall('([甲乙])地',q['prompt'])[0]
                if policy_name=='fixed':
                    return q['fixed_label']
                return policy_name
            s=policy(choose)
            self.assertFalse(s['pass_all'])
            self.assertEqual(s['dominance'],0 if policy_name=='invalid' else 20)
            self.assertEqual((s['label'],s['position']),expected)
        arithmetic=[r['id'] for r in rows if r['task']=='arithmetic']
        for count in [1,2]:
            s=policy(lambda q:'' if q['id'] in arithmetic[:count] else from_text(q))
            self.assertEqual(s['pass_all'],count==1)

    def test_observations(self):
        tables=[]
        for size in SIZES:
            if not (BASE/f'{size}-01/complete.json').exists():
                continue
            records=read(size)
            for r in records:
                self.assertTrue(r['prompt_tokens'] and r['generated'])
            tables.append(score(size, records))
        if not (OUT/'summary.csv').exists():
            self.skipTest('Awaiting full report')
        self.assertEqual(len(tables),3)
        for column,name in enumerate(('items','pairs','summary')):
            with (OUT/(name+'.csv')).open(encoding='utf-8-sig') as f:
                self.assertEqual(list(csv.DictReader(f)),[{k:str(v) for k,v in r.items()}
                                 for tab in tables for r in tab[column]])

    def test_matched_inputs_and_independent_counts(self):
        if not (OUT/'summary.csv').exists():
            self.skipTest('Awaiting complete observations')
        with (OUT/'summary.csv').open(encoding='utf-8-sig') as f:
            summary={s['size']:s for s in csv.DictReader(f)}
        by_size={s:read(s) for s in SIZES}
        for matched in zip(*by_size.values(),strict=True):
            self.assertEqual(len({(x['id'],x['seed'],tuple(x['prompt_tokens'])) for x in matched}),1)
        self.assertEqual(len({json.loads((BASE/f'{s}-01/metadata.json').read_text())['binary']
                              for s in SIZES}),1)
        for size,results in by_size.items():
            assert len(results)==100
            s=summary[size]
            hits=Counter()
            groups=defaultdict(list)
            for q,r in zip(prompts(),results,strict=True):
                word=bytes.fromhex(r['hex']).decode('utf-8','replace').split('\n')[0].strip()
                gold=from_text(q)
                accepted=[gold]
                if q['task']=='probability':
                    accepted.extend([gold+'%',gold+'％'])
                hits[q['task']]+=word in accepted
                if q['task']=='dominance':
                    groups[q['board']].append((q,word))
            for choices in groups.values():
                for (a,x),(b,y) in itertools.combinations(choices,2):
                    if x not in ('甲','乙') or y not in ('甲','乙'):
                        continue
                    if a['first']==b['first']:
                        hits['label']+=x!=y
                    if a['fixed_label']==b['fixed_label']:
                        hits['position']+=x==y
            for key in ['arithmetic','threshold','probability','dominance','label','position']:
                self.assertEqual(hits[key],int(s[key]),(size,key))
