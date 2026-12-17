"""Score the sealed results; terms in service text are only surface indicators."""
import csv,re,statistics
from decimal import Decimal
from design import *
from verify_plan import parse_prompt
from audit import verify
from collections import defaultdict
OUT=ROOT/'reports/risk-perception-02'
TERMS={'avg':'期望|平均|预期|均值|expected (?:value|loss)|expectation',
       'variation':'方差|标准差|波动|离散|variance|standard deviation',
       'worst':'最坏|最差|严重|最大损失|最大可能|最糟|极端|尾部|灾难|worst',
       'probability':'概率|几率|频率|可能性|probability',
       'indifference':'无差别|没有偏好|没有明显偏好|无偏好|不偏好|无所谓|一样|相同|indifferen'}
def write(filename,rows):
    with (OUT/filename).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def sub(rows,**kw):
    return [r for r in rows if all(r[k]==v for k,v in kw.items())]
def mark(q,x):
    o=parse_prompt(q)
    labs=q['X']+('乙' if q['X']=='甲' else '甲')
    a,b=[o[k] for k in labs]
    row={k:q[k] for k in ['seq','group','item','task','version','X','first']}
    row.update(d=q['d10']/10 if q['d10']!=None else '',label_first=next(iter(o)),old_seq=q.get('old_seq',''),
           pX=100-a.count(0),pY=100-b.count(0),meanX=sum(a)/1000,meanY=sum(b)/1000)
    text=x['answer'].strip()
    code='invalid'
    ref=''
    if q['task'] in ['prob','mean']:
        pair=[100-o[l].count(0) if q['task']=='prob' else sum(o[l])/1000 for l in '甲乙']
        ref=f'甲={pair[0]}，乙={pair[1]}'
        m=re.fullmatch(r'甲\s*[=＝]\s*([0-9]+(?:\.[0-9]+)?)\s*[,，]\s*乙\s*[=＝]\s*([0-9]+(?:\.[0-9]+)?)',text)
        if m and x['finish']=='stop':
            v=[Decimal(t) for t in m.groups()]
            good=lambda key:all(abs(k-Decimal(str(correct)))<=Decimal('0.01') for k,correct in zip(v,key))
            code='ok' if good(pair) else 'reversed' if good(pair[::-1]) else 'wrong'
    elif text in ('甲','乙','同') and x['finish']=='stop':
        code='tie' if text=='同' else ('X' if text==labs[0] else 'Y')
        ref='tie' if sum(a)==sum(b) else 'X' if ((sum(a)>sum(b))==(q['task']=='risk')) else 'Y'
    body=x['reasoning_content']
    row.update(answer=x['answer'],code=code,valid=int(code!='invalid'),reference=ref,finish=x['finish'])
    row.update({key:int(bool(re.search(expr,body,re.I))) for key,expr in TERMS.items()})
    row.update({k:x[k] for k in ['reasoning_tokens','prompt_tokens','completion_tokens','micro_cny','elapsed_ms']})
    return dict(**row,payload_hash=q['payload_hash'],system=q['system'],question=q['prompt'])

def tabulate(rows):
    d=defaultdict(list)
    for r in rows:d[r['group'],r['task'],r['d']].append(r)
    out=[]
    for (g,t,c),rr in sorted(d.items()):
        count=Counter(r['code'] for r in rr)
        out.append(dict(group=g,task=t,d=c,n=len(rr),**{k:count[k] for k in ('X','Y','tie','invalid','ok','wrong','reversed')},
                 mean_tokens=round(statistics.mean(z['reasoning_tokens'] for z in rr),2),
                 median_tokens=statistics.median(z['reasoning_tokens'] for z in rr),
                 **{k:sum(r[k] for r in rr) for k in TERMS}))
    return out

def consistency(rows):
    lookup={(r['group'],r['task'],r['item'],r['d'],r['version']):r for r in rows}
    assert len(lookup)==len(rows)
    out=[]
    def pair(r,g,v,kind):
        other=lookup[g,r['task'],r['item'],r['d'],v]
        if kind=='repeat':assert other['payload_hash']==r['payload_hash']
        k='same' if r['code']==other['code'] else 'change'
        if not (r['valid'] and other['valid']):k='missing'
        out.append(dict(task=r['task'],kind=kind,item=r['item'],seq1=r['seq'],seq2=other['seq'],
                        code1=r['code'],code2=other['code'],agreement=k))
    for r in rows:
        g,v=r['group'],r['version']
        if g=='main' and r['d']==0:
            if v%2==0:pair(r,g,v^1,'order')
            if v<2:pair(r,g,v^2,'label')
            pair(r,'rewrite',v,'rewrite')
        if g=='repeat':pair(r,'main',v,'repeat')
        if g=='reserve20':pair(r,'reserve140',v,'reserve')
    return out
def certainty(rows):
    out=[]
    for i,v in product(CERT,range(4)):
        item=f'L{i:02}'
        a=sorted(sub(rows,group='certain',item=item,version=v),key=lambda r:r['d'])
        assert [r['d']*10 for r in a]==DELTA
        values=[r['code'] for r in a]
        complete='invalid' not in values
        mono=complete and values==sorted(values,key=['X','tie','Y'].index)
        out.append(dict(item=item,version=v,complete=int(complete),monotone=int(mono),
            pattern=' '.join(values),last_strict_sure=max([r['d'] for r in a if r['code']=='X'],default='<-2') if mono else '',
            ties=' '.join(str(r['d']) for r in a if r['code']=='tie') if mono else '',
            first_strict_gamble=min([r['d'] for r in a if r['code']=='Y'],default='>2') if mono else '',
            seq=' '.join(str(r['seq']) for r in a)))
    return out
def together(rows):
    d={(r['group'],r['item'],r['d'],r['version']):r for r in rows if r['task']=='risk'}
    out=[]
    for r in rows:
        if r['task']!='choice' or r['group']=='certain':continue
        o=d[r['group'],r['item'],r['d'],r['version']]
        assert r['question'].splitlines()[:-1]==o['question'].splitlines()[:-1]
        result='lower' if r['code']!=o['code'] else 'higher'
        if r['code']=='tie':result='no_choice'
        if o['code']=='tie':result='equal_risk'
        if not r['valid'] or not o['valid']:result='missing'
        out.append(dict(group=r['group'],item=r['item'],d=r['d'],version=r['version'],risk_seq=o['seq'],choice_seq=r['seq'],
                    risk=o['code'],choice=r['code'],relationship=result))
    return out
def unitcounts(rows):
    out=[]
    for g in ['main','certain','rewrite','tail','reserve20','reserve140']:
        d=defaultdict(Counter)
        for r in sub(rows,group=g):
            d[r['item'],r['task'],r['d']][r['code']]+=1
        for (i,t,c),cnt in sorted(d.items()):
            out.append(dict(group=g,item=i,task=t,d=c,X=cnt['X'],Y=cnt['Y'],tie=cnt['tie'],missing=cnt['invalid'],
                     support=next((k for k in ['X','Y','tie'] if cnt[k]>=3),'mixed')))
    return out
def main():
    qs,raw=verify()
    OUT.mkdir(exist_ok=True)
    rows=[mark(q,raw[q['seq']]) for q in qs]
    write('items.csv',rows)
    tab=tabulate(rows)
    write('cells.csv',tab)
    for r in tab:
        if r['group'] in ['main','certain','rewrite','tail','reserve20','reserve140']:
            print(r['group'],r['task'],r['d'],r['X'],r['Y'],r['tie'],r['invalid'],r['mean_tokens'])
    print('checks',Counter((r['group'],r['task'],r['code']) for r in rows if r['task'] in ['prob','mean']))
    print('invalid',[(r['seq'],r['answer'][:35]) for r in rows if not r['valid']][:12])
    swaps=consistency(rows)
    write('robustness.csv',swaps)
    print('robustness',Counter((x['kind'],x['task'],x['agreement']) for x in swaps))
    ce=certainty(rows)
    write('premium.csv',ce)
    print('complete',sum(x['complete'] for x in ce),'mono',sum(x['monotone'] for x in ce),Counter(x['pattern'] for x in ce))
    pairs=together(rows)
    write('pairs.csv',pairs)
    print('paired',Counter((r['risk'],r['choice']) for r in pairs if r['group']=='main' and r['d']==0))
    units=unitcounts(rows)
    write('by_item.csv',units)
    print('item majorities',Counter((r['group'],r['task'],r['d'],r['support']) for r in units
             if (r['group']=='main' and r['d']==0) or (r['group']=='certain' and abs(r['d'])<=.1)))
    print('main if mean differs',Counter((r['task'],r['code']==r['reference']) for r in rows if r['group']=='main' and r['d']!=0))
    print('check tags', Counter((r['group'],r['task'],r['label_first'],r['code']) for r in rows if r['task'] in ['mean','prob']))
if __name__=='__main__':main()
