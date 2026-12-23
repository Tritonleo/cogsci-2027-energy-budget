"""Offline E2 scoring. Input is one configuration and one run, not a provider response stream."""
import argparse,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
from experiment1 import schedule,packets,verified_responses,classify
from score import keys,summarize
from challenge import evaluate
from verify import read

def contrast(rows):
    # Each statistic is a linear combination of independent binary response slots.
    blocks=defaultdict(lambda:defaultdict(lambda:[0.,0.]))
    counts=defaultdict(Counter)
    turns=defaultdict(Counter)
    pairs=defaultdict(dict)
    for q,(s,e,v),ans in rows:
        valid=ans in ('甲','乙')
        g=q['menu']
        t=q['role']
        h=1 if q['history']=='H' else -1
        a=1 if s==e else -1
        tag='same' if a==1 else 'split'
        role=1 if t=='P' else -1
        def add(label,key,w):
            vals=[w*int(ans==key)] if valid else [0,w]
            block=blocks[label][g]
            block[0]+=min(vals)
            block[1]+=max(vals)
        add('T2',v,h*role*a/2)
        add(t+'_'+tag,v,h/2)
        add(t+'_pooled',v,h/4)
        add('P_minus_D_'+tag,v,h*role/2)
        add('split_minus_same_'+t,v,-h*a/2)
        if s==e and (s==v)!=(h==1):
            add('D_minus_P_joint_against_history',s,-role/2)
        cell=t+'_'+('+' if v==s else '-')+('+' if v==e else '-')
        add(cell,v,h)
        pairs[cell,g][h]=int(ans==v) if valid else None
        z=counts[cell+'_'+q['history']]
        z['planned']+=1
        if valid:
            z['valid']+=1
            z['higher_variance']+=int(ans==v)
            z['higher_success']+=int(ans==s)
    for (cell,g),x in pairs.items():
        turns[cell]['missing' if None in x.values() else ('opposite','same','matches')[1+x[1]-x[-1]]]+=1
    stats={k:summarize(list(v.values())) for k,v in blocks.items()}
    stats.update(cells=dict(counts),turns=dict(turns))
    return stats,blocks


def analyze(plan,replies,fit_models=True):
    ms={m['id']:m for m in read('menus.jsonl') if m['study']==2}
    for m in ms.values():m['size']=len(m['cells']['++'][0])
    byid={q['id']:classify(replies.get(k)) for k,q in plan.items()}
    check=defaultdict(Counter)
    repeats=defaultdict(Counter)
    quality=defaultdict(Counter)
    repl={}
    core=defaultdict(list)
    for q in plan.values():
        y=byid[q['id']]
        valid=y in ('甲','乙')
        module,source=q['module'],q['source']
        quality[source if module=='core' else module]['valid' if valid else y]+=1
        if module=='check':
            z=check[q['role']]
            z['planned']+=1
            z['valid']+=int(valid)
            if q['role']=='U':z[source+'_correct']+=int(y==q['correct'])
            z['correct']+=int(y==q['correct'])
        elif module=='repeat':
            first=byid[q['repeat_of']]
            repeats[source]['missing' if not valid or first not in ('甲','乙') else
                            ('same' if y==first else 'changed')]+=1
            repl[q['repeat_of']]=y
        else:
            core[source].append((q,keys(ms[q['menu']],q),y))
    stats,b=contrast(core['free'])
    rnd,rb=contrast(core['random'])
    match,mb=contrast([row for row in core['free'] if row[0]['menu'] in rb['T2']])
    delta={}
    for metric in ('T2','P_pooled','D_pooled','P_split','D_split','D_same','P_same'):
        spans=[(mb[metric][g][0]-h,mb[metric][g][1]-l) for g,(l,h) in rb[metric].items()]
        delta[metric]=summarize(spans)
    sub=defaultdict(list)
    for g,z in b['T2'].items():
        for k in ('story','wording','format','order','A','reverse','size'):
            sub[f'{k}={ms[g][k]}'].append(z)
    sub={k:list(map(mean,zip(*v))) for k,v in sub.items()}
    loo=[fn(mean(t[i] for m,t in b['T2'].items() if m!=g) for g in b['T2'])
         for i,fn in enumerate((min,max))]
    replace=contrast([(q,k,repl.get(q['id'],y)) for q,k,y in core['free']])[0]
    complete=not any(c['unsent'] for c in quality.values())
    eligible=complete and quality['free']['valid']>=2008
    adequate=all(check[k]['correct']>=28 for k in 'SEV')
    source_ok=all(check['U'][k+'_correct']>=14 for k in ('free','random'))
    positive=stats['T2']['sensitivity_interval'][0]>0
    direction=all(stats[k]['mean_bounds'][0]>0 for k in
                  ('P_same','P_minus_D_same','split_minus_same_D','D_minus_P_joint_against_history'))
    support=eligible and adequate and positive and direction
    comparison=evaluate(byid) if fit_models else {}
    return dict(quality=quality,checks=check,repeats=repeats,free=stats,random=rnd,matched_free=match,
                source_delta=delta,subgroups=sub,leave_one_out=loo,repeat_substitution=replace['T2'],
                descriptive_only=not eligible,arithmetic_gate=adequate,positive_interval=positive,
                role_pattern_within_config=support,challenge=comparison,
                evidence_beyond_baselines=bool(support and comparison.get('predictive_screen_only')),
                source_P_direction=delta['P_pooled']['mean_bounds'][0]>0,
                source_D_direction=delta['D_pooled']['mean_bounds'][0]>0,
                source_reading_gate=source_ok,source_quality_ok=source_ok and complete and quality['random']['valid']>=502 and
                    sum(y in ('甲','乙') for q,k,y in core['free'] if q['menu'] in rb['T2'])>=502)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--score',type=Path)
    group.add_argument('--messages',action='store_true')
    args=parser.parse_args()
    plan=schedule(2)
    if args.messages:
        for p in packets(plan):print(json.dumps(p,ensure_ascii=False))
    elif args.score:
        run,replies=verified_responses(args.score,plan)
        print(json.dumps({'run':run,**analyze(plan,replies)},ensure_ascii=False,indent=2,allow_nan=False))
    else:
        pos={q['id']:i for i,q in enumerate(plan.values())}
        lag=min(i-pos[q['repeat_of']]-1 for i,q in enumerate(plan.values()) if 'repeat_of' in q)
        print('OFFLINE. E2 only:',len(plan),'minimum intervening trials:',lag)
        print('Ordered message digest:',hashlib.sha256(''.join(p['sha256'] for p in packets(plan)).encode()).hexdigest())
