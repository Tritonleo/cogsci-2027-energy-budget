"""Secondary prediction challenge on E2. Synthetic recovery fixtures only when run directly."""
from collections import defaultdict
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from score import keys
from verify import read
from stimuli import moments,skew
import random

def design():
    rng=random.Random(510229)
    ms={m['id']:m for m in read('menus.jsonl') if m['study']==2}
    menus=sorted(ms)
    rng.shuffle(menus)
    folds={k:i%8 for i,k in enumerate(menus)}
    for r in read('draft.jsonl'):
        if r['module']!='core' or r['menu'] not in ms:continue
        m=ms[r['menu']]
        s,e,v=keys(m,r)
        hist=1 if r['history']=='H' else -1
        hi,lo=m['cells'][r['cell']][::1 if m['A']==v else -1]
        x,y=moments(hi),moments(lo)
        unit=hi[1][1]
        # Signed differences always refer to higher minus lower variance.
        feats=[1, hist, (x[0]-y[0])/5, (x[1]-y[1])/(5*unit),
               (x[2]-y[2])/(.15*unit**2*10000),skew(hi,1)-skew(lo,1),
               (x[2]**.5/x[1]-y[2]**.5/y[1])/.1,
               int(v=='甲'),int((v==m['A'])==(m['order']==0)),
               m['format'],m['wording'],m['story'],int(s==e),hist*int(s==e)]
        yield r['id'],m['id'],folds[m['id']],r['role'],v,feats

def fit(x,y):
    def loss(b):
        z=x@b
        return np.sum(np.logaddexp(0,z)-y*z)+.5*(b@b),x.T@(expit(z)-y)+b
    est=minimize(loss,np.zeros(x.shape[1]),jac=True,method='L-BFGS-B',options={'maxiter':500,'ftol':1e-11})
    if not est.success: raise RuntimeError(est.message)
    return est.x

def evaluate(responses):
    d=list(design())
    # Complete families only for the secondary challenge, not the primary score.
    def valid(q):
        z=responses.get(q,{})
        return z.get('finish')=='stop' and (z.get('answer') or '').strip() in ('甲','乙')
    bad={m for q,m,*_ in d if not valid(q)}
    by=defaultdict(list)
    coefs={}
    for t in 'DP':
        data=[(m,k,float(responses[q]['answer'].strip()==v),f)
              for q,m,k,r,v,f in d if r==t and m not in bad]
        if len(data)<8*96:return {'skip':'less than 96 complete families'}
        m,k,y,x=map(np.array,zip(*data))
        for w in [-1,None]:
            X=x[:,:w]
            for j in range(8):
                test=k==j
                z=X[test]@fit(X[~test],y[~test])
                for mid,l in zip(m[test],np.logaddexp(0,z)-z*y[test]):
                    by[mid].append(l if w==-1 else -l)
            if w is None:coefs[t]=float(fit(X,y)[-1])
    return dict(improvement_nats=float(np.mean([sum(z)/16 for z in by.values()])),
                extra_history_coefs=coefs,complete=len(by),
                families_improved=int(sum(sum(z)>0 for z in by.values())))

if __name__=='__main__':
    rng=np.random.default_rng(510230)
    for change in (False,True):
        synthetic={}
        for q,m,k,t,v,x in design():
            z=.9*x[1]+(.3 if t=='P' else 1.1)*(x[2]+x[3])
            if change and t=='D':z-=2.0*x[-1]
            ans=v if rng.random()<expit(z) else ('甲' if v=='乙' else '乙')
            synthetic[q]=dict(finish='stop',answer=ans)
        print('Synthetic changed slope',change,evaluate(synthetic))
