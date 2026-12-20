"""03r. Derive stimuli from the frozen 02 and 03 stimuli, never their answers."""
import hashlib,json,random,re
from pathlib import Path
from itertools import product
from collections import Counter
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
MODEL='deepseek-flash'
LIMIT=8_000_000
CAP=12288
HOLD=2*2048+8*CAP
IDLE_DATE='2026-12-20'
SYSTEM='请按题目要求作答。'
def encode(d):return json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return list(map(json.loads,p.read_text().splitlines()))
def source(run):return load(BASE.parent/('risk-perception-'+run)/'plan.jsonl')
def payload(r):
    return encode(dict(model=MODEL,thinking={'type':'enabled'},reasoning_effort='low',
        top_p=1,max_tokens=CAP,stream=True,stream_options={'include_usage':True},
        messages=[dict(role='system',content=r['system']),dict(role='user',content=r['prompt'])]))
def num(t):return str(t//10) if t%10==0 else f'{t//10}.{t%10}'
def phrase(pm,loss,sty):
    p,c=num(pm),num(1000-pm)
    if sty=='first':return f'{c}%的情况下可以完整运行，另有{p}%的情况会少运行{loss}分钟。'
    tail='其余情况不损失运行时间。' if sty=='implicit' else f'另有{c}%的机会不损失运行时间。'
    return f'有{p}%的机会少运行{loss}分钟，'+tail
def build():
    rng=random.Random(2026122004)
    L=[r for r in source('02') if r.get('task')=='choice' and r['d10']==0 and r['group'] in ('main','rewrite')]
    N=source('03')
    def sample(data,**kw):
        return next(q for q in data if all(q[k]==v for k,v in kw.items()))
    stems={i:sample(L,group=i)['prompt'].splitlines()[0] for i in ('main','rewrite')}
    end=sample(L,group='rewrite')['prompt'].splitlines()[-1]
    endings={(q['verb'],q['samedef']):q['prompt'].splitlines()[-1] for q in N}
    # Codes abc are adopt, explicit intact probability first, "no difference".
    def make(item,v,style,cost,group,src=None):
        if item.startswith('L'):
            p=sample(L,item=item,version=v,group='main')
            scale=10
        else:
            p=sample(N,item=item,version=v,group='main',d10=0)
            scale=1
        px=p['x'][0][0]*scale
        fx=p['x'][0][1]//10
        fy=p['y'][0][1]//10
        # cost is X mean loss minus Y mean loss, in tenths of a minute.
        assert (px*fx-cost*100)%fy==0
        py=(px*fx-cost*100)//fy
        assert 0<py<px<1000
        if style in ('R','D'):
            stem=stems['rewrite']
            last=end if style=='R' else end.replace('对你','')
            desc='first'
        else:
            stem=stems['main']
            a,b,c=style if style!='S' else '000'
            last=endings['adopt' if a=='1' else 'prefer','nodiff' if c=='1' else 'nopref']
            desc='explicit' if style=='S' else 'first' if b=='1' else 'implicit'
        xy='甲乙' if v<2 else '乙甲'
        options=['方案'+xy[0]+'，'+phrase(px,fx,desc),'方案'+xy[1]+'，'+phrase(py,fy,desc)]
        if v%2:options.reverse()
        prompt='\n'.join([stem,*options,last])
        r=dict(item=item,version=v,group=group,style=style,cost10=cost,X=xy[0],first='YX'[1-v%2],
               system=SYSTEM,prompt=prompt)
        r['payload_hash']=sha(payload(r))
        if src:
            r['source_seq']=src['seq']
            r['source_exact']=r['payload_hash']==src['payload_hash']
        return r
    anchor=[]; repeat=[]; blocks=[[] for _ in range(4)]
    for q in L:
        style='000' if q['group']=='main' else 'R'
        r=make(q['item'],q['version'],style,0,'anchor',q)
        assert r['source_exact']
        anchor.append(r)
        repeat.append(dict(r,group='Lrepeat'))
    for q in N:
        g=q['group']
        style='S' if g=='spell' else ''.join(str(int(q[k]==val)) for k,val in
              [('verb','adopt'),('order','noloss'),('samedef','nodiff')])
        r=make(q['item'],q['version'],style,-q['d10'],g,q)
        assert r['source_exact']==(q['order']=='loss')
        if g=='repeat':repeat.append(r)
        else:blocks[q['block']-1].append(r)
    for bank,i in product('LN',range(1,13)):
        item=f'{bank}{i:02}'
        styles=['D','111','000','R'] if bank=='L' else ['D','R']
        for s in styles:
            for c in ([0] if s in ('D','111') else [-10,-1,0,1,10]):
                if bank=='L' and s in ('000','R') and c==0:continue
                vs=list(range(4));rng.shuffle(vs)
                for k,v in enumerate(vs):blocks[k].append(make(item,v,s,c,'bridge'))
    out=[]
    for k,b in enumerate([anchor,*blocks,repeat]):
        rng.shuffle(b)
        for q in b:out.append(dict(seq=len(out)+1,block=k,**q))
    return out
def render():return b''.join(encode(q)+b'\n' for q in build())
if __name__=='__main__':
    p=BASE/'plan.jsonl'
    data=render()
    if p.exists():assert p.read_bytes()==data
    else:p.write_bytes(data)
    print(sha(data),Counter(q['group'] for q in build()),len(build()))
