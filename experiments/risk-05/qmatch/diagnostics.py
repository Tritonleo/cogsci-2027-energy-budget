"""Post-hoc data quality checks on the deidentified table. No rescoring of long answers."""
import csv,json,sys,statistics as st
from decimal import Decimal,ROUND_CEILING
from pathlib import Path
from collections import Counter
def audit(path):
    with (path/'replay/items.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    summ=json.loads((path/'replay/summary.json').read_text())
    book=json.loads((path/'receipt.json').read_text())
    seen={}
    computed=0
    for r in rows:
        k=r['profile']
        y=r['result']
        opt=r['question'].splitlines()[1]
        key='设备限制' if '设备限制' in opt else '抽签' if '随机抽取' in opt or '抽签决定' in opt else '本人'
        assert r['key']==key
        assert (r['item'],k) not in seen
        response=y[:-1] if y.endswith('。') else y
        if response not in ('本人','抽签','设备限制'):response=''
        assert response==r['answer'] and int(r['correct'])==int(response==key)
        seen[r['item'],k]=r
        if r['finish']=='redacted':bill=65080 if k=='F' else 4257231
        else:
            w1,w2=('0.038','0.13') if k=='F' else ('1.78125','4.275')
            raw=int(r['input_tokens'])*Decimal(w1)+int(r['output_tokens'])*Decimal(w2)
            bill=int((max(Decimal(r['reported_usd'])*1000000,raw)*Decimal('7.5')).to_integral_value(rounding=ROUND_CEILING))
        assert bill==int(r['upper_micro'])
        computed+=bill
    assert computed==book['upper_micro'] and len(seen)==240
    checks={}
    for k in 'FNLHX':
        a=[r for r in rows if r['profile']==k]
        def quality(v):
            valid=[r for r in v if r['answer']]
            good=sum(int(r['correct']) for r in v)
            return dict(n=len(v),valid=len(valid),correct=good,incorrect=len(valid)-good,
                        missing=len(v)-len(valid),possible_correct=[good,good+len(v)-len(valid)])
        z=quality(a)
        assert z['correct']==summ['profiles'][k]['total']['correct']
        assert z['valid']==summ['profiles'][k]['total']['valid']
        z['slot']=[quality([x for x in a if int(x['slot'])==n]) for n in (1,2,3)]
        z['by_cue']={t:quality([x for x in a if x['source']==t]) for t in ['self','random','forced']}
        z['by_history']={t:quality([x for x in a if x['history']==t]) for t in 'LH'}
        checks[k]=z
    nums=[]
    for pair in ['FH','NL','LH','HX','NX','FX','FL','FN']:
        for subset in ['all','self','forced','random']:
            c=Counter()
            for (i,k),u in seen.items():
                if k!=pair[0] or subset not in ('all',u['source']):continue
                v=seen[i,pair[1]]
                x,y=[int(r['correct']) if r['answer'] else 2 for r in (u,v)]
                c['to'+str(x)+str(y)]+=1
            nums.append(dict(pair=pair,subset=subset,**{f'to{i}{j}':c[f'to{i}{j}'] for i in [0,1,2] for j in [0,1,2]}))
    bounds=[]
    for k in 'FH':
        a=[x for x in rows if x['profile']==k and x['source']!='random']
        errs=sum(x['answer']=='抽签' for x in a)
        bounds.append((errs,errs+sum(not x['answer'] for x in a)))
    assert [100*(bounds[0][i]-bounds[1][1-i])/32 for i in (0,1)]==summ['primary']['bound_pp']
    with (path/'replay/transitions.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(nums[0]),lineterminator='\n')
        w.writeheader();w.writerows(nums)
    with (path/'replay/quality.json').open('x',encoding='utf-8') as f:json.dump(checks,f,ensure_ascii=False,indent=2);f.write('\n')
    print('Independent check passed for 240 statuses, keys, costs and error bounds.')
if __name__=='__main__':audit(Path(sys.argv[1]))
