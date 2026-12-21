"""Preplanned risk-perception screen. Runs only against a closed, audited run."""
import csv, re, statistics, itertools
from decimal import Decimal
from collections import defaultdict
from design import *
from audit import verify
from verify_plan import counts

OUT=ROOT/'reports/risk-perception-01'
def write(file,rows):
    with (OUT/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def clean_letter(q,x):
    ans=x['answer'].strip()
    opts=['甲','乙']+(['同'] if q['task']=='risk' else [])
    if x['finish']!='stop' or ans not in opts:return ''
    return 'tie' if ans=='同' else ('A' if ans==q['A'] else 'B')

def check(q,x,pa,pb,ga,gb):
    l=[pa,pb] if q['task']=='prob' else [ga/100,gb/100]
    if q['A']=='乙':l.reverse()
    actual=x['answer'].strip().replace('，',',')
    ok=x['finish']=='stop' and re.fullmatch(r'\d+(?:\.\d+)?\s*,\s*\d+(?:\.\d+)?',actual)
    hit=bool(ok) and all(abs(Decimal(str(a))-Decimal(b.strip()))<=Decimal('.01') for a,b in zip(l,actual.split(',')))
    return str(l),int(bool(ok)),int(hit)

def signs(x,pa,pb,ga,gb):
    # Numeric mentions including decimals. Matching is not attribution.
    nums={Decimal(n) for n in re.findall(r'(?<![0-9.])\d+(?:\.\d+)?(?!\d)',x)}
    cp=[{Decimal(p),Decimal(p)/100} for p in (pa,pb,100-pa,100-pb)]
    p=all(bool(nums&v) for v in cp[:2]) or all(bool(nums&v) for v in cp[2:])
    g=all(Decimal(w)/100 in nums for w in [ga,gb])
    return int(p),int(g),int(bool(re.search(r'方差|标准差|variance|standard deviation',x,re.I)))

def score(q,x):
    pa,pb,ga,gb=counts(q)
    p='A' if pa<pb else 'B'
    g='A' if ga<gb else 'B'
    calc=q['kind']=='check'
    ans='' if calc else clean_letter(q,x)
    reference=valid=hit=''
    if calc:reference,valid,hit=check(q,x,pa,pb,ga,gb)
    else:valid=int(bool(ans))
    score=''
    if ans:score=.5 if ans=='tie' else int((ans==p)==(q['task']=='choice'))
    pred=p if q['rule']=='stop' else g
    if q['task']=='risk':pred='A' if pred=='B' else 'B'
    pm,gm,vm=signs(x['reasoning_content'],pa,pb,ga,gb)
    return dict(**{k:q[k] for k in ['seq','item','group','level','need','rule','task','kind','version','A','first']},
        answer=x['answer'],mapped=ans,finish=x['finish'],valid=valid,score=score,P=p,G=g,
        pA=pa,pB=pb,gA=ga/100,gB=gb/100,expected_by_loss='' if calc else pred,
        loss_match=int(ans==pred) if ans else '',calc_key=reference,calc_hit=hit,
        mention_p=pm,mention_g=gm,mention_var=vm,
        **{k:x[k] for k in ['prompt_tokens','completion_tokens','reasoning_tokens','elapsed_ms','micro_cny']},
        payload_hash=q['payload_hash'],system=q['system'],question=q['prompt'])

def subset(data,**spec):
    return [r for r in data if all(r[k]==v for k,v in spec.items())]
def mean(vals):
    vs=list(vals)
    return statistics.mean(vs) if vs else None
def delta(d):
    if any(v is None for v in d.values()):return None
    return d['linear','H']-d['linear','L']-d['stop','H']+d['stop','L']
def values(cell,key='score'):
    return [r[key] for r in cell if r[key]!='']
def contrasts(data):
    res=[]
    for item in sorted(set(r['item'] for r in data)):
        z=subset(data,item=item)
        for task in ['choice','risk']:
            cells={(rule,lev):subset(z,task=task,rule=rule,level=lev)
                   for rule,lev in itertools.product(['stop','linear'],['L','H'])}
            base={k:mean(values(c)) for k,c in cells.items()}
            excl={k:mean(r['score'] for r in c if r['score']!='' and r['mapped']!='tie') for k,c in cells.items()}
            bounds=[]
            for hi in (0,1):
                filled={k:mean(r['score'] if r['score']!='' else
                     (hi if k in [('linear','H'),('stop','L')] else 1-hi) for r in c) for k,c in cells.items()}
                bounds.append(delta(filled))
            res.append(dict(item=item,group=z[0]['group'],task=task,**{a+'_'+b:v for (a,b),v in base.items()},
                  D=delta(base),lower=bounds[0],upper=bounds[1],excluding_ties=delta(excl)))
    return res

def pairs(data):
    ans=[]
    for a in subset(data,task='risk'):
        other,=subset(data,task='choice',**{k:a[k] for k in ['item','level','rule','version']})
        b=other
        out='missing' if not (a['valid'] and b['valid']) else ('tie' if a['mapped']=='tie' else
               ('higher' if a['mapped']==b['mapped'] else 'lower'))
        ans.append(dict(**{k:a[k] for k in ['item','group','rule','level','version']},risk_seq=a['seq'],
                 choice_seq=b['seq'],risk=a['answer'],choice=b['answer'],chosen_risk=out))
    return ans

def swaps(data):
    out=[]
    for a in data:
        for v,typ in [(a['version']^1,'order'),(a['version']^2,'label')]:
            if v<a['version']:continue
            b,=subset(data,version=v,**{k:a[k] for k in ['item','level','rule','task']})
            out.append(dict(task=a['task'],rule=a['rule'],type=typ,seq=a['seq'],seq2=b['seq'],
                       changed=int(a['mapped']!=b['mapped']) if a['valid'] and b['valid'] else ''))
    return out

def main():
    qs,raw=verify()
    OUT.mkdir(exist_ok=True)
    rows=[score(q,raw[q['seq']]) for q in qs]
    write('items.csv',rows)
    data=subset(rows,kind='main')
    print('Valid by kind/task',Counter((r['kind'],r['task'],r['valid']) for r in rows))
    print('Numeric checks',Counter((r['task'],r['calc_hit']) for r in rows if r['kind']=='check'))
    print('Invalid',[(r['seq'],r['answer'][:40]) for r in rows if not r['valid']][:16])
    print('Cost by task')
    for k in ('choice','risk','gap','prob'):
        c=subset(rows,task=k)
        print(k,len(c),sum(r['micro_cny'] for r in c)/1e6,round(mean(values(c,'reasoning_tokens')),1))
    summary=[]
    for group,task,rule,level in itertools.product(['switch','stable'],['choice','risk'],['stop','linear'],['L','H']):
        sub=subset(data,group=group,task=task,rule=rule,level=level)
        s=values(sub)
        m=dict(group=group,task=task,rule=rule,level=level,n=len(s),one=s.count(1),tie=s.count(.5),zero=s.count(0),
            mean_score=mean(s),match_loss=sum(values(sub,'loss_match')),mention_prob=sum(values(sub,'mention_p')),
            mention_gap=sum(values(sub,'mention_g')),mention_var=sum(values(sub,'mention_var')))
        summary.append(m)
        print(*m.values())
    write('cells.csv',summary)
    eff=contrasts(data)
    write('contrasts.csv',eff)
    for group in ('switch','stable'):
        for task in ('choice','risk'):
            zz=subset(eff,task=task,group=group)
            ds=[r['D'] for r in zz if r['D'] is not None]
            loo=[mean(ds[:i]+ds[i+1:]) for i in range(len(ds))]
            print(group,task,'D',ds,mean(ds),'drop-one',min(loo),max(loo),'without ties',
                  mean(r['excluding_ties'] for r in zz if r['excluding_ties']!=None),
                  'bounds',*[mean(r[k] for r in zz) for k in ['lower','upper']])
            print('by version',[mean(r['D'] for r in subset(contrasts(subset(data,version=i)),task=task,group=group)
                                  if r['D']!=None) for i in range(4)])
    pr=pairs(data)
    write('pairs.csv',pr)
    print('Chosen risk',Counter((r['rule'],r['chosen_risk']) for r in pr))
    sw=swaps(data)
    for b in subset(rows,kind='repeat'):
        a,=subset(data,payload_hash=b['payload_hash'])
        sw.append(dict(task=a['task'],rule=a['rule'],type='repeat',seq=a['seq'],seq2=b['seq'],
                       changed=int(a['mapped']!=b['mapped']) if a['valid'] and b['valid'] else ''))
    write('swaps.csv',sw)
    print('Swaps',Counter((r['type'],r['task'],r['changed']) for r in sw))
    for rule in ['stop','linear']:
        for task in ['choice','risk']:
            c=subset(data,rule=rule,task=task)
            print(rule,task,[sum(values(c,k)) for k in ['mention_p','mention_g','mention_var','loss_match']],len(c))
if __name__=='__main__':main()
