"""Offline reproduction from deidentified choices. Uses the frozen estimators and keeps secondary analyses separate."""
from compare import *
from verify import data
from statistics import median
from math import sqrt
import html
DEST=ROOT/'reports/risk-05-ke1'
MODELS=('K','DS','Q')
def save(path,z):
    with path.open('x') as f:json.dump(z,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def table(path,rows):
    labels=list(dict.fromkeys(k for x in rows for k in x))
    with path.open('x',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=labels,lineterminator='\n')
        w.writeheader();w.writerows(rows)
def bill(qs,records,receipt):
    assert receipt['run']==RUN and receipt['order']==order(qs) and receipt['model']==MODEL
    assert receipt['held']==receipt['archived']==len(qs)==len(records)==N
    assert receipt['limit_micro']==LIMIT and receipt['upper_micro']<=receipt['peak_micro']<=LIMIT
    assert receipt['requested_reasoning_effort']=='low' and receipt['region']=='CN'
    unknown=upper_sum=estimated=0
    tokens=Counter()
    reason=[]
    for q in qs:
        r=records[q['ticket']]
        assert r['sent'] and r['sha256']==q['sha256'] and r['run_id']==RUN
        if r['finish']=='error':
            unknown+=HOLD
            assert r['upper_micro']==HOLD and not r['answer']
        else:
            assert r['finish'] in ('length','stop')
            assert 0<r['i']<=4096 and 0<r['o']<=MAX and 0<=r['cached']+r['written']<=r['i']
            assert r['upper_micro']==13*r['i']+68*r['o']
            assert r['tenths_micro']==r['upper_micro']*10-117*r['cached']
            estimated+=r['tenths_micro']
            tokens.update({t:r[t] for t in ('i','o','cached','written')})
            if r.get('thinking') is not None:reason.append(r['thinking'])
        upper_sum+=r['upper_micro']
    assert receipt['verified']+unknown//HOLD==N
    assert receipt['held_unknown_micro']==unknown and receipt['estimate_tenths_micro']==estimated
    assert receipt['upper_micro']==upper_sum
    return dict(provider_usage_estimate_cny=estimated/1e7,unknown_cny=unknown/1e6,
                upper_cny=upper_sum/1e6,peak_cny=receipt['peak_micro']/1e6,
                tokens=dict(tokens),finish=dict(Counter(x['finish'] for x in records.values())),
                thinking_usage_supplied=len(reason),thinking_sum=sum(reason),thinking_median=median(reason) if reason else None,
                outputs=dict(Counter(e.classify(x) for x in records.values())))
def properties(q):
    if q['role']=='U':return {}
    m=data(q)
    # S is the probability of passing the stated threshold even in the record-only condition.
    lead=max(m,key=lambda k:m[k][0][0])
    j=int(q['condition']=='M')
    details=dict(easy=lead,first=next(iter(m)),cut=int(re.search(r'达到或超过(\d+)',q['prompt'])[1]))
    for v in '甲乙':
        a=m[v]
        details[v+'_pass_pct']=int(a[0][0]*100)
        details[v+'_mu']=float(a[j][1])
        details[v+'_var']=float(a[j][2])
        details[v+'_sd']=round(sqrt(float(a[j][2])),4)
        details[v+'_if_pass']=round(float(a[0][1]/a[0][0]),6)
    details['calmer']=min(m,key=lambda k:m[k][j][2])
    details['higher_mean']='' if m['甲'][j][1]==m['乙'][j][1] else max(m,key=lambda k:m[k][j][1])
    return details
def join(plan,replies):
    keys={q['id']:t for t,q in plan.items()}
    rows=[]
    for t,q in plan.items():
        x=dict(ticket=t,group=q['menu'],module=q['module'],source=q['source'],history=q['history'],
               condition=q['condition'],cell=q['cell'],role=q['role'],correct=q.get('correct',''),
               repeat_of=keys[q['repeat_of']] if q.get('repeat_of') else '')
        for m in MODELS:
            y=e.classify(replies[m][t])
            x[m]=y if y in ('甲','乙') else ''
            x[m+'_status']='valid' if x[m] else y
        x.update(properties(q))
        x['system']=q['system']
        x['prompt']=q['prompt']
        x['K_final']=replies['K'][t]['answer']
        rows.append(x)
    return rows
def label(x,m):
    if not x[m]:return '?'
    return 'S' if x[m]==x['easy'] else 'O'
def stratify(xs,m):
    out=dict()
    for cond in ('F','M'):
        z=[x for x in xs if x['condition']==cond and x[m]]
        out[cond]=dict(valid=len(z),easy=sum(label(x,m)=='S' for x in z),
            calmer=sum(x[m]==x['calmer'] for x in z),
            match_spread=sum((x[m]==x['calmer'])==(x['history']=='L') for x in z),
            jia=sum(x[m]=='甲' for x in z),first=sum(x[m]==x['first'] for x in z),
            L=[sum(label(x,m)=='S' for x in z if x['history']=='L'),sum(x['history']=='L' for x in z)],
            H=[sum(label(x,m)=='S' for x in z if x['history']=='H'),sum(x['history']=='H' for x in z)])
    return out
def gap(xs,m):
    assert len(xs)==128
    groups=sorted({x['group'] for x in xs})
    assert len(groups)==32
    def value(x,lower):
        if x[m]:return int(x[m]==x['easy'])
        return int((x['history']=='H')==lower)
    def b(part):
        return [sum((1 if x['history']=='L' else -1)*value(x,low) for x in part)/2 for low in (True,False)]
    return score.summarize([b([x for x in xs if x['group']==g]) for g in groups])
def contrasts(rows,k,groups):
    idx={(x['group'],x['role'],x['source'],x['condition'],x['cell'],x['history']):x for x in rows if x['module']=='core'}
    assert len(idx)==1024
    rr=[]
    roles=defaultdict(Counter)
    sources=defaultdict(Counter)
    history=defaultdict(Counter)
    signatures=defaultdict(Counter)
    for g,r,s,f in product(groups,'DP',('free','random'),'FM'):
        y={(v,h):idx[g,r,s,f,v,h] for v,h in product('CR','LH')}
        key=f'{s}_{r}_{f}'
        chars=''.join(label(y[v,h],k) for v in 'CR' for h in 'LH')
        signatures[key][chars]+=1
        for v in 'CR':
            history[key+'_'+v][label(y[v,'L'],k)+label(y[v,'H'],k)]+=1
        for (v,h),x in y.items():
            if r=='P':
                z=idx[g,'D',s,f,v,h]
                code=label(x,k)+label(z,k)
                roles[f'{s}_{f}_{h}_{v}'][code]+=1
                roles[f'{s}_{f}'][code]+=1
            if s=='free':
                z=idx[g,r,'random',f,v,h]
                sources[f'{r}_{f}_{h}'][label(x,k)+label(z,k)]+=1
        rr.append(dict(model=k,group=g,role=r,source=s,condition=f,signature=chars,**{v+h:y[v,h]['ticket'] for v,h in product('CR','LH')}))
    subsets={}
    for r,s in product('DP',('free','random')):
        xs=[x for x in idx.values() if x['source']==s and x['role']==r]
        z=stratify(xs,k)
        for f in 'FM':
            z[f]['history_gap']=gap([x for x in xs if x['condition']==f],k)
        subsets[f'{s}_{r}']=z
    # Compare original and repeated answers only within the four groups selected for repetition.
    t={x['ticket']:x for x in rows}
    copies=defaultdict(Counter)
    repgroups=set()
    for x in rows:
        if x['module']!='repeat':continue
        a=t[x['repeat_of']]
        repgroups.add(a['group'])
        assert x['prompt']==a['prompt'] and a['module']=='core' and int(x['ticket'][3:])-int(a['ticket'][3:])>128
        code='missing' if not (x[k] and a[k]) else 'same' if a[k]==x[k] else 'changed'
        for name in ['all',x['source']+'_'+x['role']+'_'+x['condition'],x['role']+'_'+x['condition']]:copies[name][code]+=1
    assert len(repgroups)==4
    return dict(strata=subsets,role_changes=roles,source_changes=sources,history_changes=history,
                signatures=signatures,repeat_groups=sorted(repgroups),retest=copies),rr
def gate(summary):
    z=summary['frozen']
    h1=not z['descriptive_only'] and z['positive_interval']
    h1b=h1 and not z['source_descriptive_only'] and z['source']['D']['A']['sensitivity_interval'][0]>0
    return dict(T1_eligible=not z['descriptive_only'],T1_pass=h1,A_eligible=h1 and not z['source_descriptive_only'],
                A_pass=h1b,arithmetic=z['arithmetic_gate'],both_directions=z['D']['positive_both_histories_F'],
                bidirectional=z['bidirectional_support_within_config'],source_reading=z['source_reading_gate'],
                evidence_of_source=z['stronger_source_claim_within_config'])
def run(root,out,template):
    qs=verify()
    plan=e.schedule(1)
    replies={}
    info={}
    for k in MODELS:
        f=(root if k=='K' else root/'history')/(k+'-scoring.jsonl')
        _,replies[k]=e.verified_responses(f,plan)
        info[k]=assess(f)
    receipt=json.loads((root/'receipt.json').read_text())
    info['billing']=bill(qs,replies['K'],receipt)
    info['sequence']=gate(info['K'])
    rows=join(plan,replies)
    groups=sorted({x['group'] for x in rows})
    pairs=[]
    for k in MODELS:
        v,blocks=contrasts(rows,k,groups)
        f=info[k]['frozen']
        assert sum(v['retest']['all'].values())==128
        assert v['retest']['all']['changed']==f['repeats'].get('changed',0)
        assert v['retest']['all']['same']==f['repeats'].get('unchanged',0)
        info[k]['supplement']=v
        pairs.extend(blocks)
    info['same_item']={m:{} for m in ('DS','Q')}
    for m,r,s,f in product(('DS','Q'),'PD',('free','random'),'FM'):
        sel=[x for x in rows if x['module']=='core' and x['role']==r and x['source']==s and x['condition']==f and x[m] and x['K']]
        info['same_item'][m][f'{s}_{r}_{f}']=[sum(x[m]==x['K'] for x in sel),len(sel)]
    out.mkdir(parents=True,exist_ok=False)
    save(out/'summary.json',info)
    table(out/'items.csv',rows)
    table(out/'patterns.csv',pairs)
    viewer=template.read_text().replace('INSERT_ROWS',json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    (out/'Kimi-E1.html').write_text(viewer)
    print(info['billing'],info['sequence'])
if __name__=='__main__':run(DEST,Path(sys.argv[1]) if len(sys.argv)>1 else DEST/'replay',Path(__file__).with_name('viewer.html'))
