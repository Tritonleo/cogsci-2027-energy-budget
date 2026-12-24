"""Offline replay. Uses only deidentified final messages, never provider streams."""
from protocol import *
from statistics import median
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def writecsv(p,records):
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
def save(p,z):
    with p.open('x',encoding='utf-8') as f:json.dump(z,f,ensure_ascii=False,indent=2);f.write('\n')
def bill(records,receipt):
    verified=[x for x in records if x['finish']!='redacted']
    dollars=D(0)
    for x in verified:
        val=D(x['reported_usd'])
        dollars+=val
        assert settle('K',dict(models=[NAME],providers=[VENDOR],usage=dict(cost=str(val),prompt_tokens=x['input_tokens'],completion_tokens=x['output_tokens'])))==x['upper_micro']
        assert x['output_tokens']<=x['cap'] and x['finish'] in ('stop','length')
    cost=sum(x['upper_micro'] for x in records)
    held=sum(reserve(x['cap']) for x in records if x['finish']=='redacted')
    assert cost==receipt['upper_micro']<=receipt['peak_micro']<=receipt['limit_micro']==LIMIT
    assert len(verified)==receipt['verified']
    tokens=[r['reasoning_tokens'] for r in verified if r['reasoning_tokens'] is not None]
    return dict(reported_usd=str(dollars),reference_cny=round(float(dollars*D('7.1782')/D('1.0707')),6),upper_cny=cost/1e6,
       unknown_cny=held/1e6,peak_cny=receipt['peak_micro']/1e6,input_tokens=sum(x['input_tokens'] for x in verified),
       output_tokens=sum(x['output_tokens'] for x in verified),thinking_total=sum(tokens),thinking_median=median(tokens) if tokens else None,
       thinking_positive=sum(x>0 for x in tokens),thinking_reported=len(tokens),caps=dict(Counter(x['cap'] for x in records)))
import numpy as np
from verify import data
from itertools import product
DEST=ROOT/'reports/risk-05-kroles'
SOURCES=['free','random']
ROLES=['D','P']
KEYS=['K','DS','Q']
def compare():
    qs=verify()
    rec=wire.read(DEST/'final.jsonl')
    receipt=json.loads((DEST/'receipt.json').read_text())
    assert receipt['order']==digest(qs) and receipt['run']==RUN and receipt['held']==receipt['archived']==len(rec)==128
    assert (receipt['model'],receipt['endpoint'],receipt['provider'],receipt['effort'],receipt['no_tool_activity'])==(NAME,SLUG,VENDOR,'low',True)
    past={k:{r['ticket']:r for r in readcsv(ROOT/f'reports/risk-05-e2/replay/{k}-items.csv')} for k in KEYS[1:]}
    items=[]
    for q,a in zip(qs,rec,strict=True):
        t=q['original']
        assert a['ticket']==q['ticket'] and a['body']==seat(q,a['cap'])['body']
        assert a['finish']=='stop' or not a['final']
        x={k:v for k,v in q.items() if k not in ('messages','messages_sha256')}
        x['system'],x['text']=[m['content'] for m in q['messages']]
        x.update(finish=a['finish'],final=a['final'])
        sc=score(x['final'])
        x.update(K=sc['whole'],first=sc['first'],separate=sc['separate'],conflict=sc['conflict'],
                 bare=x['final'].strip() if x['final'].strip() in ('甲','乙') else '')
        for k in KEYS[1:]:
            d=past[k][t]
            assert d['module']=='core'
            if d['sent']!='True':
                assert k=='DS' and t=='E2-2239' and d['result']=='unsent' and not d['answer']
            assert all(d[c]==x[c] for c in ('group','cell','source','role','history'))
            assert [d['mean_leader'],d['variance_leader'],d['leader']]==[x['higher_mean'],x['higher_variance'],x['higher_success']]
            assert d['answer'] in ('甲','乙','') and (not d['answer'] or d['finish']=='stop')
            x[k]=d['answer']
            x[k+'_result']=d['result']
        x['match']=x['higher_variance'] if x['history']=='H' else ('乙' if x['higher_variance']=='甲' else '甲')
        x['listed_first']=next(l[2] for l in x['text'].splitlines() if l.startswith('方案'))
        m=data(dict(prompt=x['text']))
        for name in '甲乙':
            v=m[name][0]
            for i,label in enumerate(['success','mean','variance']):
                x[name+label]=round(float(v[i]),8)
        items.append(x)
    quality=dict(finish=dict(Counter(x['finish'] for x in items)),valid={k:sum(bool(x[k]) for x in items) for k in KEYS+['bare','first','separate']},
                 literal=dict(Counter(x['final'] for x in items)),conflicting_lines=sum(x['conflict'] for x in items))
    return items,quality,bill(rec,receipt)
def bounds(v,draws):
    v=np.asarray(v,float)
    n=len(v)
    loo=(v.sum(axis=0)-v)/(n-1)*100
    means=v[draws].mean(axis=1)*100
    return dict(pp=(v.mean(axis=0)*100).tolist(),CI975=[float(np.quantile(means[:,0],.0125)),float(np.quantile(means[:,1],.9875))],
                leave_one=[round(float(loo[:,0].min()),4),round(float(loo[:,1].max()),4)])
def sub(v,w):
    return np.asarray(v)-np.asarray(w)[:,::-1]
def split(xs,k,conditions):
    return {n:[sum(x[k]==x['higher_mean'] for x in xs if cond(x) and x[k]),sum(1 for x in xs if cond(x) and x[k])] for n,cond in conditions.items()}
def describe(rows,k,groups,draws,pairs):
    idx={(x['group'],x['source'],x['role'],x['history']):x for x in rows}
    result={}
    by={}
    for s,r in product(SOURCES,ROLES):
        c=s+'_'+r
        xs=[x for x in rows if (x['source'],x['role'])==(s,r)]
        ok=[x for x in xs if x[k]]
        changes=Counter()
        values=[]
        for g in groups:
            l,h=[idx[g,s,r,a] for a in 'LH']
            v=l['higher_variance']
            assert h['higher_variance']==v
            lo,hi=l[k],h[k]
            low=int(hi==v)-int(not lo or lo==v)
            high=int(not hi or hi==v)-int(lo==v)
            kind='missing' if low!=high else {-1:'reverse',0:'same',1:'forward'}[low]
            changes[kind]+=1
            values.append([low,high])
            if k in KEYS:pairs.append(dict(model=k,group=g,source=s,role=r,L=l['original'],H=h['original'],low=lo,high=hi,high_variance=v,change=kind,Wmin=low,Wmax=high))
        by[c]=np.array(values)
        summary=bounds(by[c],draws)
        n=16-changes['missing']
        result[c]=dict(valid=len(ok),missing=32-len(ok),high_mean=sum(x[k]==x['higher_mean'] for x in ok),
            high_success=sum(x[k]==x['higher_success'] for x in ok),high_variance=sum(x[k]==x['higher_variance'] for x in ok),
            matches=sum(x[k]==x['match'] for x in ok),jia=sum(x[k]=='甲' for x in ok),first_option=sum(x[k]==x['listed_first'] for x in ok),
            common_pairs=n,low_to_high=changes['forward'],high_to_low=changes['reverse'],same=changes['same'],incomplete=changes['missing'],
            complete_pp=round((changes['forward']-changes['reverse'])*100/n,4) if n else None,
            W_pp=summary['pp'],W=summary,screen=len(ok)>=30,
            high_variance_by_history={a:[sum(x[k]==x['higher_variance'] for x in ok if x['history']==a),sum(x['history']==a for x in ok)] for a in 'LH'},
            high_mean_among=split(xs,k,{'against_history':lambda x:x['match']!=x['higher_mean'],
                'with_history':lambda x:x['match']==x['higher_mean'],'against_success':lambda x:not x['success_mean_agree'],
                'with_success':lambda x:x['success_mean_agree'],'jia':lambda x:x['higher_mean']=='甲','yi':lambda x:x['higher_mean']=='乙',
                'listed_first':lambda x:x['higher_mean']==x['listed_first'],'listed_last':lambda x:x['higher_mean']!=x['listed_first']}))
    for a,b in [('free_D','random_D'),('free_P','free_D'),('random_P','random_D'),('free_P','random_P')]:
        z=a+'-'+b
        by[z]=sub(by[a],by[b])
        result[z]=bounds(by[z],draws)
    result['interaction']=bounds(sub(by['free_P-free_D'],by['random_P-random_D']),draws)
    for s in SOURCES:
        for conflict in [True,False]:
            tab=Counter()
            for g,h in product(groups,'LH'):
                p,d=[idx[g,s,r,h] for r in 'PD']
                if (p['match']!=p['higher_mean'])!=conflict:continue
                tab['missing' if not (p[k] and d[k]) else ''.join('M' if x[k]==x['higher_mean'] else 'O' for x in (p,d))]+=1
            assert sum(tab.values())==16
            result[s+('_conflict' if conflict else '_aligned')]=dict(tab)
    return result,by
def run(out):
    rows,quality,cost=compare()
    groups=sorted(set(x['group'] for x in rows))
    assert len(groups)==16
    draws=np.random.default_rng(512353).integers(len(groups),size=(50000,16))
    pairs=[]
    info={'quality':quality,'billing':cost}
    vectors={}
    for k in KEYS+['bare','first','separate']:
        if k not in KEYS and all(x[k]==x['K'] for x in rows):
            info[k]={'same_as':'K'}
        else:info[k],vectors[k]=describe(rows,k,groups,draws,pairs)
    old=json.loads((DRAFT/'old-only.json').read_text())
    for k in KEYS[1:]:
        for c in ['free_D','free_P','random_D','random_P']:
            for t,val in old[k][c].items():assert info[k][c][t]==val
        info['K-minus-'+k]={c:bounds(sub(vectors['K'][c],vectors[k][c]),draws) for c in vectors[k]}
        info['agreement-'+k]={}
        for s,r in product(SOURCES,ROLES):
            xs=[x for x in rows if (x['source'],x['role'])==(s,r) and x['K'] and x[k]]
            info['agreement-'+k][s+'_'+r]=[sum(x[k]==x['K'] for x in xs),len(xs)]
    out.mkdir(exist_ok=False,parents=True)
    writecsv(out/'items.csv',rows)
    writecsv(out/'pairs.csv',pairs)
    save(out/'summary.json',info)
    template=(HERE/'viewer.html').read_text()
    (out/'Kimi.html').write_text(template.replace('ROWS_HERE',json.dumps(rows,ensure_ascii=False).replace('<',r'\u003c')))
    print(quality,cost)
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else DEST/'replay')
