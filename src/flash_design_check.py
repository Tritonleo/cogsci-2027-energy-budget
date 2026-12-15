"""Design sensitivity per cost setting. No empirical choices are inputs to this simulation."""
import numpy as np
from check import emit_csv
from power import cf_interval
from final_check import OUT


def run(sims=20000):
    rows=[]
    for rho in (0.0,0.1,0.3):
        for change in (0.,.1,.2):
            seed=[2026121503,round(rho*100),round(change*100)]
            rng=np.random.default_rng(seed)
            # Draw C successes and N failures. Both have mean (1+D)/2.
            p=(1+change)/2
            shape=(sims,6,12)
            if rho:
                strength=(1-rho)/rho
                prob=rng.beta(p*strength,(1-p)*strength,size=shape)
            else:
                prob=p
            x=rng.binomial(3,prob,size=shape)
            for method in ['cell','variant']:
                counts,n=(x.sum(axis=2),36) if method=='cell' else (x.reshape(sims,-1),3)
                mid,lower,upper=cf_interval(counts,n)
                found=(lower>0).mean()
                rows.append(dict(method=method,within_prompt_rho=rho,D=change,simulations=sims,
                                 estimate=float(mid.mean()),positive_detection=float(found),
                                 negative_detection=float((upper<0).mean()),
                                 coverage=float(((lower<=change)&(upper>=change)).mean()),
                                 mc_se=float(np.sqrt(found*(1-found)/sims))))
    return rows


if __name__=='__main__':
    emit_csv(OUT/'single_model_sensitivity.csv',run())
