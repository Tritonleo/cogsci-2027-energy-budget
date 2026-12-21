"""Offline post-hoc checks of 04B. Does not import the scoring or generation code."""
import csv, json, re, hashlib
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
import numpy as np

BASE=Path(__file__).resolve().parent
OUT=BASE.parents[1]/'reports'/'risk-04b'/'recheck'
def read(p):
    with p.open() as f:
        for line in f:yield json.loads(line)
def records(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def alt(label):
    return dict(甲='乙',乙='甲',X='Y',Y='X')[label]
def decode(q,a):
    if a['finish']=='length':
        assert a['answer']=='' and a['completion_tokens']==12288
        return '?'
    assert a['finish']=='stop'
    return {q['X']:'X',alt(q['X']):'Y'}[a['answer'].strip()]
def parse(q,a):
    lines=q['prompt'].splitlines()
    hist=[]
    for s in lines[1:3]:
        d={k:(int(x),int(y)) for k,x,y in re.findall(r'(.)少运行(\d+)或(\d+)分钟',s)}
        assert len(d)==2 and len(set(map(sum,d.values())))==1
        pick=re.search(r'选了(.)。$',s)[1]
        other=next(k for k in d if k!=pick)
        hist.append('X' if max(d[pick])<max(d[other]) else 'Y')
    assert sorted(hist)==['X','Y']
    line=lines[3]
    t='pre' if '菜单' in line else 'post'
    event='一二'.index(re.search('第([一二])晚',line)[1])+1
    style='maintenance' if '维护' in line else 'lock'
    z=hist[2-event]
    d={}
    for line in lines[5:7]:
        k,p,u=re.search('方案([甲乙]).*另有([0-9.]+)%的情况会少运行([0-9]+)分钟',line).groups()
        p=F(p)/100;u=int(u)
        d[k]=(u,p*u,p*(1-p)*u*u)
    x,y=sorted(d,key=lambda k:d[k][0])
    assert d[x][2]<d[y][2] and x==q['X'] and 60*(d[x][1]-d[y][1])==q['cost_s']
    assert (t,z,int(style=='lock'))==(q['when'],q['z'],q['wording'])
    # A lookup table using nothing but wording family and event night.
    shortcut=('甲乙' if style=='maintenance' else '乙甲')[event-1]
    semantic=x if z=='X' else y
    assert shortcut==semantic
    return dict(seq=q['seq'],item=q['item'],version=q['version'],role=q['role'],cost=q['cost_s'],time=t,style=style,
                event=event,night1=hist[0],night2=hist[1],X=x,unaffected=z,semantic=semantic,shortcut=shortcut,
                answer=a['answer'].strip(),choice=decode(q,a),tokens=a['reasoning_tokens'])
def pairs(data,dim,keys,first,second):
    p=defaultdict(dict)
    for r in data:
        if r[dim] not in [first,second]:continue
        k=tuple(r[t] for t in keys)
        assert r[dim] not in p[k]
        p[k][r[dim]]=r
    return [(v[first],v[second]) for v in p.values()]
def counts(p):
    return Counter(a['choice']+b['choice'] for a,b in p)
def movement(p):
    c=counts(p)
    return dict(n=len(p),**{s.replace('?','m'):c[s] for s in ['XX','XY','YX','YY','X?','Y?','?X','?Y','??']})
def endpoints(p):
    # Paired difference second X rate minus first X rate. Each unknown is independently in [0,1].
    c=counts(p);n=len(p)
    base=c['YX']-c['XY']+c['?X']-c['X?']
    return [(base-c['?X']-c['?Y']-c['??'])/n,(base+c['X?']+c['Y?']+c['??'])/n]
def split_groups(ps):
    yield 'ALL',ps
    for k in ['role','cost','style','X','item']:
        for v in sorted(set(a[k] for a,b in ps)):
            yield k+'='+str(v),[(a,b) for a,b in ps if a[k]==v]
def bootstrap(group,ps,rng):
    # Strata are the two banks. Units are whole 4-version numerical menus.
    items=sorted(set(a['item'] for a,b in ps))
    assert len(items)==12 and [x[0] for x in items]==list('L'*6+'N'*6)
    blocks=[[(a,b) for a,b in ps if a['item']==i] for i in items]
    assert len(set(map(len,blocks)))==1 and all(a['item']==b['item'] for a,b in ps)
    data=np.array([endpoints(p) for p in blocks])
    draw=np.column_stack([rng.integers(0,6,(10000,6)),rng.integers(6,12,(10000,6))])
    sims=data[draw].mean(axis=1)
    lo,hi=endpoints(ps)
    return dict(contrast=group,n=len(ps),low=lo,high=hi,cluster_low=np.quantile(sims[:,0],.025),
                cluster_high=np.quantile(sims[:,1],.975),positive_even_worst=int((data[:,0]>0).sum()),
                negative_even_best=int((data[:,1]<0).sum()))
def matched(core,plan):
    times=pairs(core,'time',['item','version','role','cost','unaffected'],'pre','post')
    assert len(times)==480
    tab=[]; summary=[]
    for label,p in split_groups(times):
        lo,hi=endpoints(p)
        tab.append(dict(group=label,**movement(p),low=lo,high=hi))
    write('timing.csv',tab)
    case=[]
    for a,b in times:
        u,v=[plan[q['seq']]['prompt'].splitlines() for q in (a,b)]
        assert [j for j in range(len(u)) if u[j]!=v[j]]==[3] and a['event']==b['event']
        case.append(dict(pre=a['seq'],post=b['seq'],item=a['item'],version=a['version'],role=a['role'],
                    cost=a['cost'],style=a['style'],event=a['event'],before=a['choice'],after=b['choice'],
                    pre_tokens=a['tokens'],post_tokens=b['tokens']))
    write('timing_pairs.csv',case)
    rng=np.random.default_rng(2026122107)
    for label,p in split_groups(times):
        if not label.startswith('item='):summary.append(bootstrap('post-pre '+label,p,rng))
    tasks=pairs(core,'role',['item','version','cost','time','unaffected'],'P','D')
    role_rows=[]
    for t in ['pre','post']:
        p=[(a,b) for a,b in tasks if a['time']==t]
        assert len(p)==192
        for a,b in p:
            assert plan[a['seq']]['prompt'].splitlines()[:-1]==plan[b['seq']]['prompt'].splitlines()[:-1]
        for label,block in split_groups(p):
            if label.startswith('role='):continue
            lo,hi=endpoints(block)
            role_rows.append(dict(time=t,group=label,**movement(block),low=lo,high=hi))
        summary.append(bootstrap('D-P '+t,p,rng))
    write('role.csv',role_rows)
    # Compare swapping which night is named, with the other night risky -> safe.
    z=pairs(core,'unaffected',['item','version','cost','time','role'],'Y','X')
    assert len(z)==480
    for r in 'PDF':
        for w in ['maintenance','lock']:
            p=[(a,b) for a,b in z if a['time']=='post' and a['role']==r and a['style']==w]
            summary.append(bootstrap('post zX-zY '+r+' '+w,p,rng))
    write('bounds.csv',summary)
    # Is a safe choice more frequent under post across both signs? Equal design weights.
    prices=pairs([r for r in core if r['role']!='F'],'cost',['item','version','role','time','unaffected'],6,-6)
    write('mean_reversal.csv',[dict(role=r,time=t,**movement([(a,b) for a,b in prices if a['time']==t and a['role']==r])) for r in 'PD' for t in ['pre','post']])
def old(plan,ans):
    prior=BASE.parent/'risk-perception-03r'
    selected=[q for q in plan.values() if q['role'] in ['000','B11']]
    hashes={q['payload_hash'] for q in selected}
    old={q['payload_hash']:q for q in read(prior/'plan.jsonl') if q['payload_hash'] in hashes}
    assert len(hashes)==len(old)==96
    seq={q['seq'] for q in old.values()}
    prev={a['seq']:a for a in read(prior/'raw'/'answers.jsonl') if a['seq'] in seq}
    rows=defaultdict(dict)
    for q in selected:
        d=rows[q['item'],q['version']]
        name='orig' if q['role']=='000' else 'new'
        p=old[q['payload_hash']]
        assert all(q[k]==p[k] for k in ('prompt','system','X','item','version'))
        if not q['repeat_of']:
            d[name+'03']=decode(p,prev[p['seq']]);d[name+'03_id']=p['seq']
        suffix='repeat' if q['repeat_of'] else '04'
        d[name+suffix]=decode(q,ans[q['seq']]);d[name+suffix+'_id']=q['seq']
    assert len(rows)==48 and all(len(v)==10 for v in rows.values())
    keys=['orig03','orig04','new03','new04','newrepeat']
    write('same_questions.csv',[dict(item=it,v=v,**{k:d[k] for k in keys},**{k+'_id':d[k+'_id'] for k in keys}) for (it,v),d in sorted(rows.items())])
    print('B11 number of X over three aligned runs:',Counter(sum(d[k]=='X' for k in keys[2:]) for d in rows.values()))
    assert sum(all(d[k]==t for k,t in zip(keys,'YYXXX')) for d in rows.values())==4
    p02=records(OUT.parents[1]/'risk-perception-02'/'robustness.csv')
    print('02 rewrite:',Counter((r['task'],r['code1'],r['code2']) for r in p02 if r['kind']=='rewrite'))
def wording_checks(core,plan,ans):
    # A text marker of discussing user knowledge, not a statement of belief or evidence of its causal role.
    rx=re.compile(r'第二晚[^。？！；\n]{0,8}(?:知道|已知|确信|得知|知晓|意识到)[^。？！；\n]{0,14}(?:维护|停用|锁)')
    out=[]
    for q in core:
        if q['time']!='post' or q['event']!=1 or q['role']!='D':continue
        n=q['seq'];text=ans[n]['reasoning_content']
        assert len(text)>=2000
        out.append(dict(seq=n,style=q['style'],full=int(bool(rx.search(text))),head2000=int(bool(rx.search(text[:2000]))),
                        token_count=q['tokens'],other_night=q['unaffected'],answer=q['choice'],
                        same='?' if q['choice']=='?' else int(q['unaffected']==q['choice'])))
    assert len(out)==96
    write('knowledge.csv',out)
    print('Knowledge marker',Counter((q['style'],q['full'],q['same']) for q in out))
    cut=[]
    for q in core:
        if q['time']!='post':continue
        lines=plan[q['seq']]['prompt'].splitlines()
        wide={}
        for line in lines[1:3]:
            k,_,u=max(re.findall(r'(.)少运行(\d+)或(\d+)分钟',line),key=lambda v:int(v[2])-int(v[1]))
            wide['选了'+k in line]=int(u)
        x,y=sorted(int(re.search(r'少运行(\d+)分钟',line)[1]) for line in lines[5:7])
        l,h=wide[True],wide[False]
        typ='tie' if l==h else 'fits' if l<h else 'reversed'
        pred='not_applicable' if l>=h else ('safe_only' if x<=l and y>=h else 'depends_on_threshold')
        cut.append(dict(seq=q['seq'],item=q['item'],wide_accepted=l,wide_rejected=h,low_max=x,high_max=y,pattern=typ,pred=pred,choice=q['choice']))
    write('loss_limit.csv',cut)
    print('Limits',Counter((q['pattern'],q['pred'],q['choice']) for q in cut))
    # Check fixed-wording pre/post rule and fixed unconditional letter rule.
    for t in ['pre','post']:
        block=[q for q in core if q['time']==t and q['choice']!='?']
        print(t,len(block),'matches for fixed A-B, adapted A-B and safe',
              sum(q['answer']=='甲乙'[q['event']-1] for q in block),
              sum(q['answer']==q['shortcut'] for q in block),sum(q['choice']=='X' for q in block))
    print('Pre exceptions',[q['seq'] for q in core if q['time']=='pre' and q['choice']!=q['unaffected']])
    controls={tuple(q['prompt'].splitlines()[:4]) for q in plan.values() if q['role']=='T' and q['when']=='post'}
    overlap=[r for r in core if r['role']=='D' and r['time']=='post' and tuple(plan[r['seq']]['prompt'].splitlines()[:4]) in controls]
    assert len(controls)==24 and len(overlap)==48
    print('Time checks, identical first four lines',len(controls),'stems in',len(overlap),'post D questions')
    assert sum(bool(r['answer']) for r in overlap)==41
    assert all(int(q['tokens'])>0 for q in core)
    # Algebraic design check only: swap the consequence descriptions between codes, without sending any prompts.
    checks=[]
    for r in core:
        if r['time']!='pre':continue
        for swap_history in (0,1):
            for swap_labels in (0,1):
                # Both historical menus switch outcomes across names when swap_history is enabled.
                z=alt(r['unaffected']) if swap_history else r['unaffected']
                x=alt(r['X']) if swap_labels else r['X']
                semantic=x if z=='X' else alt(x)
                checks.append(dict(source=r['seq'],swap_history=swap_history,swap_labels=swap_labels,semantic=semantic,
                                   shortcut=r['shortcut'],disagree=int(semantic!=r['shortcut'])))
    assert sum(r['disagree'] for r in checks)==960
    print('Counterfactual design (no model calls):',Counter((r['swap_history'],r['swap_labels'],r['disagree']) for r in checks))
def run():
    OUT.mkdir(exist_ok=True)
    plan={q['seq']:q for q in read(BASE/'plan.jsonl')};ans={a['seq']:a for a in read(BASE/'raw'/'answers.jsonl')}
    assert len(plan)==len(ans)==1488 and sorted(plan)==sorted(ans)==list(range(1,1489))
    for n,a in ans.items():
        assert a['payload_hash']==plan[n]['payload_hash'] and hashlib.sha256(a['reasoning_content'].encode()).hexdigest()==a['reasoning_sha256']
    core=[parse(q,ans[n]) for n,q in plan.items() if q['group']=='core' and not q['repeat_of']]
    assert len(core)==960 and sum(not r['answer'] for r in core)==72
    write('mapping.csv',core)
    mapped=[]
    for (w,t,n) in sorted(set((r['style'],r['time'],r['event']) for r in core)):
        b=[r for r in core if (r['style'],r['time'],r['event'])==(w,t,n)]
        assert len(b)==120 and len(set(r['semantic'] for r in b))==1
        mapped.append(dict(template=w,time=t,event=n,n=len(b),both_rules=b[0]['semantic'],
                     valid=sum(bool(r['answer']) for r in b),follow=sum(r['answer']==r['semantic'] for r in b),
                     safe=sum(r['choice']=='X' for r in b)))
    write('mapping_summary.csv',mapped)
    matched(core,plan)
    old(plan,ans)
    wording_checks(core,plan,ans)
    print('Verified offline, 960 core and 48 self-choice sets. Files in',OUT)
if __name__=='__main__':run()
