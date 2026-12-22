"""E2 predictive comparisons. Whole-family folds, free first answers only. No network."""
import random
from functools import lru_cache
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from score import keys
from verify import read
from stimuli import moments,skew

MODELS=('none','fixed','shared','role','cues','cues_role')

@lru_cache(None)
def design():
    ms={m['id']:m for m in read('menus.jsonl') if m['study']==2}
    ids=sorted(ms)
    random.Random(510229).shuffle(ids)
    folds={k:i%8 for i,k in enumerate(ids)}
    out=[]
    for r in read('draft.jsonl'):
        if r['module']!='core' or r['source']!='free' or r['menu'] not in ms:continue
        m=ms[r['menu']]
        s,e,v=keys(m,r)
        h=1 if r['history']=='H' else -1
        hi,lo=m['cells'][r['cell']][::1 if m['A']==v else -1]
        x,y=moments(hi),moments(lo)
        unit=hi[1][1]
        ds,de=(x[0]-y[0])/5,(x[1]-y[1])/(5*unit)
        # All signed differences refer to higher minus lower variance.
        agree=int(s==e)
        base=[1,ds,de,np.sign(ds),np.sign(de),agree,ds*agree,de*agree,
              (x[2]-y[2])/(.15*unit**2*10000),skew(hi,1)-skew(lo,1),
              (x[2]**.5/x[1]-y[2]**.5/y[1])/.1,
              int(v=='甲'),int((v==m['A'])==(m['order']==0)),
              m['format'],m['wording'],m['story'],m['reverse'],int(len(hi)==6)]
        def simple(row):
            p=np.array([q for q,t in row])
            # Concentration, probability of >=2 and the top two outcomes, downside semivariance, skew.
            mu=p@np.arange(len(p))/100
            return np.array([-max(p)/20,sum(p[2:])/20,sum(p[-2:])/10,
                             p@np.minimum(np.arange(len(p))-mu,0)**2/10,skew(row,1)])
        cues=simple(hi)-simple(lo)
        out.append((r['id'],m['id'],folds[m['id']],r['role'],v,h,agree,base,cues))
    return tuple(out)


def matrix(rows,model):
    if model not in MODELS:raise ValueError(model)
    _,_,_,r,_,h,a,b,c=map(np.asarray,zip(*rows))
    # Allow different stable predictors by role, including a history-by-format term.
    if model!='none':
        b=np.column_stack((b,h,h*(2*b[:,13]-1),h*(2*b[:,17]-1)))
    if model.startswith('cues'):
        # Keep the v0.3 simulation encoding. Both cue models repeat the base
        # skew difference, reducing its effective L2 penalty in both models.
        b=np.column_stack((b,c,c*h[:,None]))
    x=np.column_stack((b*(r=='P')[:,None],b*(r=='D')[:,None]))
    if model in ('shared','cues'):
        x=np.column_stack((x,h*a))
    if model in ('role','cues_role'):
        x=np.column_stack((x,h*a*(r=='P'),h*a*(r=='D')))
    return x


def fit(x,y):
    def loss(b):
        z=x@b
        return np.sum(np.logaddexp(0,z)-y*z)+.5*(b@b),x.T@(expit(z)-y)+b
    est=minimize(loss,np.zeros(x.shape[1]),jac=True,method='L-BFGS-B',options={'maxiter':900,'ftol':1e-10})
    if not est.success:raise RuntimeError(est.message)
    if not np.all(np.isfinite(est.x)):raise RuntimeError('nonfinite coefficients')
    return est.x


def evaluate(responses):
    # 'responses' maps draft ID to a validated final letter, after binding run and message.
    bad={m for q,m,*_ in design() if responses.get(q) not in ('甲','乙')}
    rows=[z for z in design() if z[1] not in bad]
    if len(rows)<16*96:
        return {'skip':'less than 96 complete families','complete':len(rows)//16,
                'skipped_ids':sorted(bad)}
    m,k,r,y=map(np.asarray,zip(*[(m,k,r,float(responses[q]==v)) for q,m,k,r,v,*_ in rows]))
    ids,idx=np.unique(m,return_inverse=True)
    losses={}
    report={'complete':len(ids),'skipped_ids':sorted(bad),'fits':{},'against':{},
            'fit_failures':{},'unavailable':{}}
    for name in MODELS:
        X=matrix(rows,name)
        z=np.full(len(y),np.nan)
        try:
            for j in range(8):
                test=k==j
                if test.any():z[test]=X[test]@fit(X[~test],y[~test])
            if not np.all(np.isfinite(z)):raise RuntimeError('nonfinite predictions')
            if name in ('role','cues_role'):coef=fit(X,y)
        except (RuntimeError,ArithmeticError,np.linalg.LinAlgError) as exc:
            report['fit_failures'][name]=str(exc)
            continue
        ell=np.logaddexp(0,z)-z*y
        losses[name]=np.bincount(idx,ell)/16
        stats={'log_loss':float(ell.mean()),'brier':float(np.mean((expit(z)-y)**2)),
               'D_loss':float(ell[r=='D'].mean()),'P_loss':float(ell[r=='P'].mean())}
        if name in ('role','cues_role'):
            stats.update(P_change=float(coef[-2]),D_change=float(coef[-1]))
        report['fits'][name]=stats
    passed=True
    for target,benchmarks in (('role',('none','fixed','shared')),('cues_role',('cues','fixed'))):
        a=report['fits'].get(target)
        passed &= a is not None and a['D_change']<min(0,a['P_change'])
        for ref in benchmarks:
            if a is None or ref not in report['fits']:
                report['unavailable'][target+' vs '+ref]=[n for n in (target,ref) if n in report['fit_failures']]
                passed=False
                continue
            gain=losses[ref]-losses[target]
            wins=int(np.sum(gain>0))
            b=report['fits'][ref]
            # Descriptive noise scale only. Training folds overlap so this is not an inferential SE.
            margin=float(np.std(gain,ddof=1)/np.sqrt(len(ids)))
            report['against'][target+' vs '+ref]=dict(mean_delta=float(gain.mean()),margin=margin,
                wins=wins,by_group=dict(zip(ids.tolist(),gain.tolist())))
            passed &= gain.mean()>margin and wins>len(ids)/2 and a['D_loss']<b['D_loss'] and a['brier']<b['brier']
    report['predictive_screen_only']=bool(passed)
    return report


def simulate(scenario,seed):
    rng=np.random.default_rng(seed)
    result={}
    for q,m,k,r,v,h,a,b,c in design():
        z=(.3 if r=='P' else 1.1)*(b[1]+b[2])
        if scenario!='none':z+=1.4*h
        if scenario=='shared' or (scenario=='role' and r=='D'):z-=1.4*h*a
        if scenario=="weak" and r=="D":z-=.7*h*a
        if scenario=='cues' and r=='D':z+=h*c[0]
        result[q]=v if rng.random()<expit(z) else ('甲' if v=='乙' else '乙')
    return result


if __name__=='__main__':
    print('Synthetic only. Mean held-out log losses in order:',*MODELS)
    for i,s in enumerate(('none','fixed','shared','cues','role')):
        result=evaluate(simulate(s,510230+i))
        print(s,*[round(result['fits'][t]['log_loss'],5) for t in MODELS],
              'role screen',result['predictive_screen_only'])
