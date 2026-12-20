"""Exploratory summaries after the plan. No changes to the screening decisions."""
from score import *
from decimal import Decimal
def main():
    rows=table('items.csv')
    rr=[r for r in rows if not r['group'].endswith('repeat')]
    out=[]
    for (bank,style,sec),g in sorted(split(rr,'bank','style','seconds').items()):
        idx={(r['item'],int(r['version'])):r for r in g}
        if len(idx)!=48:continue
        d=dict(bank=bank,style=style,seconds=sec)
        for facet,key,value,mask in [('label','X','甲',2),('position','first','X',1)]:
            diffs=Counter()
            for (item,v),r in idx.items():
                if r[key]!=value:continue
                other=idx[item,v^mask]
                assert other[key]!=value
                a,b=r['code'],other['code']
                diffs['n']+=1;diffs['same']+=a==b
                diffs['X_when_first']+=a=='X'
                diffs['X_when_second']+=b=='X'
            assert diffs['n']==24
            for k,v in diffs.items():d[facet+'_'+k]=v
        out.append(d)
    write('label_position.csv',out)
    for r in out:
        if r['seconds']=='0' and r['style'] in ['000','R','D','111']:
            print(*r.values())
    for bank in 'LN':
        for style in ['000','R']:
            rows1=[r for r in rr if r['bank']==bank and r['style']==style]
            valid=Counter()
            for k,gg in split(rows1,'item','version').items():
                if len(gg)!=5 or any(q['code']=='invalid' for q in gg):continue
                codes=[{'X':0,'tie':1,'Y':2}[q['code']] for q in sorted(gg,key=lambda r:int(r['seconds']))]
                valid['total']+=1
                valid['ordered']+=sorted(codes)==codes
            print(bank,style,valid)
    other=[]
    for (bank,sec,sty),g in sorted(split(rr,'bank','seconds','style').items()):
        if sec!='0' or sty not in ('000','111','R','D'):continue
        for (code,),gg in sorted(split(g,'code').items()):
            other.append(dict(bank=bank,style=sty,code=code,n=len(gg),
                median_reasoning_tokens=statistics.median(int(r['reasoning_tokens']) for r in gg),
                **{k:sum(int(r[k]) for r in gg) for k in TERMS}))
    if other:write('trace_by_answer.csv',other)
    # Post hoc: check occurrence of displayed mean *runtime* values in returned text.
    raw={str(a['seq']):a for a in load(BASE/'raw/answers.jsonl')}
    text_checks=[]
    for r in rr:
        if r['style'] not in ('R','000','D','111') or r['seconds'] not in ('0','6','60'):continue
        a=raw[r['seq']]
        numbers={Decimal(t) for t in re.findall(r'[0-9]+(?:[.][0-9]+)?',a['reasoning_content'])}
        losses=[Decimal(r['mean'+i]) for i in 'XY']
        pair=[240-x for x in losses]
        found=[int(x in numbers) for x in pair]
        text_checks.append(dict(seq=r['seq'],bank=r['bank'],item=r['item'],style=r['style'],seconds=r['seconds'],code=r['code'],
            runtime_X=pair[0],runtime_Y=pair[1],has_X=found[0],has_Y=found[1],both=min(found),both_loss=int(all(v in numbers for v in losses)),
            early=int(all(v in {Decimal(t) for t in re.findall(r'[0-9]+(?:[.][0-9]+)?',a['reasoning_content'][:300])} for v in pair))))
    if text_checks:
        write('runtime_checks.csv',text_checks)
        for k,g in sorted(split(text_checks,'bank','style','seconds').items()):
            print('numbers',k,len(g),sum(x['both'] for x in g),sum(x['both_loss'] for x in g))
    prior=BASE.parent/'risk-perception-02'
    ref={r['seq']:r for r in load(prior/'raw/answers.jsonl')}
    old=[]
    for q in load(prior/'plan.jsonl'):
        if q['group'] not in ('main','rewrite') or q['task']!='choice' or q['d10']!=0:continue
        p,l=q['x'][0]
        m=Decimal(p*l)/1000
        ns={Decimal(t) for t in re.findall(r'[0-9]+(?:[.][0-9]+)?',ref[q['seq']]['reasoning_content'])}
        old.append(dict(seq=q['seq'],group=q['group'],item=q['item'],runtime=240-m,found=int(240-m in ns)))
    write('prior_runtime.csv',old)
    # Prespecified N prompts with and without explicit probabilities, reported descriptively.
    for sty in ['000','S','010']:
        z=[r for r in rr if r['bank']=='N' and r['style']==sty and r['seconds'] in ['0','6']]
        print('explicit probability check',sty,Counter((r['seconds'],r['code']) for r in z))
if __name__=='__main__':main()
