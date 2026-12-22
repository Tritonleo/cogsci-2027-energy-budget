"""Use 04F as planning data only. No network, no new model results."""
import math
import numpy as np
from scipy.stats import t, nct
from scipy.special import expit
from verify import read
from collections import Counter
def rate(items,family,role,condition,variant,h,key):
    cells=[r for r in items['cells'] if r[:5]==[family,role,condition,variant,h]]
    assert len(cells)==1
    n,higher_s,higher_v=cells[0][5:]
    assert n==(32 if family=='A' else 16)
    return (higher_v if key=='highvar' else higher_s)/n

def contrast_inputs(items,s):
    # E2 maps C/R in the pilot to the two signs of the high-variance option's success advantage.
    if s==1:
        return [(rate(items,'A','D',c,v,h,'S'), .5*wh*wc*wv)
               for c,wc in zip('FM',[1,-1]) for v,wv in zip('RC',[1,-1]) for h,wh in zip('YX',[1,-1])]
    return [(rate(items,f,t0,'F',v,h,'highvar'),.5*wh*wt*wf)
           for f,wf in zip('BA',[1,-1]) for t0,wt in zip('PD',[1,-1]) for v in 'CR' for h,wh in zip('YX',[1,-1])]

def power(items):
    rng=np.random.default_rng(510228)
    for s,n in [(1,32),(2,128)]:
        terms=contrast_inputs(items,s)
        expected=sum(p*w for p,w in terms)
        print('study',s,'04F re-expression',expected)
        for shrink in [1,.75,.5,0]:
            count=0
            for _ in range(100):
                scores=np.zeros((100,n))
                for p,w in terms:
                    scores+=w*(rng.random((100,n)) < (.5+(p-.5)*shrink))
                count+=np.sum(scores.mean(axis=1)>scores.std(axis=1,ddof=1)*t.ppf(.9875,n-1)/math.sqrt(n))
            print('scenario',shrink,'effect',round(shrink*expected,5),'positive rejection',count/10000)
        for sd in [.55,.75,.95]:
            print('sd sensitivity',sd,round(nct.sf(t.ppf(.9875,n-1),n-1,expected*math.sqrt(n)/sd),4))
    # Fixed-weight logit example. When evidence accumulates, probabilities can saturate.
    def W(beta,align):
        return sum(expit(.9+beta*(a+b))-expit(-.9+beta*(a+b))
                   for a in [-1,1] for b in [-1,1] if (a==b)==align)/2
    print('No change in logit history coefficient, gap', (W(.3,True)-W(1.1,True))-(W(.3,False)-W(1.1,False)))

def control_power(items):
    rng=np.random.default_rng(510235)
    terms=contrast_inputs(items,1)
    print('Synthetic E1: free strength, random retention, effect A, A interval positive, both intervals & signs')
    for strength,retention in [(1,0),(.75,0),(.5,0),(1,.5),(1,1),(0,0)]:
        turns=np.zeros((2,2,2,10000,32))
        for i,(p,w) in enumerate(terms):
            # Order: F/M, R/C, high/low history. Match the marginal probability across histories.
            avg=(p+terms[i^1][0])/2
            for source,b in enumerate((1,retention)):
                prob=.5+strength*((avg-.5)+b*(p-avg))
                turns[source,i//4,i%2]+=2*w*(1 if i<4 else -1)*(rng.random((10000,32))<prob)
        f,m=turns.mean(axis=2).transpose(1,0,2,3)
        a=f[0]-f[1]
        def lower(z):
            return z.mean(axis=1)>z.std(axis=1,ddof=1)*t.ppf(.9875,31)/math.sqrt(32)
        ok=lower(f[0]-m[0]) & lower(a) & ((a-m[0]+m[1]).mean(axis=1)>0)
        ok&=(turns[0,0].mean(axis=2)>0).all(axis=0)
        true_a=sum(w*p for p,w in terms[:4])*strength*(1-retention)
        print(strength,retention,round(true_a,5),round(lower(a).mean(),4),round(ok.mean(),4))


def budget(items):
    for prefix in ('1.','2.',''):
        n=Counter(q['module'] for q in read('draft.jsonl') if q['menu'].startswith(prefix))
        t0=items['totals']
        N=sum(n.values())
        out=sum(n[g]*t0[g]['output']/t0[g]['n'] for g in n)/1e6
        inp=N*500/1e6
        print('E'+(prefix or 'all'),N,sorted(n.items()),'per model M in,out',inp,round(out,6))
        for out_m in [out,out*1.25,out*1.5,N*16384/1e6]:
            ds=inp+4*out_m
            qw=inp*.2+out_m*.8
            print('CNY DS Qwen total',*[round(x,4) for x in [ds,qw,ds+qw]])
if __name__=='__main__':
    import json
    from verify import BASE
    items=json.loads((BASE/'pilot_summary.json').read_text())
    power(items);control_power(items);budget(items)
