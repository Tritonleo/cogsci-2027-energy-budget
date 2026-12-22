"""Small sensitivity grid for the secondary prediction screen, not a power guarantee."""
from multiprocessing import Pool
import sys
from statistics import mean
from challenge import simulate,evaluate,MODELS

def trial(job):
    name,seed=job
    r=evaluate(simulate(name,seed))
    ok=r['predictive_screen_only']
    if '--initial' in sys.argv:
        ok=True
        for key,z in r['against'].items():
            name1,name2=key.split(' vs ')
            a,b=r['fits'][name1],r['fits'][name2]
            ok &= z['mean_delta']>0 and z['wins']>64 and a['D_change']<min(a['P_change'],0)
            ok &= a['D_loss']<b['D_loss'] and a['brier']<b['brier']
    return name,int(ok),[r['fits'][k]['log_loss'] for k in MODELS]

if __name__=='__main__':
    print('Synthetic generator, trials, positive screen, average loss:',*MODELS)
    scenarios=['none','fixed','shared','cues','weak','role']
    start=600000 if '--initial' in sys.argv else 700000
    with Pool(3) as p:
        out=p.map(trial,[(s,start+100*i+j) for i,s in enumerate(scenarios) for j in range(30)])
    for s in scenarios:
        z=[q for q in out if q[0]==s]
        print(s,len(z),sum(q[1] for q in z),*[round(mean(x),5) for x in zip(*(q[2] for q in z))])
