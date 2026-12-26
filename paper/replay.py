"""Standalone, offline check of the manuscript counts. Python 3.10+, no -O."""
import csv
import json
from itertools import product
from pathlib import Path
from collections import Counter
from check_design import verify

REPORT=Path(__file__).resolve().parents[1]/'reports'
def rows(path):
    with (REPORT/path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def history():
    initial=rows('risk-05-k-v5-pilot/data/items.csv')
    diag=rows('risk-05-k-limit/data/items.csv')
    assert len(initial)==32 and len(diag)==18
    all_items={q['题号']:q for q in initial}
    for q in diag:
        original=all_items[q['题号']]
        assert all(original[s]==q[s] for s in ('系统消息','用户消息'))
        if q['题号'].startswith('R'):
            assert all_items[q['题号'][1:]]['用户消息']==q['用户消息']
    probes=('WE00','WF00','WE10','WF10')
    for group,ref,models in ((initial,'关系参照',('DeepSeek','Kimi')),(diag,'关系',('短版','长版'))):
        trials={q['题号']:q for q in group}
        assert ''.join(trials[k][ref] for k in probes)=='甲丙乙乙'
        for model in models:
            main=[q for q in group if q['题号'].startswith('P')]
            assert len(main)==12
            valid=[q for q in main if q[model] in ('甲','乙')]
            match=sum(q[ref]==q[model] for q in valid)
            pair=[trials[k][model]+trials['R'+k][model] for k in ('PC01','PC11')]
            condition=''.join(trials[k][model] for k in probes)
            assert condition!='甲丙乙乙'
            print(model,'valid of 12',len(valid),'concordant',match,'repeats',pair,'conditional',condition)
    assert sum(q['DS 状态']=='截断' and q['题号'].startswith('P') for q in initial)==10
    assert sum(q['Kimi']==q['关系参照'] and q['题号'].startswith('P') for q in initial)==9
    long_only=[q for q in diag if q['题号'].startswith('P') and q['短版']=='截断' and q['长版'] in ('甲','乙')]
    assert len(long_only)==8 and sum(int(q['长输出'])>16384 for q in long_only)==2
    assert all(q['关系']==q['长版'] for q in diag if q['题号'].startswith('P'))

def repeated():
    prefix='risk-05-k-menu-24/'
    records=rows(prefix+'results/items.csv')
    rules=rows(prefix+'data/predictions.csv')
    with (REPORT/prefix/'results/summary.json').open(encoding='utf-8') as f:
        expected=json.load(f)
    msgs={q['id']:q['messages'] for q in map(json.loads,(REPORT/prefix/'data/messages.jsonl').read_text().splitlines())}
    assert len(records)==24 and len(rules)==len(msgs)==8
    assert [int(r['序号']) for r in records]==list(range(1,25))
    for start in [0,8,16]:assert {r['题号'] for r in records[start:start+8]}==set(msgs)
    answers={}
    for k in msgs:
        items=[r for r in records if r['题号']==k]
        assert all([q['系统提示'],q['用户提示']]==[m['content'] for m in msgs[k]] for q in items)
        answers[k]=''.join(q['原答'] for q in items)
        print(k,answers[k])
    valid=sum(r['状态']=='stop' and r['原答'] in ('甲','乙') for r in records)
    assert valid==expected['n_valid']
    print('Valid',valid)
    if valid!=24:
        assert 'majority' not in expected
        print('Incomplete responses. Descriptive only.')
        return
    for col in rules[0]:
        if col in ('题号','路径'):continue
        hits=[answers[q['题号']].count(q[col]) for q in rules]
        print(col,sum(hits),'of 24, majority on',sum(h>=2 for h in hits),'of 8')
        assert sum(hits)==expected['same_as_rule'][col]
        assert sum(h>=2 for h in hits)==expected['majority_matches'][col]
    # Exploratory diagnostics. Neither changes the original decision.
    keyed={q['题号']:q for q in rules}
    for split in ('T0','T1','M0','M1'):
        subset=[r for r in records if split in r['题号']]
        hits=[sum(r['原答']==keyed[r['题号']][name] for r in subset)
              for name in ('选择关系','直接选较高均值')]
        agree=sum(keyed[r['题号']]['选择关系']==keyed[r['题号']]['直接选较高均值'] for r in subset)
        print(split,'trials',len(subset),'reference and high-mean hits',hits,'predictions coincide on',agree)
        assert len(subset)==12
    for g,t in product('CE','01'):
        row=[g+'M'+m+'T'+t for m in '01']
        anchor=keyed[row[0]]['选择关系']
        assert anchor!=keyed[row[1]]['选择关系']
        print(g,t,'counts choosing the M0 reference option under M0 and M1',
              [answers[k].count(anchor) for k in row])
    # A count-based recomputation, independent of the original pairwise loop.
    a={k:s.count('甲' if k.endswith('0') else '乙') for k,s in answers.items()}
    different=lambda i,j:a[i]*(3-a[j])+a[j]*(3-a[i])
    within=sum(x*(3-x) for x in a.values())
    across=sum(different(g+'M0T'+t,g+'M1T'+t) for g,t in product('CE','01'))
    label=sum(different(g+'M'+m+'T0',g+'M'+m+'T1') for g,m in product('CE','01'))
    assert (within,across,label)==tuple(expected[q] for q in ('within_24','menu_36','label_36'))
    un=sum(x in (0,3) for x in a.values())
    assert un==len(expected['unanimous'])
    print('Unanimous',un,'of 8. Repeat, menu and label disagreements:',within,across,label)
    print('Continuation criterion met:',un>=6 and expected['majority_matches']['选择关系']==8)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    verify()
    history()
    repeated()
