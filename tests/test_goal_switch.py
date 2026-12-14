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
