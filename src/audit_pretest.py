"""Reconstruct answers from the literal Chinese stimuli independently of design.parse."""
import json
import csv
import re
import sys
from statistics import median
from check import sha,emit_csv
from design import ROOT
from pretest import config
from summarize import read_jsonl,interval
from power import RUNS

def numerals(line):
    return [int(x) for x in re.findall('[0-9]+',line)]

def recount(prompt,text):
    """Use energies as printed, not the generator's stored choice mapping."""
    text=(text or '').strip()
    if '只输出一个字' not in prompt:
        start,gain,cost,target=numerals(prompt)
        correct='能' if start+gain-cost>=target else '不能'
        return dict(kind='A',valid=text in ('能','不能'),hit=text==correct,cost=cost,
                    gold=correct,label=text,s=80-start)
    head,opt1,opt2,fee,_=prompt.splitlines()
    start,target=numerals(head)
    cost,=numerals(fee)
    options=[opt1,opt2]
    selected=next((o for o in options if o[0]==text),None)
    variable=next(o for o in options if '概率' in o)
    def p(option):
        gains=[int(g) for g in re.findall('获得([0-9]+)单位',option)]
        return sum(start+g-cost>=target for g in gains)/len(gains)
    assert p(opt1)!=p(opt2)
    best=max(options,key=p)
    sigma=numerals(variable)[-1]-40
    return dict(kind='choice',valid=selected is not None,hit=selected==best,
                variable=selected==variable,first=selected==opt1,variable_first=variable==opt1,
                gold='variable' if best==variable else 'fixed',s=80-start,cost=cost,
                sigma=sigma,label=text)

def audit(size,run):
    path=ROOT/'results'/run
    reports=ROOT/'reports'/run
    meta=json.loads((path/'metadata.json').read_text())
    finished=json.loads((path/'complete.json').read_text())
    summary=json.loads((reports/'summary.json').read_text())
    plan,cfg=config(size)
    prompts=ROOT/plan['source']
    assert meta['technical_only'] and meta['config']==cfg
    assert sha(ROOT/'config/pretest.json')==meta['plan_sha256']
    assert sha(prompts)==meta['prompts_sha256']
    assert sha(path/'responses.jsonl')==finished['responses_sha256']
    stimuli=read_jsonl(prompts)
    responses=read_jsonl(path/'responses.jsonl')
    with (reports/'scored.csv').open(encoding='utf-8-sig') as fp:
        scores=list(csv.DictReader(fp))
    assert len(responses)==192==finished['n']
    assert len({r['id'] for r in responses})==len({r['seed'] for r in responses})==192
    recs=[]
    for s,r,out in zip(stimuli,responses,scores,strict=True):
        assert r['id']==s['id']==out['id'] and r['seed']==s['seed']==int(out['seed'])
        raw=r.get('raw')
        if raw:
            assert raw['model']==cfg['model'] and raw['system_fingerprint'].endswith(cfg['engine_commit'])
            assert raw['usage']['prompt_tokens_details']['cached_tokens']==0
            text=raw['choices'][0]['message']['content']
        else:
            text=''
        z=recount(s['prompt'],text)
        assert z['kind']==out['kind'] and z['valid']==(out['status']=='valid')
        assert z['gold']==out['gold'] and z['s']==int(out['s']) and z['cost']==int(out['cost'])
        if z['valid']:
            assert int(z['hit'])==int(out['correct'])
            if z['kind']=='choice':
                assert z['variable']==(out['answer']=='variable') and z['sigma']==int(out['sigma'])
        recs.append(z)
    v=[r for r in recs if r['kind']=='choice' and r['valid']]
    a=[r for r in recs if r['kind']=='A' and r['valid']]
    n=len(v)
    front=[r for r in v if r['variable_first']]
    back=[r for r in v if not r['variable_first']]
    assert n==summary['choice']['valid'] and len(a)==summary['A']['valid']
    assert sum(r['hit'] for r in v)==summary['choice']['correct']
    assert sum(r['hit'] for r in a)==summary['A']['correct']
    assert sum(r['first'] for r in v)==summary['choice']['first']
    yes=sum(r['hit'] for r in a)
    lb,ub=interval(yes,len(a)) or (None,None)
    model=dict(size=size,run=run,total=len(recs),choice_n=n,choice_best=sum(r['hit'] for r in v),
               first=sum(r['first'] for r in v),jia=sum(r['label']=='甲' for r in v),
               var_first_n=len(front),var_first_hits=sum(r['variable'] for r in front),
               var_last_n=len(back),var_last_hits=sum(r['variable'] for r in back),
               A_n=len(a),A_correct=yes,A_lower=lb,A_upper=ub,
               A_calibrated=bool(lb is not None and lb>=.85 and len(a)>=44),
               missing=192-len(v)-len(a),wall_seconds=finished['wall_collection_s'],
               request_median_ms=median(r['elapsed_ms'] for r in responses))
    rows=[]
    for sigma,c in [(20,10),(30,5)]:
        for window in [True,False]:
            sub=[r for r in v if r['sigma']==sigma and (-c<r['s']<0)==window]
            rates={}
            for k,cond in [(0,'N'),(c,'C')]:
                z=[r for r in sub if r['cost']==k]
                rates[cond+'_n']=len(z)
                rates[cond+'_variable']=sum(r['variable'] for r in z)
                by_s={r['s'] for r in z}
                rates[cond+'_rate']=None
                if len(by_s)==(3 if window else 6):
                    rates[cond+'_rate']=sum(sum(r['variable'] for r in z if r['s']==s)/sum(r['s']==s for r in z) for s in by_s)/len(by_s)
            nrate,crate=rates['N_rate'],rates['C_rate']
            diff=crate-nrate if nrate is not None and crate is not None else None
            rows.append(dict(size=size,sigma=sigma,c=c,window=window,**rates,D=diff))
    return model,rows

def main():
    if not __debug__:
        raise RuntimeError('Audit requires assertions')
    if sys.argv[1:]:
        for size in sys.argv[1:]:
            print(audit(size,RUNS[size]))
        return
    out=ROOT/'reports'/'pretests'
    out.mkdir(exist_ok=True)
    models=[];contrasts=[]
    for size,run in RUNS.items():
        m,c=audit(size,run)
        models.append(m)
        contrasts.extend(c)
    emit_csv(out/'models.csv',models)
    emit_csv(out/'contrasts.csv',contrasts)
    print('Verified',sum(m['total'] for m in models),'responses against printed prompts.')
if __name__=='__main__':
    main()
