"""Design-only offline candidate. Replace all 16 pilot families including associated checks and repeats."""
from pathlib import Path
import json, random, tempfile, sys
from itertools import product
from collections import Counter
from protocol import BASE, ROOT, DRAFT, wire
import stimuli as gen
import verify as validate
def five(rng,u,greater,gs,ge):
    for _ in range(20000):
        p,k,a=rng.randrange(67,80),rng.randrange(3,9),rng.randrange(9,24)
        b=a-rng.randrange(6,10)*(1 if greater else -1)
        def menu(z,s=0,e=0):
            t=2*p-150+z+2*k
            return [[100-p-s,0],[t+3*s-e,u],[p-k-z-t-3*s+e,2*u],[z+s,3*u],[k,4*u]]
        cells={('+' if s==1 else '-')+('+' if e==1 else '-'):[menu(a,s*gs,e*ge),menu(b)]
              for s,e in product((1,-1),repeat=2)}
        if any(q<3 or q>58 for cp in cells.values() for dist in cp for q,y in dist):continue
        if any(not min(ds)<0<max(ds) for l,r in cells.values()
               for ds in [[sum(x[0]-y[0] for x,y in zip(l[:i],r[:i])) for i in range(1,5)]]):continue
        return cells
    raise ValueError
def signature(cells):
    return tuple(tuple(tuple(p for p,y in v) for v in cells[c]) for c in sorted(cells))
def build(out):
    chosen={q['group'] for q in wire.read(DRAFT/'unsent.jsonl')}
    assert len(chosen)==16
    menus=wire.read(BASE/'menus.jsonl')
    orig=wire.read(BASE/'draft.jsonl')
    old={x['prompt'] for x in orig}|{x['messages'][1]['content'] for x in wire.read(BASE/'kimi-proposal/prompts.jsonl')}
    keys={signature(x['cells']) for x in menus if x['study']==2}
    seen={tuple(x['prompt'].splitlines()[2:4]) for x in orig if x['module']=='core'}
    rng=random.Random(512354)
    aliases={}
    six=set()
    for m in menus:
        if m['id'] not in chosen:continue
        number=int(m['id'].split('.')[1])-1
        args=(bool(number%2),[5,3][number//2%2],[5,4][number//4%2])
        n=len(m['cells']['++'][0])
        for a in range(500):
            unit=rng.randrange(44,81)
            if unit==m['cells']['++'][0][1][1]:continue
            new=(gen.six_outcomes(number+2000+a*128,unit,*args,six)['cells'] if n==6 else five(rng,unit,*args))
            if signature(new) not in keys:break
        else:raise ValueError
        keys.add(signature(new))
        m['cells']=new
        for a in range(500):
            v=dict(m,id='2.'+str(2000+number+128*a))
            lines={tuple(gen.history(v,h,'free').splitlines()[1:]) for h in 'LH'}
            if seen.isdisjoint(lines):break
        else:raise ValueError
        seen.update(lines)
        aliases[m['id']]=(m,v)
    rows=gen.make(menus)
    assert len(rows)==len(orig)==4288
    for x,b in zip(rows,orig,strict=True):
        assert x['id']==b['id']
        if x['menu'] not in chosen:
            assert x==b
            continue
        if x['role'] in ('P','D','U'):
            m,v=aliases[x['menu']]
            old_h,new_h=[gen.history(y,x['history'],x['source']) for y in (m,v)]
            assert old_h in x['prompt']
            x['prompt']=x['prompt'].replace(old_h,new_h)
        assert x['prompt'] not in old
    with tempfile.TemporaryDirectory() as temp:
        prev=validate.BASE
        validate.BASE=Path(temp)
        try:
            for k,xs in [('menus',menus),('draft',rows)]:
                (Path(temp)/(k+'.jsonl')).write_bytes(b''.join(wire.encode(q)+b'\n' for q in xs))
            validate.main()
        finally:validate.BASE=prev
    repl=[dict(proposed_position='K-plan-E2-%04d'%i,**x) for i,x in enumerate(rows[1280:],1) if x['menu'] in chosen]
    assert len(repl)==605 and len(set(x['prompt'] for x in repl))==541
    out.mkdir(parents=True,exist_ok=False)
    (out/'alternates.jsonl').write_bytes(b''.join(wire.encode(x)+b'\n' for x in repl))
    (out/'new-menus.jsonl').write_bytes(b''.join(wire.encode(dict(m,history_seed_id=v['id']))+b'\n' for m,v in aliases.values()))
    print('New positions, unsent:',dict(Counter(x['module'] for x in repl)))
if __name__=='__main__':build(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'reports/risk-05-kroles/alternates')
