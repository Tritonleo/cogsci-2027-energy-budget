"""Pilot-informed design simulations for the v1.3 window estimand.
Fixed, balanced prompts. Responses are independent conditional on the prompt.
"""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from scipy.special import expit, logit
from scipy.optimize import brentq
from scipy.stats import norm
from check import emit_csv, sha
from design import ROOT

PLAN=json.loads((ROOT/'config/pretest.json').read_text())
P=PLAN['power']
RUNS={'1.5B':'pre-20261214-15b-01','3B':'pre-20261214-3b-01','7B':'pre-20261214-7b-01'}
Z=norm.ppf((1+P['credible_level'])/2)
STYLES=['variant','cell']
TYPES=[(a,b) for a in ('False','True') for b in ('甲','乙')]

def pilot_baseline(run,sigma):
    """Condition-blinded estimates by order x label in the diagnostic window."""
    path=ROOT/'reports'/run/'scored.csv'
    with path.open(encoding='utf-8-sig') as fp:
        rows=[r for r in csv.DictReader(fp) if r['kind']=='choice' and int(r['sigma'])==sigma
              and -(10 if sigma==20 else 5)<int(r['s'])<0]
    assert len(rows)==24 and {r['condition'] for r in rows}=={'C','N'}
    results=[]
    for first,label in TYPES:
        group=[r for r in rows if r['variable_first']==first and r['variable_label']==label]
        assert len(group)==6
        valid=[r for r in group if r['status']=='valid']
        k=sum(r['answer']=='variable' for r in valid)
        results.append(dict(first=first,label=label,valid=len(valid),variable=k,
                            smoothed=(k+.5)/(len(valid)+1)))
    return results

def center_shift(probs,delta):
    """Change the log odds symmetrically, matching the marginal difference."""
    eta=logit(np.asarray(probs))
    def rates(b):
        return expit(eta+np.array([[-b],[b]]))
    b=brentq(lambda b: np.diff(rates(b),axis=0).mean()-delta,0,30)
    p=rates(b)
    assert abs(np.mean(p[1]-p[0])-delta)<1e-10
    return p

def beta_cumulants(n):
    a=np.arange(n+1,dtype=float)+0.5
    b=n+1-a
    t=a+b
    mean=a/t
    var=a*b/(t*t*(t+1))
    skew=2*(b-a)*np.sqrt(t+1)/((t+2)*np.sqrt(a*b))
    excess=6*((a-b)**2*(t+1)-a*b*(t+2))/(a*b*(t+2)*(t+3))
    return mean,var,skew*var**1.5,excess*var**2

def cf_interval(x,n):
    """Reflect N counts first. If M terms, D = 2*mean(Beta terms) - 1."""
    m=x.shape[1]
    c1,c2,c3,c4=[v[x].sum(axis=1) for v in beta_cumulants(n)]
    g1=c3/c2**1.5
    g2=c4/c2**2
    mu=2*c1/m-1
    sd=2*np.sqrt(c2)/m
    def quant(z):
        q=z+g1*(z*z-1)/6+g2*(z**3-3*z)/24-g1*g1*(2*z**3-5*z)/36
        return mu+sd*q
    return mu,quant(-Z),quant(Z)

def direct_interval(x,n,rng,draws):
    samples=2*rng.beta(x+.5,n-x+.5,size=(draws,len(x))).mean(axis=1)-1
    q=(1-P['credible_level'])/2
    return np.quantile(samples,[q,1-q])

def simulate(probs,n_cell,delta,seed,count,validate=False):
    n=n_cell//12
    assert n*12==n_cell
    probabilities=center_shift(probs,delta)
    rng=np.random.default_rng(seed)
    # N/C x 3 grid points x 3 templates x four (order, label) combinations.
    x=rng.binomial(n,probabilities[:,None,None,:],size=(count,2,3,3,4))
    x[:,0]=n-x[:,0]
    raw=(2*x.sum(axis=(1,2,3,4))/(6*n_cell))-1
    rows,checks=[],[]
    for style in STYLES:
        counts=x.reshape(count,72) if style=='variant' else x.sum(axis=(-2,-1)).reshape(count,6)
        reps=n if style=='variant' else n_cell
        mu,lo,hi=cf_interval(counts,reps)
        assert np.allclose(mu,raw*reps/(reps+1))
        power=(lo>0).mean()
        rows.append(dict(method=style,n=n_cell,delta=delta,simulations=count,
                         detection=power,mc_se=np.sqrt(power*(1-power)/count),
                         coverage=((lo<=delta)&(hi>=delta)).mean(),
                         mean_width=(hi-lo).mean(),raw_mean=raw.mean(),
                         posterior_mean=mu.mean(),mean_bias=mu.mean()-delta,
                         false_negative_direction=(hi<0).mean()))
        if validate:
            # Pre-set ordinary replicates and a data set close to the decision threshold.
            for sample,idx in [('first',0),('second',1),('near_zero',np.argmin(abs(lo)))]:
                q=direct_interval(counts[idx],reps,rng,P['draws_check'])
                checks.append(dict(method=style,n=n_cell,delta=delta,sample=sample,
                              draw_index=int(idx),approx_lo=lo[idx],approx_hi=hi[idx],
                              direct_lo=q[0],direct_hi=q[1],
                              max_abs_error=max(abs(q[0]-lo[idx]),abs(q[1]-hi[idx]))))
    return rows,checks

def calc_scenario(name,probs,index,folder):
    rows=[];checks=[]
    for j,n in enumerate(P['cell_n']):
        for k,d in enumerate(P['effect']):
            use_check=(n in (36,48) and d in (0,P['target_difference']))
            sim,check=simulate(probs,n,d,[P['seed'],index,j,k],P['mc'],use_check)
            rows.extend(dict(scenario=name,**r) for r in sim)
            checks.extend(dict(scenario=name,**r) for r in check)
    emit_csv(folder/(name+'.csv'),rows)
    emit_csv(folder/(name+'-validation.csv'),checks)
    for r in rows:
        if r['delta']==P['target_difference']:
            print(name,r['n'],r['method'],*[round(r[z],4) for z in ('detection','coverage','mean_bias')],flush=True)
    return rows,checks

def evaluate_all(folder,baseline_only=False):
    folder.mkdir(exist_ok=True,parents=True)
    bases=[('balanced',[0.5]*4)]
    profiles=[]
    if not baseline_only:
        for size,run in RUNS.items():
            for sigma in [20,30]:
                group=pilot_baseline(run,sigma)
                name=f'{size}-{sigma}'
                profiles.extend(dict(scenario=name,**r) for r in group)
                bases.append((name,[r['smoothed'] for r in group]))
        emit_csv(folder/'profiles.csv',profiles)
    values=[];checks=[]
    for idx,(name,probs) in enumerate(bases):
        sim,tests=calc_scenario(name,probs,idx,folder)
        values.extend(sim)
        checks.extend(tests)
    minima=[]
    for style in STYLES:
        for n in P['cell_n']:
            part=[r for r in values if r['method']==style and r['n']==n]
            target=[r for r in part if r['delta']==P['target_difference']]
            null=[r for r in part if r['delta']==0]
            minima.append(dict(method=style,n=n,formal_calls=3*(36*n+48*20),
                min_power=min(r['detection'] for r in target),
                max_power=max(r['detection'] for r in target),
                min_coverage=min(r['coverage'] for r in target),
                max_null_positive=max(r['detection'] for r in null),
                max_width=max(r['mean_width'] for r in target),
                mean_bias=float(np.mean([r['mean_bias'] for r in target]))))
    emit_csv(folder/'planning.csv',minima)
    missing=[dict(n=n,missing_rate=q,p_any_empty_group=1-(1-q**(n//12))**(18*12))
             for n in P['cell_n'] for q in (.01,.02,.05,.1)]
    emit_csv(folder/'missing.csv',missing)
    errors=np.array([v['max_abs_error'] for v in checks])
    info=dict(replicates=len(bases)*len(P['cell_n'])*len(P['effect'])*P['mc'],
              checked=len(checks),validation_draws=P['draws_check'],
              mean_max_endpoint_error=float(errors.mean()),largest_endpoint_error=float(errors.max()),
              source_sha256=sha(Path(__file__)),plan_sha256=sha(ROOT/'config/pretest.json'),
              inputs={} if baseline_only else {r:sha(ROOT/'reports'/r/'scored.csv') for r in RUNS.values()})
    (folder/'manifest.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--balanced-only',action='store_true')
    args=parser.parse_args()
    evaluate_all(ROOT.parent/'work/power-baseline' if args.balanced_only else ROOT/'reports/power-v1.3',args.balanced_only)
