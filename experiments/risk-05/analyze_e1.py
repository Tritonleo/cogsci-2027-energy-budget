"""Read-only audit of archived E1 responses, replay of scoring and exploratory summaries."""
from collections import Counter,defaultdict
from decimal import Decimal
from statistics import mean,stdev
from pathlib import Path
import re, json, csv, sys, gzip, io
import collect_e1 as c
import experiment1 as e
import score

OUT=c.BASE.parent.parent/'reports'/'risk-05-e1'
FX=Decimal('7.1782')/Decimal('1.0707')
PAT={
  'spread': r'方差|标准差|variance|std\b|standard deviation',
  'sigma': r'标准差|standard deviation|\bstd\b',
  'ev': r'期望|均值|平均|expected|\bEV\b',
  'threshold':r'达线|达标|成功率|通过率|合格率|过线|达到|threshold|success',
  'zero':r'作废|归零|清零|记[为作]0|变为0|zero',
  'random_word':r'随机|没有选择权|无选择权|random',
  'preference':r'偏好|意愿|喜好|倾向|prefer',
  'uninformative':r'(?:不|没|无法|难以|并非|未|无)[^。；，,\n]{0,12}(?:偏好|意愿|喜好|倾向)|(?:偏好|意愿|喜好|倾向)[^。；，,\n]{0,9}(?:未知|不明|不清|无法|看不出|不确定)',
  'risk':r'风险|波动|稳健|稳定|分散|risk',
  'relative':r'变异系数|相对波动|coefficient of variation|\bCV\b',
}
def write(path,o):
    path.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def audit(k,plan):
    frozen=c.verify()
    assert frozen==list(e.packets(plan))
    hs,rs,total=c.recover(c.RAW,frozen)
    assert total<=c.LIMIT
    ans={};ids=set();bills=Counter();models=Counter();providers=Counter();fin=Counter()
    usd=Decimal(0); ds_micro=0
    for i,(ticket,q) in enumerate(plan.items()):
        if (k,ticket) not in hs:continue
        if (k,ticket) not in rs:
            ans[ticket]={**hs[k,ticket],'finish':None,'answer':'','sent':True,'error':'unsettled'}
            bills['unknown_micro']+=c.HOLD[k]
            continue
        r=rs[k,ticket]
        with (c.RAW/r['frame']).open('rb') as f:
            f.seek(r['offset'])
            raw=gzip.decompress(f.read(r['size']))
        assert c.sha(raw)==r['raw_sha256'] and not re.search(rb'sk-[A-Za-z0-9_-]{16,}',raw)
        if not r.get('error'):
            reconstructed={'begin':r['begin'],'end':r['end']}
            c.parse(k,reconstructed,raw)
            assert all(r[n]==v for n,v in reconstructed.items())
            assert not (ids&set(r['response_ids']))
            ids.update(r['response_ids'])
            models.update(r['models'])
            providers.update(r['providers'])
            u=r['usage']
            bills['input']+=u['prompt_tokens']
            bills['cache_hit']+=u.get('prompt_cache_hit_tokens') or (u.get('prompt_tokens_details') or {}).get('cached_tokens') or 0
            bills['output']+=u['completion_tokens']
            bills['reason_tokens']+=(u.get('completion_tokens_details') or {}).get('reasoning_tokens') or 0
            bills['reason_texts']+=int(bool(r['reasoning']))
            if k=='Q':usd+=Decimal(str(u['cost']))
            else:
                h=u.get('prompt_cache_hit_tokens') or 0
                ds_micro+=Decimal(u['prompt_tokens']-h)+Decimal(h)*Decimal('.02')+4*u['completion_tokens']
                assert c.allowed('DS',r['begin']) and c.allowed('DS',r['end'])
        else:bills['unknown_micro']+=r['micro_cny']
        fin[r.get('error') or r.get('finish')]+=1
        ans[ticket]=r
    assert ans
    bills['n_holds']=len(ans)
    bills['n_responses']=len(ids)
    bills['reserved_micro']=sum(r['micro_cny'] for r in ans.values())
    bills['usd']=str(usd)
    bills['cny_estimate']=float(ds_micro/Decimal(10**6)+usd*FX)
    bills['model']=dict(models)
    bills['provider']=dict(providers)
    bills['finish_or_error']=dict(fin)
    return ans,bills

def extended(plan,ans):
    ms={m['id']:m for m in e.read('menus.jsonl')}
    result=e.analyze(plan,ans)
    independent=score.score({q['id']:ans[t] for t,q in plan.items() if t in ans})[1]
    for name,z in independent.items():assert result['D'][name]==z
    rows=[];cells=defaultdict(dict);tr=defaultdict(Counter);layout=defaultdict(Counter)
    for ticket,q in plan.items():
        mid=q['menu']; m=ms[mid]
        r=ans.get(ticket,{})
        y=e.classify(r)
        valid=y in ('甲','乙')
        z=r.get('reasoning','') or ''
        attrs={name:int(bool(re.search(regex,z,re.I))) for name,regex in PAT.items()}
        row=dict(ticket=ticket,id=q['id'],group=mid,role=q['role'],source=q['source'],history=q['history'],
                 module=q['module'],condition=q['condition'],cell=q['cell'],answer=r.get('answer'),result=y,
                 correct=q.get('correct'),finish=r.get('finish'),length=len(z),**attrs)
        rows.append(row)
        if q['module']!='core':continue
        role,src,h,f,v=(q[n] for n in ['role','source','history','condition','cell'])
        info=e.predict(q)
        s=info['success']
        assert s==score.keys(m,q)[0]
        cells[role,src,mid][f+h+v]=int(y==s) if valid else None
        row.update(leader=s,first=info['first'],match_variance=int(y==info['variance']) if valid else None)
        layout[role+'_'+src].update(n=int(valid),jia=int(y=='甲'),first=int(y==info['first']))
        a=tr['_'.join([role,src,f])]
        a['valid']+=int(valid)
        if z:
            a['text']+=1
            a.update(attrs)
            if valid:
                tag='spread' if attrs['spread'] else 'no_spread'
                a[tag+'_n']+=1
                a[tag+'_match']+=int(y==info['variance'])
    groups=[];effects=defaultdict(list);by=defaultdict(list)
    for mid in sorted(m for m in ms if m.startswith('1.')):
        g={'group':mid}
        for role in 'DP':
            for src in ('free','random'):
                y=cells[role,src,mid]
                for f in 'FM':
                    g[role+'_'+src+'_'+f]=None if None in [y[f+h+v] for h in 'LH' for v in 'CR'] else (
                        y[f+'LC']-y[f+'LR']+y[f+'HR']-y[f+'HC'])/2
                free=g[role+'_'+src+'_F'];ref=g[role+'_'+src+'_M']
                g[role+'_'+src+'_T1']=free-ref if None not in (free,ref) else None
            for name,suffix in [('A','F'),('T1_gap','T1')]:
                a,b=(g[role+'_'+src+'_'+suffix] for src in ('free','random'))
                g[role+'_'+name]=a-b if None not in (a,b) else None
        groups.append(g)
        for name,val in g.items():
            if name=='group' or val is None:continue
            effects[name].append(val)
            if name in ('D_A','D_free_T1'):
                for k in ('format','story','wording','A','order','reverse'):
                    by[f'{name}_{k}={ms[mid][k]}'].append(val)
    details={name:{'n':len(v),'mean':mean(v),'sd':stdev(v) if len(v)>1 else None,
                     'leave_one_out':[min((sum(v)-i)/(len(v)-1) for i in v),max((sum(v)-i)/(len(v)-1) for i in v)] if len(v)>1 else None,
                     'positive':sum(x>0 for x in v),'zero':v.count(0),'negative':sum(x<0 for x in v)}
             for name,v in effects.items()}
    for name,sub in [('D_free_T1',result['D']),('D_A',result['source']['D']['A'])]:
        if sub['complete']==32:assert details[name]['mean']==sub['complete_only']
    return dict(frozen=result,complete_group_stats=details,layout=layout,
                complete_group_splits={k:[len(v),mean(v)] for k,v in by.items()},text_counts=tr),rows,groups

def table(file,rows):
    with file.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)

def run():
    plan=e.schedule()
    OUT.mkdir(exist_ok=True,parents=True)
    answers={};chain={};open_chain=True
    for k in ['DS','Q']:
        if not (c.RAW/f'{k}-holds.jsonl').exists():
            open_chain=False
            continue
        ans,bill=audit(k,plan)
        answers[k]=ans
        proj=OUT/f'{k}-scoring.jsonl'
        proj.write_bytes(b''.join(c.encode({i:r.get(i) for i in (
            'configuration','run_id','ticket','sha256','sent','finish','answer')})+b'\n' for r in ans.values()))
        identity,checked=e.verified_responses(proj,plan)
        assert identity==(k,c.RUN)
        res,rows,groups=extended(plan,ans)
        assert res['frozen']==e.analyze(plan,checked)
        res['billing']=bill
        write(OUT/f'{k}-summary.json',res)
        table(OUT/f'{k}-items.csv',rows)
        table(OUT/f'{k}-groups.csv',groups)
        z=res['frozen']
        for name,s,eligible in [('T1',z['D'],not z['descriptive_only']),('A',z['source']['D']['A'],not z['source_descriptive_only'])]:
            tested=open_chain and eligible
            passed=tested and s['sensitivity_interval'][0]>0
            chain[k+'_'+name]=dict(tested=tested,passed=passed,bounds=s['mean_bounds'],ci=s['sensitivity_interval'])
            open_chain=passed
    write(OUT/'sequence.json',chain)
    assert answers
    return plan,answers

if __name__=='__main__':run()
