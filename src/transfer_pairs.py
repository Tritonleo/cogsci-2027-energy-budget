"""Post-hoc checks on exact token lengths and matched cost switches."""
from collections import defaultdict
from check import emit_csv
from transfer import OUT,MODES,PLAN
from score_transfer import get_trials

def pair_table():
    results=[]
    for size in PLAN['models']:
        groups=defaultdict(dict)
        for r in get_trials(size):
            if r['mode'] in MODES:
                groups[r['state'],r['first'],r['labels']][r['mode']]=r
        assert len(groups)==16
        for d in groups.values():
            assert len({d[k]['prompt_tokens'] for k in MODES[1:]})==1
            assert len({r['seed'] for r in d.values()})==1
        for mode in MODES:
            for (state,first,labels),d in sorted(groups.items()):
                if not state.endswith('_0'):continue
                a=d[mode]
                b=groups[state[:-1]+'10',first,labels][mode]
                assert a['gold']!=b['gold'] and a['seed']!=b['seed']
                results.append(dict(size=size,mode=mode,deck=state[0],first=first,labels=labels,
                   no_cost_id=a['id'],cost_id=b['id'],no_cost_seed=a['seed'],cost_seed=b['seed'],
                   no_cost_reply=a['token'],cost_reply=b['token'],no_cost_gold=labels[a['gold']],
                   cost_gold=labels[b['gold']],complete=a['valid'] and b['valid'],
                   both_right=bool(a['correct'] and b['correct'])))
    assert len(results)==96
    return results

if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    emit_csv(OUT/'cost_pairs.csv',pair_table())
