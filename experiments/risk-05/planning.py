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

def budget(items):
    n=Counter(q['module'] for q in read('draft.jsonl'))
    t0=items['totals']
    totals=[sum(n[g]*t0[g][k]/t0[g]['n'] for g in n)/1e6 for k in ('prompt','output')]
    print('historical scaled input/output (M)',totals)
    for input_m,out_m in [(totals[0],totals[1]),(1.536,totals[1]),(1.536,totals[1]*1.25),(1.536,totals[1]*1.5),(1.536,sum(n.values())*16384/1e6)]:
        ds=input_m+4*out_m;qw=input_m*.2+out_m*.8
        print('scenario M input/output, DS, QW, total CNY',*[round(x,3) for x in [input_m,out_m,ds,qw,ds+qw]])
if __name__=='__main__':
    import json
    from verify import BASE
    items=json.loads((BASE/'pilot_summary.json').read_text())
    power(items);budget(items)
