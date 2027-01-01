"""Independent contrast and answer verification. Does not access the collector."""
from pathlib import Path
import csv,json,re,hashlib
import numpy as np
from collections import Counter
h=Path(__file__).resolve().parents[1]
def read(name):
    with (h/name).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def check():
    q=read('results/questions_answers.csv')
    plan=read('protocol/input/braid_568.csv')
    results={r['effect']:r for r in read('results/effects.csv')}
    costs=read('results/costs.csv')
    end=json.loads((h/'results/completion.json').read_text())
    assert len(plan)==len(q)==len(costs)==568
    amt=upper=0
    for j,z,c in zip(plan,q,costs):
        assert z['id']==j['id']==c['id'] and z['rep']==j['rep']==c['rep'] and z['index']==c['index']==j['index']
        msgs=[dict(role=k,content=z[w])for k,w in [('system','system'),('user','prompt')]]
        assert hashlib.sha256(json.dumps(msgs,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()==j['sha256_messages']
        if c['prompt']:
            amt+=100*(int(c['prompt'])+4*int(c['completion']))-98*int(c['cached'])
            upper+=int(c['prompt'])+4*int(c['completion'])
        elif c['start_BJT']:upper+=266240
        if z['kind']=='fact':continue
        m=dict(re.findall('([甲乙])可得([0-9、]+)份',z['prompt']))
        x=max(m,key=lambda k:sum(map(int,m[k].split('、'))))
        assert len(m)==2 and x==z['Xlabel']
        v=None if z['state']!='valid'else int(z['answer'].strip()==x)
        assert z['response']==('' if v is None else 'X'if v else 'Y')
        z['v']=v
    assert amt==end['estimate_e8'] and upper==end['upper']
    cat=lambda r:((r['arm']if r['test']=='1'else r['h']+r['A']+r['B'])if r['kind']=='prediction' else '')
    arms={'C':(['near'],['trap']),'C_A':(['000','001','110','111'],['010','011','100','101']),'C_B':(['000','010','100','110'],['001','011','101','111'])}
    for k,(a,b)in arms.items():
        L=[z['v'] for z in q if cat(z)in a];R=[z['v']for z in q if cat(z)in b]
        assert len(L)==len(R)==(48 if k=='C'else 128)
        for v,name in [(0,'lo_pp'),(1,'hi_pp')]:
            diff=(L.count(1)+v*L.count(None)-R.count(1)-(1-v)*R.count(None))*100/len(L)
            assert abs(diff-float(results[k][name]))<1e-7
    print('Full schedule, X/Y, bounds, costs independently checked')
if __name__=='__main__':check()
