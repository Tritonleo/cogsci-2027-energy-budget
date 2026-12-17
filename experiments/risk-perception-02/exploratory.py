"""After seeing the answers, examine rewording and matched bidirectional switches."""
from score import *
from math import sqrt
def main():
    with (OUT/'items.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    raw={str(a['seq']):a for a in load(BASE/'raw/answers.jsonl')}
    groups=['main','rewrite','repeat']
    trials=[r for r in rows if r['d']=='0.0' and r['group'] in groups]
    indexed={(r['item'],r['version'],r['task'],r['group']):r for r in trials}
    contrasts=[]
    for item in sorted(set(r['item'] for r in trials)):
        record={'item':item}
        for task,group in product(['risk','choice'],groups):
            obs=sub(trials,item=item,task=task,group=group)
            record[task+'_'+group+'_n']=len(obs)
            for val in ('X','Y','tie'):
                record[task+'_'+group+'_'+val]=sum(r['code']==val for r in obs)
        record['change_in_choice_X']=record['choice_rewrite_X']-record['choice_main_X']
        contrasts.append(record)
    write('item_differences.csv',contrasts)
    print('Net switch counts',[(r['item'],r['change_in_choice_X']) for r in contrasts])
    match=[]
    for key,r in indexed.items():
        if key[-1]!='main':continue
        z=indexed[(*key[:3],'rewrite')]
        dup=indexed.get((*key[:3],'repeat'))
        match.append(dict(item=key[0],version=key[1],task=key[2],main=r['code'],rewrite=z['code'],
            repeat=dup['code'] if dup else '',main_seq=r['seq'],rewrite_seq=z['seq'],repeat_seq=dup['seq'] if dup else ''))
    write('wording.csv',match)
    for task in ('risk','choice'):
        print(task)
        tt=sub(match,task=task)
        print('all changes',Counter((r['main'],r['rewrite']) for r in tt))
        for k in ('main','rewrite','repeat'):
            print(k,'matched to repeats',Counter(r[k] for r in tt if r['repeat']))
        for v in '0123':
            print(v,Counter((r['main'],r['rewrite']) for r in tt if r['version']==v))
    # Descriptive text checks. The answer can be correct even if the reasoning contains errors.
    patterns={'intent':'题意|出题|考察|考查|意图|题目希望|暗示','risk_averse':'风险厌恶|厌恶风险|风险规避|规避风险|风险回避|避险',
           'risk_neutral':'风险中性|中性风险','utility':'效用','personal':'作为AI|作为一个AI|作为人工智能|没有个人|没有主观',
           'variance':'方差|标准差','single':'单次|只运行一次|只做一次|一次性|只做这一次'}
    corpus=[]
    for r in rows:
        text=raw[r['seq']]['reasoning_content']
        corpus.append(dict(**{k:r[k] for k in ['seq','group','task','item','version','d','code','reasoning_tokens']},
            **{k:int(bool(re.search(p,text))) for k,p in patterns.items()}))
    write('trace_codes.csv',corpus)
    for g in ['main','rewrite']:
        for t in ['risk','choice']:
            ss=sub(corpus,group=g,task=t,d='0.0')
            print(g,t,[(k,sum(v[k] for v in ss)) for k in patterns])
    z=[r for r in corpus if r['group']=='certain' and float(r['d'])>0]
    print('CE>0',Counter((r['code'],r['risk_averse']) for r in z))
    for val in ['X','Y','tie']:
        print(val,statistics.median(int(r['reasoning_tokens']) for r in z if r['code']==val))
    q=[r for r in corpus if r['group']=='main' and r['task']=='risk' and float(r['d'])<0]
    print('mean vs spread risk labels',Counter((r['item'],r['code']) for r in q))
if __name__=='__main__':main()
