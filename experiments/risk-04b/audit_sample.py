"""Select a reading sample without accessing the remote model answers."""
from freeze import BASE, load
from itertools import product
import random, csv
def selection():
    rng=random.Random(2026122104)
    rows=load(BASE/'plan.jsonl')
    samples=[]
    for r,t,z,c in product('PD',('pre','post'),'XY',(6,-6)):
        ss=[a for a in rows if a['role']==r and a['when']==t and a['z']==z and a['cost_s']==c and not a['repeat_of']]
        assert len(ss)==48
        samples.append(rng.choice(ss))
    return sorted(samples,key=lambda q:q['seq'])
if __name__=='__main__':
    for q in selection():print(q['seq'],q['item'],q['when'],q['role'],q['cost_s'],q['z'])
