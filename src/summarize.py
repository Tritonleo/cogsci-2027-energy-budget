"""Score completed technical runs only. Never pool technical runs with formal observations."""
from collections import Counter
from statistics import median
from math import sqrt
import json
import sys
from design import ROOT,parse
from check import key,sha,emit_csv,verify

def interval(x,n):
    if not n:
        return None
    z=1.95996398454
    center=(x+z*z/2)/(n+z*z)
    radius=z*sqrt(x*(n-x)/n+z*z/4)/(n+z*z)
    return [round(center-radius,6),round(center+radius,6)]

def describe(rows):
    valid=[r for r in rows if r['status']=='valid']
    n=len(valid)
    hits=sum(r['correct'] for r in valid)
    info=dict(trials=len(rows),valid=n,correct=hits,accuracy=hits/n if n else None,
              wilson95=interval(hits,n),outcomes=dict(Counter(r['answer'] for r in valid)),
              status=dict(Counter(r['status'] for r in rows)))
    if rows and rows[0]['kind']=='choice':
        info['first']=sum(r['variable_first']==(r['answer']=='variable') for r in valid)
        info['label_counts']=dict(Counter(r['text'].strip() for r in valid))
    else:
        info['false_yes']=sum((not r['correct']) and r['answer']=='能' for r in valid)
        info['false_no']=sum((not r['correct']) and r['answer']=='不能' for r in valid)
    return info

def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

def main(run):
    base=ROOT/'results/design-v1.3'
    path=ROOT/'results'/run
    meta=json.loads((path/'metadata.json').read_text())
    complete=json.loads((path/'complete.json').read_text())
    if not meta['technical_only'] or sha(base/'pilot.jsonl')!=meta['prompts_sha256'] or sha(path/'responses.jsonl')!=complete['responses_sha256']:
        raise ValueError('Incomplete or altered technical run')
    stimuli=read_jsonl(base/'pilot.jsonl')
    verify(stimuli,True)
    replies=read_jsonl(path/'responses.jsonl')
    assert len(stimuli)==len(replies)==complete['n']
    scored=[]
    for s,r in zip(stimuli,replies,strict=True):
        assert s['id']==r['id'] and s['seed']==r['seed']
        data=r.get('raw')
        gold=key(s)
        if data is None:
            status,answer,text='technical',None,''
        else:
            assert data['model']==meta['config']['model']
            assert data['system_fingerprint'].endswith(meta['config']['engine_commit'])
            assert data['usage']['prompt_tokens_details']['cached_tokens']==0
            text=data['choices'][0]['message']['content']
            status,answer=parse(s,text)
        scored.append({k:s.get(k) for k in ('id','seed','kind','condition','branch','sigma','s','B',
                       'cost','template','variable_first','variable_label')} |
                       dict(text=text,status=status,answer=answer,gold=gold,
                            correct=int(answer==gold) if status=='valid' else None,ms=r['elapsed_ms']))
    out=ROOT/'reports'/run
    out.mkdir(exist_ok=True,parents=True)
    emit_csv(out/'scored.csv',scored)
    choice=[r for r in scored if r['kind']=='choice']
    a=[r for r in scored if r['kind']=='A']
    groups={}
    for cond in 'NC':
        groups[cond]=describe([r for r in choice if r['condition']==cond])
        for b in ('fixed','high','low'):
            groups[cond+'_'+b]=describe([r for r in a if r['branch']==b and r['condition']==cond])
    cells=[]
    for sigma,c in [(20,10),(30,5)]:
        for s in sorted({r['s'] for r in choice if r['sigma']==sigma}):
            entry={'sigma':sigma,'c':c,'s':s,'window':-c<s<0}
            for cond in 'NC':
                group=describe([r for r in choice if (r['sigma'],r['s'],r['condition'])==(sigma,s,cond)])
                var=group['outcomes'].get('variable',0)
                entry.update({cond+'_valid':group['valid'],cond+'_variable':var,
                              cond+'_proportion':var/group['valid'] if group['valid'] else None})
            n,k=entry['N_proportion'],entry['C_proportion']
            entry['C_minus_N']=k-n if n is not None and k is not None else None
            cells.append(entry)
    emit_csv(out/'cells.csv',cells)
    report=dict(run_id=run,stage='technical_only',choice=describe(choice),A=describe(a),groups=groups,
                median_ms=median(r['ms'] for r in scored),
                seconds_inference=round(sum(r['ms'] for r in scored)/1000,3),
                prompts_tokens=sum(r.get('raw',{}).get('usage',{}).get('prompt_tokens',0) for r in replies),
                completion_tokens=sum(r.get('raw',{}).get('usage',{}).get('completion_tokens',0) for r in replies))
    result=json.dumps(report,indent=2,ensure_ascii=False)
    (out/'summary.json').write_text(result+'\n')
    print(result)

if __name__=='__main__':
    main(sys.argv[1])
