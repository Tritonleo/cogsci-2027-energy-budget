"""Post-hoc format sensitivity. Does not modify primary strict scores."""
from design import ROOT,parse
from check import key,emit_csv
from summarize import interval,read_jsonl
from power import RUNS

def extract(s,raw,first):
    if not raw:
        return 'technical',None
    text=(raw['choices'][0]['message']['content'] or '').strip()
    if first and text:
        text=text.splitlines()[0].strip()
    return parse(s,text)

def summarize(size,run):
    stimuli=read_jsonl(ROOT/'results/design-v1.3/pilot.jsonl')
    replies=read_jsonl(ROOT/'results'/run/'responses.jsonl')
    pairs=list(zip(stimuli,replies,strict=True))
    metrics=[];effects=[];loss=[]
    for alt in (False,True):
        mode='first_line_only' if alt else 'strict'
        rows=[]
        for s,r in pairs:
            assert s['id']==r['id'] and s['seed']==r['seed']
            raw=r.get('raw')
            status,answer=extract(s,raw,alt)
            finish=raw['choices'][0]['finish_reason'] if raw else 'technical'
            rows.append(s|dict(status=status,answer=answer,finish=finish,
                               hit=answer==key(s),valid=status=='valid'))
        for kind in ['choice','A']:
            group=[r for r in rows if r['kind']==kind]
            val=[r for r in group if r['valid']]
            n=len(val)
            ok=sum(r['hit'] for r in val)
            missing=1-n/len(group)
            lo,hi=interval(ok,n) or (None,None)
            m=dict(size=size,mode=mode,kind=kind,total=len(group),valid=n,
                   missing_rate=missing,correct=ok,accuracy=ok/n if n else None,
                   wilson_low=lo,wilson_high=hi,
                   length_stop=sum(r['finish']=='length' for r in group),
                   invalid_length_stop=sum(r['finish']=='length' and not r['valid'] for r in group),
                   jia=None,yi=None,first=None,variable=None,yes=None,no=None)
            if kind=='choice':
                m.update(jia=sum((r['answer']=='variable')==(r['variable_label']=='甲') for r in val),
                         first=sum((r['answer']=='variable')==r['variable_first'] for r in val),
                         variable=sum(r['answer']=='variable' for r in val))
                m['yi']=n-m['jia']
            else:
                m['yes']=sum(r['answer']=='能' for r in val)
                m['no']=n-m['yes']
            metrics.append(m)
        for sigma,c in [(20,10),(30,5)]:
            groups={}
            for cond in ('N','C'):
                group=[r for r in rows if r['kind']=='choice' and r['condition']==cond
                       and r['sigma']==sigma]
                assert len(group)==36
                missed=sum(not r['valid'] for r in group)
                q=missed/36
                loss.append(dict(size=size,mode=mode,sigma=sigma,condition=cond,
                             missing=missed,scheduled=36,over_10pct=q>.1,
                             risk_empty_at_36_iid=1-(1-q**3)**(9*12)))
                z=[r for r in group if -c<r['s']<0]
                assert len(z)==12
                valid=sum(r['valid'] for r in z)
                x=sum(r['answer']=='variable' for r in z)
                groups[cond+'_n']=valid
                groups[cond+'_variable']=x
                groups[cond+'_lo']=x/12
                groups[cond+'_hi']=(x+12-valid)/12
            effects.append(dict(size=size,mode=mode,sigma=sigma,c=c,**groups,
                                D_low=groups['C_lo']-groups['N_hi'],
                                D_high=groups['C_hi']-groups['N_lo']))
    return metrics,effects,loss

def main():
    target=ROOT/'reports/pretests'
    target.mkdir(exist_ok=True)
    data=[summarize(size,run) for size,run in RUNS.items()]
    for idx,name in enumerate(('format_sensitivity','window_bounds','missing_by_condition')):
        emit_csv(target/(name+'.csv'),[row for sample in data for row in sample[idx]])

if __name__=='__main__':
    main()
