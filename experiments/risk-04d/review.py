"""Recount with the displayed option order and numerical probabilities. Offline only."""
from analysis import *
from verify import probs
from export import url
def recount(rows,end):
    assert end['recorded']==len([r for r in rows if r['a']])
    displayed={}
    for r in rows:
        a=r['a']
        n=r['seq']
        if not a:continue
        file,frag=url(n).split('#')
        page=(OUT/file).read_text().split('## '+frag.upper()+'\n')[1].split('\n## Q')[0]
        assert all(literal(s) in page for s in [r['prompt'],r['system'],a.get('answer',''),a.get('reasoning_content','')])
        line=r['prompt'].splitlines()
        lab=[s[2] for s in line[4:6] if s.count('%')==2][0]
        assert lab==r['X']
        if r['status']=='valid':
            x,y=probs(r)
            chosen='X' if a['answer'].strip()==lab else 'Y'
            assert chosen==pick(r)
            if r['line'] is not None:
                displayed[n]=int((x if chosen=='X' else y)>min(x,y))
    costs=[r['a'] for r in rows if r['a'] and not r['a'].get('error')]
    print('billing',end, Counter(a['rate'] for a in costs),Counter(a['model'] for a in costs))
    for a in costs:
        assert a['micro_cny']==((a['prompt_tokens']*100-(a['cache_hit_tokens'] or 0)*98+a['completion_tokens']*400)*a['rate']+99)//100
    print('tokens input cached output reasoning',*[sum(a.get(k) or 0 for a in costs) for k in ['prompt_tokens','cache_hit_tokens','completion_tokens','reasoning_tokens']])
    print('traces',sum(bool(a['reasoning_content']) for a in costs))
    ds=blocks(rows)
    for d in ds:
        for col in ('MP','FP','MD','FD'):
            assert displayed.get(d[col+'_id'])==d[col]
    for lab,select in [('conflict',lambda d:d['conflict']),('aligned',lambda d:not d['conflict'])]:
        for g in (None,0,1):
            for t in (None,'L','H'):
                sub=[d for d in ds if select(d) and (g==None or d['grant']==g) and (t==None or d['level']==t)]
                good=[d for d in sub if d['delta'] is not None]
                print(lab,g,t,'valid',len(good),'BP MP FP BD MD FD',*[sum(d[k] for d in good) for k in 'BP MP FP BD MD FD'.split()],
                      'delta',Counter(d['delta'] for d in good))
    cohort=[q for q in rows if q['module']=='core' and q['status']=='valid']
    for ct in ('B','M','F'):
        s=[q for q in cohort if q['condition'][0]==ct]
        print('task',ct,'n',len(s),'history',sum(pick(q)==q['history'] for q in s),'success',sum(pick(q)==q['fav'] for q in s),
            'match pd',sum(d[ct+'P']==d[ct+'D'] for d in ds if (ct!='B' or d['level']=='L') and d[ct+'P']!=None and d[ct+'D']!=None))
    for k in ['module','role']:
        print(k,Counter((q[k],q['status']) for q in rows))
    print('stable number 215',Counter((r['condition'],pick(r)) for r in cohort if r['line']==215))
    for label,field in [('real','F'),('record','M')]:
        dd=[q for q in ds if q['conflict'] and None not in (q[field+'P'],q[field+'D'])]
        print(label, Counter((d[field+'P'],d[field+'D']) for d in dd))
    print('repeat',Counter((q['condition'][0],q['role'],pick(rows[q['repeat_of']-1])==pick(q)) for q in rows if q['module']=='repeat' and q['status']=='valid' and rows[q['repeat_of']-1]['status']=='valid'))
    print('matched to 04C')
    old=BASE.parent/'risk-04c'
    oq={q['seq']:q for q in load(old/'plan.jsonl')}
    oa={a['seq']:a for a in load(old/'raw/answers.jsonl')}
    oc=[(q,bind(oq[q['source']],oa[q['source']])) for q in cohort if q['condition']=='B']
    assert all(a['X']==b['X'] and a['prompt']==b['prompt'].replace('，只影响今晚的运行时长','') for a,b in oc)
    print('same as 04C outcomes in B',sum(pick(a)==pick(b) for a,b in oc),len(oc))

if __name__=='__main__':recount(*audit())
