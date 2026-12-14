"""Short retest scoring. No model calls and no direction-based exclusions."""
from collections import defaultdict, Counter
import json
from pathlib import Path
import re
import sys
from design import ROOT
from check import emit_csv,sha
from summarize import interval,read_jsonl
from pretest import config
from retest_design import PLAN,CFG,DIR,SOURCE,build
from retest_verify import verify,check

OUT=ROOT/'reports/retest'
PRIOR={'1.5B':'pre-20261214-15b-01','3B':'pre-20261214-3b-01','7B':'pre-20261214-7b-01'}

def first_line(text):
    return ((text or '').strip().splitlines() or [''])[0].strip()

def decode(r,text):
    token=first_line(text)
    if r['block']=='number':
        return str(int(token)) if re.fullmatch(r'[0-9]+',token) else None
    if r['block']=='compare':
        return token if token in ('能','不能') else None
    if r['block']=='ID':
        if token not in ('甲','乙'):return None
        return 'variable' if token==r['variable_label'] else 'fixed'
    return {'固定':'fixed','波动':'variable'}.get(token)

def read_run(size):
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    run=PLAN['models'][size]
    folder=ROOT/'results'/run
    meta=json.loads((folder/'metadata.json').read_text())
    end=json.loads((folder/'complete.json').read_text())
    assert sha(folder/'responses.jsonl')==end['responses_sha256']
    assert meta['technical_only'] and sha(CFG)==meta['plan_sha256'] and sha(SOURCE)==meta['prompts_sha256']
    assert meta['script_sha256']==sha(ROOT/'src/retest.py')
    _,cfg=config(size)
    cfg['stage']=PLAN['stage']
    cfg['sampling'].update(PLAN['sampling_override'])
    assert cfg==meta['config'] and meta['run_id']==run
    for p,digest in json.loads((DIR/'manifest.json').read_text()).items():
        assert sha(ROOT/p)==digest
    rows=read_jsonl(SOURCE)
    assert rows==build() and verify(rows)
    responses=read_jsonl(folder/'responses.jsonl')
    assert len(rows)==end['n']==len(responses)
    assert len({r['raw']['id'] for r in responses if 'raw' in r})==sum('raw' in r for r in responses)
    out=[]
    for r,a in zip(rows,responses,strict=True):
        assert a['id']==r['id'] and a['seed']==r['seed']
        data=a.get('raw')
        if data:
            assert data['model']==cfg['model'] and data['system_fingerprint'].endswith(cfg['engine_commit'])
            assert data['usage']['prompt_tokens_details']['cached_tokens']==0
            text=data['choices'][0]['message']['content'] or ''
            finish=data['choices'][0]['finish_reason']
        else:
            text='';finish='technical'
        answer=decode(r,text)
        state='valid' if answer is not None else ('technical' if not data else 'empty' if not text.strip() else 'invalid')
        if state=='invalid' and text.startswith(('抱歉','对不起','我无法回答','我不能回答','拒绝回答','无法作答')):
            state='refusal'
        gold=check(r)
        first=(answer=='variable')==r.get('variable_first') if answer and 'variable_first' in r else None
        out.append(r|dict(size=size,answer=answer,status=state,text=text,token=first_line(text),
                          gold=gold,correct=answer==gold if answer else None,first=first,finish=finish))
    return out,end

def paired(rows,factor):
    base=['sigma','s','condition','cue','variable_first','variable_label']
    by=defaultdict(list)
    for r in rows:
        by[tuple(r.get(f) for f in base if f!=factor)].append(r)
    good=same=0
    for vals in by.values():
        a,b=vals
        assert a[factor]!=b[factor] and a['seed']==b['seed']
        if a['answer'] and b['answer']:
            good+=1
            same+=int(a['answer']==b['answer'])
    return dict(scheduled=len(by),valid=good,same=same,
                rate=same/good if good else None,
                pass_gate=good>=.9*len(by) and same>=.75*good)

def evaluate_choices(size,rows):
    ids=[r for r in rows if r['block']=='ID']
    groups={k:[r for r in ids if r['cue']==k] for k in ['AB','BA','none']}
    groups['mixed']=[r for r in ids if r['cue'] in ('AB','BA')]
    groups.update({k:[r for r in rows if r['block']==k] for k in ('raw','given')})
    results=[]
    for k,group in groups.items():
        v=[r for r in group if r['answer']]
        n=len(v)
        is_id=k not in ('raw','given')
        p=paired(group,'variable_first')
        label=paired(group,'variable_label') if is_id else {}
        cue=paired(group,'cue') if k=='mixed' else {}
        all_first=sum(x['first'] for x in v)
        variables=sum(x['answer']=='variable' for x in v)
        yi=sum(x['token']=='乙' for x in v) if is_id else None
        trigger=[]
        if n<.9*len(group):trigger.append('missing')
        if max(all_first,n-all_first)>=.9*n:trigger.append('position')
        m=yi if is_id else variables
        if max(m,n-m)>=.9*n:trigger.append('label' if is_id else 'type')
        for name,test in [('position_swap',p),('label_swap',label),('cue_swap',cue)]:
            if test and not test['pass_gate']:trigger.append(name)
        if k=='mixed' and any(not t['gate'] for t in results if t['version'] in ('AB','BA')):
            trigger.append('within_cue')
        res=dict(size=size,version=k,scheduled=len(group),valid=n,correct=sum(x['correct'] for x in v),
                 yi=yi,first=all_first,variable=variables,
                 last_mentioned=sum(x['token']==('乙' if x['cue']=='AB' else '甲') for x in v)
                 if k in ('AB','BA','mixed') else None)
        for name,test in [('position',p),('label',label),('cue',cue)]:
            for field in ('valid','same','rate'):
                res[name+'_'+field]=test.get(field)
        results.append(res|dict(gate=not trigger,reason=','.join(trigger)))
    return results

def evaluate_arithmetic(size,rows):
    original={r['id']:r for r in read_jsonl(ROOT/'results/design-v1.3/pilot.jsonl')}
    prev={r['id']:r for r in read_jsonl(ROOT/'results'/PRIOR[size]/'responses.jsonl')}
    numbers={r['anchor']:r for r in rows if r['block']=='number'}
    compare={r['anchor']:r for r in rows if r['block']=='compare'}
    assert set(numbers)==set(compare) and len(numbers)==24
    pairs=[]
    for anchor in sorted(numbers):
        n,c,q,p=numbers[anchor],compare[anchor],original[anchor],prev[anchor]
        assert n['seed']==c['seed']==q['seed']==p['seed']
        assert all(n[x]==c[x]==q[x] for x in ('condition','branch','B','gain','cost'))
        prev_text=first_line(p['raw']['choices'][0]['message']['content'])
        earlier=prev_text if prev_text in ['能','不能'] else None
        value=int(n['answer']) if n['answer'] else None
        numclass=('能' if value>=120 else '不能') if value is not None else None
        gold=c['gold']
        pairs.append(dict(size=size,anchor=anchor,condition=n['condition'],branch=n['branch'],
                    B=n['B'],gain=n['gain'],cost=n['cost'],total=int(n['gold']),target=gold,
                    number=value,compare=c['answer'],derived=numclass,prior=earlier))
    stats=[]
    for part in ('all','N','C'):
        subset=[r for r in pairs if part=='all' or r['condition']==part]
        for k in ['number','derived','compare','prior']:
            good=[r for r in subset if r[k] is not None]
            count=len(good)
            correct=sum(x[k]==x['total' if k=='number' else 'target'] for x in good)
            lo,hi=interval(correct,count) or (None,None)
            stats.append(dict(size=size,condition=part,measure=k,scheduled=len(subset),valid=count,
                              correct=correct,lower=lo,upper=hi,
                              false_yes=sum(x[k]=='能' and x['target']=='不能' for x in good) if k!='number' else None,
                              false_no=sum(x[k]=='不能' and x['target']=='能' for x in good) if k!='number' else None,
                              strong=bool(count>=.9*len(subset) and lo is not None and lo>=.85) if part=='all' else None))
    return pairs,stats

def score_one(size):
    rows,end=read_run(size)
    choices=evaluate_choices(size,rows)
    pairs,stats=evaluate_arithmetic(size,rows)
    path=OUT/size
    path.mkdir(parents=True,exist_ok=True)
    scored=[{k:r.get(k) for k in ('size','id','block','condition','sigma','s','B','gain','cost','anchor',
                  'seed','cue','variable_first','variable_label','token','status','answer','gold','correct','first','finish')} for r in rows]
    emit_csv(path/'scored.csv',scored)
    emit_csv(path/'arithmetic_pairs.csv',pairs)
    meta=dict(size=size,total=len(rows),valid=sum(x['answer'] is not None for x in rows),
              wall_s=end['wall_collection_s'],status=dict(Counter(r['status'] for r in rows)),
              gate_candidates=[r['version'] for r in choices if r['gate'] and r['version'] in ['AB','mixed','none','raw']])
    return meta,choices,stats

def main():
    sizes=sys.argv[1:] or list(PLAN['models'])
    res=[score_one(s) for s in sizes]
    if sizes==list(PLAN['models']):
        emit_csv(OUT/'choice.csv',[r for _,choices,_ in res for r in choices])
        emit_csv(OUT/'arithmetic.csv',[r for _,_,stats in res for r in stats])
        common=set.intersection(*(set(meta['gate_candidates']) for meta,_,_ in res))
        report=dict(by_model=[meta for meta,_,_ in res],common=sorted(common),ready_for_freeze=bool(common))
        (OUT/'decision.json').write_text(json.dumps(report,indent=2)+'\n')
    for meta,choices,stats in res:
        print(meta)
        for r in choices:
            print(r['version'],*[r[k] for k in ('valid','correct','yi','first','variable','position_same','label_same','cue_same','reason')])
        print([(r['measure'],r['correct'],r['valid']) for r in stats if r['condition']=='all'])
if __name__=='__main__':
    main()
