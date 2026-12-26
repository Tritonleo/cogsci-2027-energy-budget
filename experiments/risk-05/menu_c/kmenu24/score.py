"""Offline scorer. Input is a JSONL with index, id, status and answer, in request order."""
from collections import Counter
import csv,json,sys
from itertools import product,combinations
from plan import KEYS,ORDER,OUT

def read_rules():
    with (OUT/'data/predictions.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    assert tuple(row['题号'] for row in rows)==KEYS
    return {k:{r['题号']:r[k] for r in rows} for k in rows[0] if k not in ('题号','路径')}

def score(records):
    if not __debug__:raise ValueError('Assertions required')
    if len(records)!=24:raise ValueError('Include all 24 slots, marking unsent and unsettled explicitly')
    rules=read_rules()
    counts=Counter()
    raw={k:[] for k in KEYS}
    for i,(record,k) in enumerate(zip(records,ORDER),1):
        if record['index']!=i or record['id']!=k:raise ValueError('Wrong order or duplicate')
        a=record['answer'].strip()
        state=record['status']
        if state not in {'stop','length','format','unsent','unsettled'}:raise ValueError('Unknown status')
        if state=='stop' and a not in ('甲','乙'):state='format'
        counts[state]+=1
        raw[k].append(a if state=='stop' else '-')
    out=dict(n_valid=counts['stop'],status=dict(counts),raw=raw,
             same_as_rule={name:sum(a==rule[k] for k in KEYS for a in raw[k]) for name,rule in rules.items()})
    if counts['stop']!=24:
        out['decision']='有效性不足，仅描述'
        return out
    # Decode T1 into the distribution labels used in T0.
    physical={k:[a if k[-1]=='0' else {'甲':'乙','乙':'甲'}[a] for a in raw[k]] for k in KEYS}
    majority={k:Counter(raw[k]).most_common(1)[0][0] for k in KEYS}
    unanimous=[k for k in KEYS if len(set(raw[k]))==1]
    matches={name:sum(majority[k]==rule[k] for k in KEYS) for name,rule in rules.items()}
    within=sum(x!=y for k in KEYS for x,y in combinations(physical[k],2))
    def diff(i,j):
        return sum(x!=y for x,y in product(physical[i],physical[j]))
    menu={g+'T'+t:diff(g+'M0T'+t,g+'M1T'+t) for g,t in product('CE','01')}
    label={g+'M'+m:diff(g+'M'+m+'T0',g+'M'+m+'T1') for g,m in product('CE','01')}
    aligned=matches['选择关系']==8
    stable=len(unanimous)>=6
    out.update(physical=physical,majority=majority,unanimous=unanimous,majority_matches=matches,
               within_24=within,menu_36=sum(menu.values()),label_36=sum(label.values()),
               by_menu_9=menu,by_label_9=label,
               decision=('方向与重复性均达标' if stable else '方向吻合，重复性不足') if aligned else '未重现完整方向')
    if aligned and stable:
        assert within<=4 and sum(menu.values())>=30 and sum(label.values())<=6
    return out

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Specify offline JSONL observations')
    with open(sys.argv[1],encoding='utf-8') as stream:data=[json.loads(x) for x in stream]
    print(json.dumps(score(data),ensure_ascii=False,indent=2))
