"""Independent integer-moment checks and direct contrasts by crossing four counterfactuals."""
from pathlib import Path
from itertools import product
from collections import Counter,defaultdict
from statistics import mean
import sys,re,csv,json,math,hashlib
from scipy.stats import t
ROOT=Path(__file__).resolve().parents[3]
DEST=ROOT/'reports/risk-05-ke1'
def read(p):
    return [json.loads(x) for x in p.read_text().splitlines()]
def csvrows(p):
    with p.open('r',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def test_interval(effects,report):
    n=len(effects)
    assert n==32
    lo,hi=zip(*effects)
    assert [mean(lo),mean(hi)]==report['mean_bounds']
    center=[sum(q)/2 for q in effects]
    s1=math.sqrt(sum((z-mean(center))**2 for z in center)/(n-1))
    s2=math.sqrt(sum((y-x)**2 for x,y in effects)/(4*(n-1)))
    margin=(s1+s2)*t.isf(.0125,n-1)/math.sqrt(n)
    assert max(abs(a-b) for a,b in zip([mean(lo)-margin,mean(hi)+margin],report['sensitivity_interval']))<1e-8
def check(base,out):
    actual=csvrows(out/'items.csv')
    metrics=json.loads((out/'summary.json').read_text())
    patterns=csvrows(out/'patterns.csv')
    assert len(patterns)==768
    originals=read(base/'K-scoring.jsonl')
    packet=read(ROOT/'experiments/risk-05/ke1/e1-frozen.jsonl')
    assert len(actual)==len(packet)==len(originals)==1280
    assert len(set(x['ticket'] for x in actual))==1280
    assert Counter(x['module'] for x in actual)=={'core':1024,'repeat':128,'check':128}
    responses={k:{x['ticket']:x for x in read((base if k=='K' else base/'history')/(k+'-scoring.jsonl'))} for k in ['K','DS','Q']}
    idx={}
    for p,x in zip(packet,actual,strict=True):
        ticket=x['ticket']
        assert ticket==p['ticket'] and x['prompt']==p['messages'][1]['content'] and x['system']==p['messages'][0]['content']
        assert x['K_final']==responses['K'][ticket]['answer']
        assert p['sha256']==hashlib.sha256(json.dumps(p['messages'],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        for m,allrows in responses.items():
            r=allrows[ticket]
            a=r['answer'].strip()
            assert r['sha256']==p['sha256'] and r['sent']
            assert x[m]==(a if a in ('甲','乙') and r['finish']=='stop' else '')
        if x['role']=='U':
            correct=next(l[0] for l in x['prompt'].splitlines() if l.startswith(('甲，','乙，')) and ('系统' in l)==(x['source']=='random'))
            assert correct==x['correct']
            continue
        cut=int(re.search(r'达到或超过(\d+)',x['prompt'])[1])
        scores={}
        for v in '甲乙':
            line=next(l for l in x['prompt'].splitlines() if l.startswith('方案'+v))
            z=[(int(p),int(y)) for p,y in re.findall(r'(\d+)% 得(\d+)',line)]
            assert sum(p for p,y in z)==100
            rate=sum(p for p,y in z if y>=cut)
            net=[(p,y if y>=cut or x['condition']=='M' else 0) for p,y in z]
            am=sum(p*y for p,y in net)
            var=sum(p*(100*y-am)**2 for p,y in net)
            assert rate==int(x[v+'_pass_pct']) and float(x[v+'_mu'])==am/100 and float(x[v+'_var'])==var/1e6
            scores[v]=(rate,am,-var)
        assert x['easy']==max(scores,key=lambda v:scores[v][0]) and x['calmer']==max(scores,key=lambda v:scores[v][2])
        if x['module']=='check':
            assert x['correct']==max(scores,key=lambda v:scores[v]['SEV'.index(x['role'])])
        if x['module']=='core':
            if x['condition']=='M':assert scores['甲'][1]==scores['乙'][1]
            else:
                assert x['easy']!=x['higher_mean'] and (x['calmer']==x['easy'])==(x['cell']=='C')
            idx[x['group'],x['source'],x['role'],x['condition'],x['history'],x['cell']]=x
    assert len(idx)==1024
    groups=sorted(set(k[0] for k in idx))
    def subtract(a,b):return a[0]-b[1],a[1]-b[0]
    for k in responses:
        q=metrics[k]['frozen']
        assert sum(x[k]==x['correct'] for x in actual if x['module']=='check')==sum(v['correct'] for v in q['check'].values())
        counts=Counter()
        for x in actual:
            if x['module']!='repeat':continue
            r=x['repeat_of']
            p=actual[int(r[3:])-1]
            assert p['module']=='core' and x['prompt']==p['prompt']
            counts['missing' if not x[k] or not p[k] else 'unchanged' if x[k]==p[k] else 'changed']+=1
        assert dict(counts)==q['repeats']
        for role in 'DP':
            a=[]
            effects=defaultdict(list)
            for g in groups:
                local={}
                for s,f in product(('free','random'),'FM'):
                    lows=highs=0
                    for h,v in product('LH','CR'):
                        x=idx[g,s,role,f,h,v]
                        w=0.5 if (h,v) in [('L','C'),('H','R')] else -0.5
                        if x[k]:lows+=w*(x[k]==x['easy']);highs+=w*(x[k]==x['easy'])
                        else:lows+=min(0,w);highs+=max(0,w)
                    local[s,f]=(lows,highs)
                a.append(subtract(local['free','F'],local['random','F']))
                for s in ['free','random']:effects[s].append(subtract(local[s,'F'],local[s,'M']))
            test_interval(a,q['source'][role]['A'])
            test_interval(effects['free'],q[role])
            test_interval(effects['random'],q['random'][role])
            test_interval([subtract(x,y) for x,y in zip(effects['free'],effects['random'])],q['source'][role]['T1_gap'])
    cost=sum((r['i']*13+r['o']*68) if r['finish']!='error' else 1167360 for r in originals)
    assert cost<=50_000_000 and math.isclose(metrics['billing']['upper_cny']*1e6,cost,rel_tol=0,abs_tol=1e-5)
    print('Verified all messages, labels, integer moments, checks, repeats, intervals, costs and source comparisons.')
if __name__=='__main__':check(DEST,Path(sys.argv[1]) if len(sys.argv)>1 else DEST/'replay')
