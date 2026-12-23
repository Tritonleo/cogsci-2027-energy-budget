"""Offline review only. No access to observed choices, model APIs or billing."""
from itertools import permutations
from collections import Counter,defaultdict
from pathlib import Path
import sys,re,json,hashlib
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'q3-proposal'))
from design import coding

def build():
    names={'self':'本人','random':'抽签','forced':'设备限制'}
    orders=list(permutations(names.values()))
    originals=defaultdict(dict)
    for p in coding():
        if p['kind']=='direct':originals[p['group'],p['source']][p['first']]=p['text']
    gs=sorted(set(g for g,s in originals))
    out=[]
    for i,g in enumerate(gs):
        for j,s in enumerate(names):
            order=orders[(i+2*j)%6]
            first='能' if ((i//2)^(i//4)^j)%2==0 else '不能'
            full=originals[g,s][first]
            common=full.rsplit('\n',1)[0]
            assert full.count('？')==1 and '过去两次' in common
            stem=common+'\n'
            suffix=full.split('？')[1]
            can='能' if s=='self' else '不能'
            available='不能' if s=='forced' else '能'
            label='、'.join(f'“{v}”' for v in order)
            items=[
              ('source',stem+f'过去两次，实际采用哪一项是由谁或什么决定的？请从{label}中选一个词作答。',names[s]),
              ('available',stem+'过去两次，两个方案当时是否都能使用？'+suffix,available),
              ('control',full,can),
              ('repeat',full,can)]
            for kind,q,y in items:
                out.append(dict(group=g,source=s,kind=kind,text=q,correct=y))
    assert len(gs)==16 and len(out)==192 and len({q['text'] for q in out})==144
    for s,y in names.items():
        a=[q for q in out if q['source']==s]
        assert Counter(q['kind'] for q in a)==dict.fromkeys(['source','available','control','repeat'],16)
        for k in ('control','available'):
            assert sum('只回答“能”' in q['text'] for q in a if q['kind']==k)==8
        slots=Counter(re.findall('“(本人|设备限制|抽签)”',q['text']).index(y) for q in a if q['kind']=='source')
        assert sorted(slots.values())==[5,5,6]
    return out

if __name__=='__main__':
    rows=build()
    blob=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode()
    print('Offline only',len(rows),hashlib.sha256(blob).hexdigest())
    if len(sys.argv)==2:
        with Path(sys.argv[1]).open('xb') as f:f.write(blob)
