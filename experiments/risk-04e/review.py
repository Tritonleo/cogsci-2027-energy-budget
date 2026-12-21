"""Independent reconciliation of served options, paired scores, pages, tokens and reservations."""
from fractions import Fraction
from collections import Counter,defaultdict
import re,json
from analysis import BASE,OUT,load,LIMIT,HOLD,literal
from export import url
from datetime import datetime

def check():
    questions=load(BASE/'plan.jsonl')
    raw=BASE/'raw'
    end,=load(raw/'end.json')
    start,=load(raw/'start.json')
    received=load(raw/'answers.jsonl')
    holds=load(raw/'holds.jsonl')
    responses={r['seq']:r for r in received}
    assert len(responses)==len(received)==len(holds)==end['recorded']==end['sent']
    assert [r['seq'] for r in holds]==list(range(1,len(holds)+1))
    spent=0
    metrics=Counter()
    data=defaultdict(dict)
    for q in questions:
        n=q['seq']
        if n not in responses:continue
        a=responses[n]
        file,frag=url(n).split('#')
        page=(OUT/file).read_text().split('## '+frag.upper()+'\n')[1].split('\n## Q')[0]
        assert all(literal(v) in page for v in (q['system'],q['prompt'],a.get('answer',''),a.get('reasoning_content','')))
        if a.get('error'):
            spent+=HOLD
            continue
        assert a['payload_hash']==holds[n-1]['payload_hash']==q['payload_hash']
        for k in ('prompt_tokens','completion_tokens','cache_hit_tokens','reasoning_tokens'):
            metrics[k]+=a[k] or 0
        fee=(a['prompt_tokens']*100-(a['cache_hit_tokens'] or 0)*98+a['completion_tokens']*400)*a['rate']
        assert (fee+99)//100==a['micro_cny']
        spent+=a['micro_cny']
        metrics['traces']+=bool(a['reasoning_content'])
        if a['finish']!='stop' or a['answer'].strip() not in ('甲','乙'):continue
        s=q['prompt'].splitlines()
        stats={}
        l=int(re.search('一条(.*?)分钟',s[6])[1])
        for row in s[4:6]:
            ns=list(map(int,re.findall('[0-9]+',row)))
            d={t:Fraction(p,100) for p,t in zip(ns[::2],ns[1::2])}
            stats[row[2]]=dict(p=sum(w for t,w in d.items() if t>=l),e=sum(w*t for t,w in d.items() if t>=l),worst=min(d))
        ans=a['answer'].strip()
        highp=max(stats,key=lambda j:stats[j]['p']);highe=max(stats,key=lambda j:stats[j]['e'])
        assert max(stats,key=lambda j:stats[j]['worst'])==q['X']
        if q['module']=='check':
            goal=highp if q['role']=='R' else highe
            metrics['hit_'+q['role']]+=int(ans==goal)
        if q['module']=='core' and q['family']=='A' and highp!=highe:
            t='P' if '假如' in s[-1] or '如果' in s[-1] else 'D'
            key=(q['item'],t,q['prompt'].replace('全部作废','照常保留'))
            data[key]['F' if '全部作废' in s[6] else 'M']=int(ans==highp)
    assert spent==end['micro_cny']<=LIMIT
    print('start and end',start['utc'],end['utc'],end['stop'])
    print('status',Counter((r.get('finish'),r.get('rate'),r.get('model')) for r in received),'cost',spent,'totals',metrics)
    result=json.loads((OUT/'summary.json').read_text())
    for t in 'DP':
        z=[v for (i,r,s),v in data.items() if r==t and len(v)==2]
        print(t,'paired',len(z),Counter((v['M'],v['F']) for v in z))
        val=[]
        for i in range(1,7):
            ds=[v['F']-v['M'] for (j,r,s),v in data.items() if i==j and r==t and len(v)==2]
            if ds:val.append(sum(ds)/len(ds))
        if len(val)==6:assert abs(sum(val)*100/6-result[t]['primary']['pp'])<1e-7
    # Conservative reconstruction with response end times (which precede the collector's booking).
    marks=[(q['utc'],HOLD) for q in holds]+[(r['end_utc'],r['micro_cny']-HOLD) for r in received if not r.get('error')]
    total=peak=0
    for _,c in sorted(marks):
        total+=c
        peak=max(total,peak)
    print('reconstructed reservations peak',peak)
    assert total==spent and peak<=LIMIT
if __name__=='__main__':check()
