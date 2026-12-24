"""Replay cross-check from the literal final response and outcome probabilities."""
from pathlib import Path
from collections import Counter
from decimal import Decimal as D, ROUND_CEILING
from itertools import product
import csv, json, hashlib, sys, re
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'reports/risk-05-kroles'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def load(p):return [json.loads(l) for l in p.read_text().splitlines()]
def check(out):
    sel=load(ROOT/'reports/risk-05-kimi31/next/unsent.jsonl')
    rec={x['ticket']:x for x in load(OUT/'final.jsonl')}
    sm=json.loads((out/'summary.json').read_text())
    items=read(out/'items.csv')
    allp=read(out/'pairs.csv')
    assert len(items)==len(rec)==len(sel)==128 and len(allp)==192
    assert len(set(x['original'] for x in items))==len(set(x['ticket'] for x in items))==128
    assert all(Counter((x['source'],x['role'],x['history']) for x in items if int(x['block'])==i)==Counter({s:2 for s in product(['free','random'],'DP','LH')}) for i in range(1,9))
    assert all(len({x['group'] for x in items if int(x['block'])==i})==16 for i in range(1,9))
    original={x['ticket']:x for x in sel}
    for x in items:
        a=rec[x['ticket']]
        o=original[x['original']]
        assert (x['system'],x['text'])==tuple(z['content'] for z in o['messages'])
        assert all(x[k]==o[k] for k in ('group','source','role','history'))
        assert a['final']==x['final'] and a['finish']==x['finish']
        b=re.fullmatch(r'\s*([甲乙])。?\s*',a['final'])
        assert x['K']==(b[1] if b and a['finish']=='stop' else '')
        scores={}
        for v in '甲乙':
            l=next(l for l in x['text'].splitlines() if l.startswith('方案'+v))
            pv=[(int(p),int(y)) for p,y in re.findall(r'(\d+)% 得(\d+)',l)]
            assert sum(p for p,y in pv)==100
            s=sum(p for p,y in pv if y>0)
            mu=sum(p*y for p,y in pv)
            var=100*sum(p*y*y for p,y in pv)-mu**2
            scores[v]=dict(success=s/100,mean=mu/100,variance=var/10000)
            for t,z in scores[v].items():assert float(x[v+t])==z
        for t in ('success','mean','variance'):assert max(scores,key=lambda v:scores[v][t])==x['higher_'+t]
    for m in ['DS','Q','K']:
        if m!='K':
            hist={x['ticket']:x for x in read(ROOT/f'reports/risk-05-e2/replay/{m}-items.csv')}
            assert all(x[m]==hist[x['original']]['answer'] for x in items)
        for s,r in product(['free','random'],'DP'):
            subset=[x for x in items if (x['source'],x['role'])==(s,r)]
            tab=sm[m][s+'_'+r]
            assert len(subset)==32 and sum(bool(x[m]) for x in subset)==tab['valid']
            diff=sum((1 if x['history']=='H' else -1) for x in subset if x[m]==x['higher_variance'])
            assert tab['W_pp']==[(diff-sum(not x[m] and x['history']=='L' for x in subset))*6.25,
                                 (diff+sum(not x[m] and x['history']=='H' for x in subset))*6.25]
            for k,t in [('mean','high_mean'),('success','high_success'),('variance','high_variance')]:
                assert sum(x[m]==x['higher_'+k] for x in subset)==tab[t]
            pairs=[x for x in allp if (x['source'],x['role'],x['model'])==(s,r,m)]
            assert len(pairs)==16
            assert sum(bool(z['low']) and bool(z['high']) and z['low']!=z['high'] for z in pairs)==tab['low_to_high']+tab['high_to_low']
    post=json.loads((out/'completion.json').read_text())
    for s in ('free','random'):
        for role in 'DP':
            for k in ('K','DS','Q'):
                a=post[k+'_'+s+'_'+role]['all']
                for h in 'LH':
                    xs=[x for x in items if (x['source'],x['role'],x['history'])==(s,role,h) and x[k]]
                    assert [sum(float(x[x[k]+'success'])>float(x[('甲' if x[k]=='乙' else '乙')+'success']) for x in xs),len(xs)]==a[h]
    assert post['higher_completion_vs_higher_conditional_mean']=={'E1_opposite_True':64,'E2_opposite_True':512,'pilot_opposite_True':16}
    cost=sum(max(D(x['reported_usd'])*7500000,D(15*x['input_tokens']+75*x['output_tokens'])).to_integral_value(rounding=ROUND_CEILING) if 'reported_usd' in x else x['upper_micro'] for x in rec.values())
    assert cost==D(str(sm['billing']['upper_cny']))*1000000<=15000000
    print('Verified literal choices, moments, history contrasts, earlier responses and spending independently.')
if __name__=='__main__':check(Path(sys.argv[1]) if len(sys.argv)>1 else OUT/'replay')
