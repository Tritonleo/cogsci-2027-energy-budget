import csv,re,unittest
from collections import Counter,defaultdict
from goal_switch import DIR,FILE,OUT,PLAN,verify_material
from summarize import read_jsonl

def oracle(q):
    head,rule,a,b,question=q['prompt'].splitlines()
    reward={v:k for k,v in re.findall('(达标卡|蓝色卡)可换(果汁|牛奶)',rule)}
    assert len(reward)==2
    if '换到' in question:card=reward[re.search('换到(果汁|牛奶)',question)[1]]
    else:card=re.search('抽到(达标卡|蓝色卡)',question)[1]
    def winner(kind):
        values={line[0]:int(re.search(kind+'([0-9]+)张',line)[1]) for line in (a,b)}
        assert set(values)==set('甲乙') and len(set(values.values()))==2
        return max(values,key=values.get)
    assert (winner('达标卡')==winner('蓝色卡'))==(q['kind']=='control')
    return winner(card)

class GoalSwitch(unittest.TestCase):
    def test_literal(self):
        verify_material()
        rows=read_jsonl(FILE)
        self.assertEqual(len(rows),80)
        self.assertEqual(len(set(q['seed'] for q in rows)),8)
        sets=defaultdict(list)
        for q in rows:
            self.assertEqual(oracle(q),q['gold'])
            sets[q['board'],q['kind'],q['rule']].append(q)
        self.assertEqual(len(sets),40)
        for (_,kind,_),(a,b) in sets.items():
            self.assertEqual(a['seed'],b['seed'])
            self.assertEqual(a['prompt'].splitlines()[:-1],b['prompt'].splitlines()[:-1])
            self.assertNotEqual(a['goal'],b['goal'])
            self.assertEqual(a['gold']==b['gold'],kind=='control')
        for kind,n in [('direct',32),('reward',32),('control',16)]:
            a=[q for q in rows if q['kind']==kind]
            self.assertEqual(Counter(q['gold'] for q in a),{'甲':n//2,'乙':n//2})
            self.assertEqual(sum(q['gold']==q['labels'][0] for q in a),n//2)
        for i in range(1,9):
            group=[r for r in rows if r['board']==i]
            self.assertEqual(len(set(r['seed'] for r in group)),1)
            for g in (0,1):
                for kind in ('reward','direct'):
                    x,y=[r for r in group if r['kind']==kind and r['goal']==g]
                    self.assertNotEqual(x['rule'],y['rule'])
                    self.assertEqual(x['prompt'].splitlines()[2:],y['prompt'].splitlines()[2:])
                    self.assertEqual(x['gold']==y['gold'],kind=='direct')

    def test_strategies(self):
        from score_goal_switch import make_pairs
        def scores(strategy):
            rows=[]
            for q in read_jsonl(FILE):
                t=strategy(q)
                rows.append(q|dict(size='test',token=t,valid=t in ('甲','乙'),
                                   correct=t==oracle(q),prompt_tokens=0))
            return Counter(r['contrast'] for r in make_pairs(rows) if r['both_correct'])
        good=scores(oracle)
        self.assertEqual(tuple(good[k] for k in ('card_goal','reward_goal','reward_rule','irrelevant_rule','aligned')),(16,16,16,16,8))
        for strategy in (lambda q:'乙',lambda q:q['labels'][0],lambda q:q['qualifying_winner']):
            scores_for=scores(strategy)
            self.assertFalse(any(scores_for[k] for k in ('card_goal','reward_goal','reward_rule')))
        fixed=scores(lambda q:oracle(q) if q['kind']!='reward' else q['labels'][int(q['labels'][0]!=q['qualifying_winner'])^q['goal']])
        self.assertEqual((fixed['card_goal'],fixed['reward_goal'],fixed['reward_rule']),(16,8,0))

    def test_recount(self):
        if not (OUT/'items.csv').exists():self.skipTest('Awaiting all runs')
        from score_goal_switch import trial_table,summarize
        for size in PLAN['models']:
            rows=trial_table(size)
            raw=read_jsonl(DIR/size/'responses.jsonl')
            actual={}
            for q,r,x in zip(read_jsonl(FILE),raw,rows,strict=True):
                self.assertEqual(q['id'],r['id'])
                text=r.get('raw',{}).get('choices',[{'message':{'content':''}}])[0]['message']['content']
                answer=(text.strip().splitlines() or [''])[0].strip()
                self.assertEqual(oracle(q)==answer,x['correct'])
                actual[q['id']]=(q,answer)
            calculated=summarize(rows)
            for name,tab in zip(('items','pairs','contrasts','accuracy','boards'),calculated,strict=True):
                with (OUT/(name+'.csv')).open(encoding='utf-8-sig') as f:
                    self.assertEqual([row for row in csv.DictReader(f) if row['size']==size],
                        [{k:'' if v is None else str(v) for k,v in r.items()} for r in tab])
            for pair in calculated[1]:
                a,u=actual[pair['id_a']]
                b,v=actual[pair['id_b']]
                self.assertEqual(a['seed'],b['seed'])
                self.assertEqual(pair['both_correct'],u==oracle(a) and v==oracle(b))
                self.assertEqual(pair['expected_change'],oracle(a)!=oracle(b))
                self.assertEqual(pair['changed'],u!=v and u in ('甲','乙') and v in ('甲','乙'))

    def test_relevance(self):
        from goal_switch import build
        from goal_switch_followup import compare
        sample=[q|dict(size='test',token=oracle(q),valid=True,correct=True) for q in build()]
        pairs,totals=compare(sample)
        self.assertEqual(totals['all_four'],8)
        self.assertEqual(totals['blue_switched'],8)
        self.assertEqual(totals['qualifying_switched'],0)
        for r in pairs:
            x,y=[next(q for q in sample if q['id']==r[k])['prompt'] for k in ('from_id','to_id')]
            self.assertEqual(re.sub('蓝色卡[0-9]+张','蓝色卡',x),re.sub('蓝色卡[0-9]+张','蓝色卡',y))
            self.assertEqual(re.findall('蓝色卡([0-9]+)张',x),re.findall('蓝色卡([0-9]+)张',y)[::-1])
        if (OUT/'blue_summary.csv').exists():
            from score_goal_switch import trial_table
            runs=[compare(trial_table(s)) for s in PLAN['models']]
            for name,rows in [('blue_pairs',[p for tab,_ in runs for p in tab]),('blue_summary',[s for _,s in runs])]:
                with (OUT/(name+'.csv')).open(encoding='utf-8-sig') as f:
                    self.assertEqual(list(csv.DictReader(f)),[{k:str(v) for k,v in r.items()} for r in rows])
