"""Experiment 1 only. Offline schedule, blinded message export and per-configuration scoring."""
from collections import Counter, defaultdict
from itertools import product
from statistics import mean
import argparse
import hashlib
import json
from pathlib import Path

from score import summarize
from verify import data, read

DRAFT_HASH = '606faef02922df6211f15d6d6e9bbd040b537a00c5caeecb0ff71c6a6baa4a17'
BASE = Path(__file__).resolve().parent


def schedule():
    """Keep every candidate and move only a too-early repeat to the next eligible position."""
    if hashlib.sha256((BASE/'draft.jsonl').read_bytes()).hexdigest() != DRAFT_HASH:
        raise ValueError('The candidate material differs from the reviewed version.')
    rows = [q for q in read('draft.jsonl') if q['menu'].startswith('1.')]
    pending = []
    out = []
    seen = {}
    for q in rows:
        if q['module'] == 'repeat':
            pending.append(q)
        else:
            seen[q['id']] = len(out)
            out.append(q)
        for r in pending.copy():
            if len(out) - seen[r['repeat_of']] >= 129:
                out.append(r)
                pending.remove(r)
    assert not pending and len(out) == 672
    assert sorted(q['id'] for q in rows) == sorted(q['id'] for q in out)
    assert Counter(q['module'] for q in out) == {'core':512, 'check':96, 'repeat':64}
    return {f'E1-{i:04d}':q for i,q in enumerate(out,1)}


def packets(plan):
    for ticket,q in plan.items():
        messages = [{'role':'system','content':q['system']}, {'role':'user','content':q['prompt']}]
        text = json.dumps(messages, ensure_ascii=False, separators=(',',':'))
        yield {'ticket':ticket,'sha256':hashlib.sha256(text.encode()).hexdigest(),'messages':messages}


def verified_responses(path, plan):
    """Projection for scoring. An omitted ticket counts as unsent, never as a negative answer."""
    expected = {p['ticket']:p['sha256'] for p in packets(plan)}
    replies = {}
    run = set()
    for line in Path(path).read_text().splitlines():
        record = json.loads(line)
        key = record['ticket']
        if key in replies or expected.get(key) != record['sha256'] or key not in plan:
            raise ValueError('Duplicate ticket, unknown ticket or content mismatch')
        if type(record.get('sent')) is not bool:
            raise ValueError('sent must be true or false')
        run.add((record['configuration'], record['run_id']))
        if not all(isinstance(z,str) and z.strip() for z in (record['configuration'],record['run_id'])):
            raise ValueError('Missing configuration or run identity')
        replies[key] = record
    if len(run) != 1:
        raise ValueError('Expected exactly one configuration and one run per file')
    return next(iter(run)), replies


def classify(record):
    if not record or not record.get('sent'):
        return 'unsent'
    if record.get('finish')!='stop':
        return 'length' if record.get('finish')=='length' else 'error'
    ans = record.get('answer')
    return ans.strip() if isinstance(ans,str) and ans.strip() in ('甲','乙') else 'format'


def predict(q):
    """For free choice rows only. Return the letter predicted under each hypothesis."""
    d = data(q)
    final = lambda k: d[k][0]
    s = max(d,key=lambda k: final(k)[0])
    e = max(d,key=lambda k: final(k)[1])
    op = min if q['history']=='L' else max
    return dict(success=s, mean=e, raw=op(d,key=lambda k:d[k][1][2]),
                variance=op(d,key=lambda k:final(k)[2]), relative=op(d,key=lambda k:final(k)[3]),
                skewness=op(d,key=lambda k:final(k)[4]), goal=s if q['history']=='L' else e,
                first=next(iter(d)), jia='甲')


def estimate(core, role):
    """An independent expression for T1 from the probability leader in the literal text."""
    groups=defaultdict(list)
    changes=defaultdict(list)
    counts=defaultdict(Counter)
    directions=defaultdict(Counter)
    for (mid,r,c,h,v),(y,info) in core.items():
        if r != role:
            continue
        counts[c+h+v]['planned']+=1
        if y in ('甲','乙'):
            counts[c+h+v]['valid']+=1
            counts[c+h+v]['higher_success']+=int(y==info['success'])
        if v!='C':
            continue
        y2,info2=core[mid,r,c,h,'R']
        assert info['success']==info2['success']
        lead=info['success']
        # Low history predicts moving away from the probability leader. High history is the mirror.
        diff=[(int(a==lead)-int(b==lead))*(1 if h=='L' else -1)
              for a,b in product([y] if y in ('甲','乙') else '甲乙',
                                 [y2] if y2 in ('甲','乙') else '甲乙')]
        changes[c+h].append((min(diff),max(diff)))
        directions[c+h][('reverse','same','expected')[1+diff[0]] if len(diff)==1 else 'missing']+=1
        delta=[x*(.5 if c=='F' else -.5) for x in diff]
        groups[mid].append((min(delta),max(delta)))
    assert len(groups)==32 and all(len(g)==4 for g in groups.values())
    spans={mid:tuple(map(sum,zip(*g))) for mid,g in groups.items()}
    summary=summarize(list(spans.values()))
    summary['history_change_bounds']={k:list(map(mean,zip(*d))) for k,d in changes.items()}
    summary['positive_both_histories_F']=all(summary['history_change_bounds']['F'+h][0]>0 for h in 'LH')
    ms={m['id']:m for m in read('menus.jsonl') if m['study']==1}
    subgroups=defaultdict(list)
    for mid,span in spans.items():
        m=ms[mid]
        for key in ('format','story','wording','A','order'):
            subgroups[f'{key}={m[key]}'].append(span)
    summary['subgroup_bounds']={k:list(map(mean,zip(*v))) for k,v in subgroups.items()}
    summary['cell_counts']=dict(counts)
    summary['turns']=dict(directions)
    summary['leave_one_out_mean_range']=[
        fn(mean(v[i] for k,v in spans.items() if k!=m) for m in spans) for i,fn in enumerate((min,max))]
    return summary


def analyze(plan, replies):
    byid={q['id']:classify(replies.get(ticket)) for ticket,q in plan.items()}
    core={}
    check=defaultdict(Counter)
    repeats=Counter()
    replacements={}
    choices=defaultdict(Counter)
    quality=defaultdict(Counter)
    for ticket,q in plan.items():
        ans=byid[q['id']]
        valid=ans in ('甲','乙')
        quality[q['module']]['valid' if valid else ans]+=1
        if q['module']=='check':
            check[q['role']]['correct']+=int(ans==q['correct'])
            check[q['role']]['planned']+=1
            check[q['role']]['valid']+=int(valid)
        if q['module']=='repeat':
            first=byid[q['repeat_of']]
            repeats['missing' if not valid or first not in ('甲','乙') else
                    ('unchanged' if ans==first else 'changed')]+=1
            replacements[q['repeat_of']]=ans
        if q['module']!='core':
            continue
        info=predict(q)
        key=(q['menu'],q['role'],q['condition'],q['history'],q['cell'])
        core[key]=ans,info
        if q['condition']=='F' and valid:
            for strategy,k in info.items():
                z=choices[q['role']+'_'+strategy]
                z['n']+=1
                z['agree']+=int(k==ans)
                if k!=info['variance']:
                    z['disagree_with_variance']+=1
                    z['variance_wins']+=int(ans==info['variance'])
    hybrid=core.copy()
    for q in plan.values():
        if q['id'] in replacements:
            key=(q['menu'],q['role'],q['condition'],q['history'],q['cell'])
            hybrid[key]=replacements[q['id']],core[key][1]
    d=estimate(core,'D')
    adequate=all(x['correct']>=28 for x in check.values())
    full=all(z['unsent']==0 for z in quality.values())
    eligible=full and quality['core']['valid']>=502
    return dict(quality=quality, check=check, repeats=repeats, D=d, P=estimate(core,'P'),
                descriptive_only=not eligible, arithmetic_gate=adequate, strategy_agreement=choices,
                positive_interval=bool(d['sensitivity_interval'][0]>0),
                bidirectional_support_within_config=bool(eligible and adequate and
                  d['sensitivity_interval'][0]>0 and d['positive_both_histories_F']),
                repeat_substitution_D=estimate(hybrid,'D')['mean_bounds'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    g=parser.add_mutually_exclusive_group()
    g.add_argument('--messages',action='store_true')
    g.add_argument('--score',type=Path)
    args=parser.parse_args()
    plan=schedule()
    if args.messages:
        for p in packets(plan):
            print(json.dumps(p,ensure_ascii=False))
    elif args.score:
        run,replies=verified_responses(args.score,plan)
        print(json.dumps({'run':run,**analyze(plan,replies)},ensure_ascii=False,indent=2,allow_nan=False))
    else:
        ids={r['id']:i for i,r in enumerate(plan.values())}
        lag=min(i-ids[r['repeat_of']]-1 for i,r in enumerate(plan.values()) if 'repeat_of' in r)
        print('OFFLINE. No responses. E1 only:',len(plan),'minimum intervening trials:',lag)
        print('Ordered message digest:',hashlib.sha256(''.join(p['sha256'] for p in packets(plan)).encode()).hexdigest())
if __name__=='__main__':main()
