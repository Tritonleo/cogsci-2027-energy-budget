"""Independent check of actual strings, costs, targets and scores, without using the design labels to derive winners."""
from fractions import Fraction as F
from collections import Counter,defaultdict
import re,json
from analysis import BASE,OUT,load,LIMIT,HOLD,literal
from export import url

def check():
    end,=load(BASE/'raw/end.json')
    start,=load(BASE/'raw/start.json')
    received=load(BASE/'raw/answers.jsonl')
    holds=load(BASE/'raw/holds.jsonl')
    responses={r['seq']:r for r in received}
    assert len(responses)==len(received)==len(holds)==end['recorded']==end['sent']
    assert [r['seq'] for r in holds]==list(range(1,len(holds)+1))
    spent=0
    metrics=Counter()
    data=defaultdict(dict)
    controls=defaultdict(Counter)
    for q in load(BASE/'plan.jsonl'):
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
        l=int(re.search('一条(.*?)分钟',q['prompt'])[1])
        for row in (b for b in s if '%' in b):
            ns=list(map(int,re.findall('[0-9]+',row)))
            d=[(t,F(p,100)) for p,t in zip(ns[::2],ns[1::2])]
            e=sum(w*t for t,w in d if t>=l)
            v=sum(w*((t if t>=l else 0)-e)**2 for t,w in d)
            stats[row[2]]=dict(p=sum(w for t,w in d if t>=l),e=e,v=v)
        ans=a['answer'].strip()
        p=max(stats,key=lambda j:stats[j]['p']);e=max(stats,key=lambda j:stats[j]['e'])
        v=min(stats,key=lambda j:stats[j]['v'])
        assert (p==v)==(q['variant']=='C') and (p!=e)==(q['family']=='A')
        if q['module']=='check':
            kind='V' if '方差' in s[-1] else 'E' if '期望值' in s[-1] else 'S'
            goal={'V':v,'E':e,'S':p}[kind]
            controls[kind][goal,ans]+=1
            assert '此前' not in q['prompt']
        if q['module']=='core' and p!=e:
            spreads={w:int(b)-int(a) for w,a,b in re.findall(r'([竹松])少运行(\d+)或(\d+)分钟',s[1])}
            stable=min(spreads,key=spreads.get)==s[1][-2]
            role='P' if ('假如' in s[-1] or '如果' in s[-1]) else 'D'
            key=(q['item'],role,q['layout'],stable)
            cell=('F' if '全部作废' in q['prompt'] else 'M')+('C' if p==v else 'R')
            data[key][cell]=int((ans==p)==stable)
    assert spent==end['micro_cny']<=LIMIT
    print('time',start['utc'],end['utc'],end['stop'])
    print('status',Counter((r.get('finish'),r.get('rate'),r.get('model')) for r in received),'cost',spent,'totals',metrics)
    print('checks',dict(controls))
    result=json.loads((OUT/'summary.json').read_text())
    for t in 'DP':
        val=[]
        for i in range(1,9):
            vs=[d['FC']-d['FR']-d['MC']+d['MR'] for (j,r,v,h),d in data.items() if i==j and r==t and len(d)==4]
            if vs:val.append(sum(vs)/len(vs))
        if len(val)==8:assert abs(sum(val)*100/8-result[t]['primary']['pp'])<1e-7
        print('recount',t,val)
    marks=[(q['utc'],HOLD) for q in holds]+[(r['end_utc'],r['micro_cny']-HOLD) for r in received if not r.get('error')]
    total=peak=0
    for _,c in sorted(marks):
        total+=c
        peak=max(total,peak)
    assert total==spent and peak<=LIMIT
    print('peak reconstructed reserve',peak)
if __name__=='__main__':check()
