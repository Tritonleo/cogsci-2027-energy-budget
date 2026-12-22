"""Small sensitivity grid for the secondary prediction screen, not a power guarantee."""
from multiprocessing import Pool
from statistics import mean
from challenge import simulate,evaluate,MODELS

def trial(job):
    name,seed=job
    r=evaluate(simulate(name,seed))
    return name,int(r['predictive_screen_only']),[r['fits'][k]['log_loss'] for k in MODELS]

if __name__=='__main__':
    print('Synthetic generator, trials, positive screen, average loss:',*MODELS)
    scenarios=['none','fixed','shared','cues','weak','role']
    with Pool(3) as p:
        out=p.map(trial,[(s,600000+100*i+j) for i,s in enumerate(scenarios) for j in range(30)])
    for s in scenarios:
        z=[q for q in out if q[0]==s]
        print(s,len(z),sum(q[1] for q in z),*[round(mean(x),5) for x in zip(*(q[2] for q in z))])
