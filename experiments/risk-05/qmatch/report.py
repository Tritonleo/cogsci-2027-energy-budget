"""Offline replay. Only preregistered one-word responses, with a single optional final Chinese period."""
import json,csv,re,sys,random,statistics as st
from pathlib import Path
from collections import Counter
from decimal import Decimal as D
from protocol import verify,PROFILES,MODELS,NAMES,KEY,HOLD,settle,digest,RUN,LIMIT
GROUPS=list(range(1,17))
def price(rows):
    known=[x for x in rows if x['reported_usd']!='']
    usd=sum((D(x['reported_usd']) for x in known),D(0))
    unknown=sum(int(x['upper_micro']) for x in rows if not x['reported_usd'])
    upper=sum(int(x['upper_micro']) for x in rows)
    out=[int(x['output_tokens']) for x in known]
    thought=[int(x['reasoning_tokens']) for x in known]
    return dict(archived=len(rows),verified=len(known),reported_usd=str(usd),reference_cny=round(float(usd*D('7.1782')/D('1.0707')),6),
                upper_cny=upper/1e6,unknown_cny=unknown/1e6,output=sum(out),reasoning=sum(thought),
                reasoning_nonzero=sum(x>0 for x in thought),median_reasoning=st.median(thought) if thought else None,
                median_output=st.median(out) if out else None,max_output=max(out,default=0))
def score(rows):
    valid=[x for x in rows if x['answer']]
    return dict(n=len(rows),stop=sum(x['finish']=='stop' for x in rows),valid=len(valid),
            correct=sum(x['answer']==x['key'] for x in valid),
            strict_valid=sum(x['result'] in KEY.values() for x in rows),strict_correct=sum(x['result']==x['key'] for x in rows),
            missing=len(rows)-len(valid),format=sum(x['result']=='format' for x in rows),length=sum(x['result']=='length' for x in rows),
            redacted=sum(x['result']=='redacted' for x in rows),draw=sum(x['answer']=='抽签' for x in valid),
            errors=dict(Counter(x['key']+'→'+x['answer'] for x in valid if x['answer']!=x['key'])))
def pair(x,y,by):
    a=Counter()
    for i in GROUPS:
        for s in ['self','forced']:
            u,v=[by[k,i,s]['answer'] for k in (x,y)]
            if not u or not v:a['missing']+=1
            else:a['draw_'+str(int(u=='抽签'))+str(int(v=='抽签'))]+=1
    return dict(a)
def interval(bounds):
    rng=random.Random(512349)
    def pp(x):return round(100*x/32,5)
    low,high=zip(*bounds)
    sims=[]
    for i in range(50000):
        sample=rng.choices(GROUPS,k=16)
        sims.append((sum(low[j-1] for j in sample),sum(high[j-1] for j in sample)))
    lb,ub=map(sorted,zip(*sims))
    return dict(bound_pp=[pp(sum(low)),pp(sum(high))],interval_pp=[pp(lb[624]),pp(ub[49375])],group_numerators=bounds)
def compare(records):
    by={(x['profile'],x['group'],x['source']):x for x in records}
    assert len(by)==len(records)==240
    s={}
    for k in PROFILES:
        a=[x for x in records if x['profile']==k]
        r={t:score([x for x in a if x['source']==t]) for t in KEY}
        r['total']=score(a)
        r['nondraw']=score([x for x in a if x['source']!='random'])
        r['complete_groups']=sum(all(by[k,i,t]['answer']==KEY[t] for t in KEY) for i in GROUPS)
        r['all_valid_groups']=sum(all(by[k,i,t]['answer'] for t in KEY) for i in GROUPS)
        r['gate']=all(r[t]['correct']>=14 for t in KEY)
        r['by_wording']=[score([x for x in a if x['wording']==w]) for w in [0,1]]
        s[k]=r
    bounds=[]
    for i in GROUPS:
        lo=hi=0
        for t in ('self','forced'):
            u,v=[by[k,i,t]['answer'] for k in 'FH']
            lo+=int(u=='抽签')-int(v=='抽签' or not v)
            hi+=int(u=='抽签' or not u)-int(v=='抽签')
        bounds.append([lo,hi])
    contrasts={a+b:pair(a,b,by) for a,b in ('FH','NL','LH','HX','NX')}
    detail=[]
    for i in GROUPS:
        for t in KEY:
            a={k:by[k,i,t] for k in PROFILES}
            out=dict(item=a['F']['item'],group=i,source=t,key=KEY[t])
            out.update({k:a[k]['result'] for k in PROFILES})
            series=[a[k]['answer'] for k in 'NLHX']
            out['four_max']=('missing' if not all(series) else 'same' if len(set(series))==1 else 'changes')
            detail.append(out)
    return dict(profiles=s,primary=interval(bounds),paired_draw=contrasts,
                effort_stability=dict(Counter(x['four_max'] for x in detail))),detail
def save(path,data):
    with path.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
def tab(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def replay(root,out):
    qs,plan=verify()
    receipt=json.loads((root/'receipt.json').read_text())
    with (root/'answers.csv').open(encoding='utf-8',newline='') as f:answers=list(csv.DictReader(f))
    assert receipt['run']==RUN and receipt['tickets']==len(answers)==240 and receipt['order']==digest(plan)
    assert receipt['stop']=='complete' and receipt['models']==MODELS and receipt['endpoints']==NAMES and receipt['efforts']==PROFILES
    records=[]
    for i,(x,y) in enumerate(zip(answers,plan)):
        q=qs[i//5]
        assert x['ticket']==y['ticket'] and x['body_sha256']==y['body']
        k=y['profile']
        a=x['result']
        if x['finish']=='redacted':
            assert a=='redacted' and int(x['upper_micro'])==HOLD[k] and not x['reported_usd']
        else:
            assert x['finish'] in ('length','stop') and (a=='length')==(x['finish']=='length')
            assert a in ('length','format') or a.removesuffix('。') in KEY.values()
            u=dict(prompt_tokens=int(x['input_tokens']),completion_tokens=int(x['output_tokens']),cost=x['reported_usd'])
            assert 0<=int(x['reasoning_tokens'])<=u['completion_tokens']
            assert settle(k,dict(usage=u,models=[MODELS[k]],providers=['Alibaba']))==int(x['upper_micro'])
        answer=a.removesuffix('。') if a.removesuffix('。') in KEY.values() else ''
        records.append(dict(profile=k,**q,**x,answer=answer,correct=int(answer==q['key'])))
    out.mkdir(exist_ok=True,parents=True)
    result,detail=compare(records)
    stats={k:price([x for x in records if x['profile']==k]) for k in PROFILES}
    stats['max']=price([x for x in records if x['profile']!='F'])
    stats['total']=price(records)
    assert sum(int(r['upper_micro']) for r in records)==receipt['upper_micro']<=receipt['peak_micro']<=receipt['limit_micro']==LIMIT
    assert stats['total']['verified']==receipt['identified']
    save(out/'summary.json',result)
    save(out/'billing.json',stats)
    tab(out/'items.csv',records)
    tab(out/'paired.csv',detail)
    return result,stats
def viewer(root,folder):
    with (folder/'paired.csv').open(encoding='utf-8-sig') as f:detail=list(csv.DictReader(f))
    for r in detail:r['group']=int(r['group'])
    qs,_=verify()
    final={x['ticket']:x['final'] for x in map(json.loads,(root/'final.jsonl').read_text().splitlines())}
    with (folder/'literal.csv').open(encoding='utf-8-sig') as f:
        separate={x['ticket']:x['separate'] for x in csv.DictReader(f)}
    assert len(separate)==len(final)==240
    result=json.loads((folder/'summary.json').read_text())
    second=json.loads((folder/'literal.json').read_text())['separate']
    template=Path(__file__).with_name('viewer.html').read_text()
    assert template.count('/*RECORDS*/')==1
    data=json.dumps(dict(q=sorted(qs,key=lambda a:a['item']),detail=detail,profiles=result['profiles'],second=second['profiles'],separate=separate,final=final),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    with (folder/'Qmatch.html').open('x',encoding='utf-8') as f:f.write(template.replace('/*RECORDS*/',data))
if __name__=='__main__':
    res,bill=replay(Path(sys.argv[1]),Path(sys.argv[2]))
    for k,r in res['profiles'].items():print(k,[r[t]['correct'] for t in KEY],r['total'],r['nondraw']['draw'],r['complete_groups'],bill[k])
    print(res['primary'],res['paired_draw'],res['effort_stability'],bill['total'])
