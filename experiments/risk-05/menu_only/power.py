"""Planning simulation only. Inputs are hypothetical X probabilities."""
from score import *
rng=np.random.default_rng(270103)
w=weights(2000)
out=[]
for probs in [(0.7,0.3,0.3,0.3,0.3),(0.7,0.7,0.3,0.7,0.3),
              (0.7,0.5,0.3,0.5,0.3),(0.7,0.7,0.9,0.7,0.5),(0.5,)*5]:
    for stress in (False,True):
        p=np.broadcast_to(probs,(3000,16,5))
        if stress:
            p=rng.beta(5*p,5*(1-p))
        a=rng.random((*p.shape,4))<p[...,None]
        b=rng.random(a.shape)<p[...,None]
        if stress:
            b=np.where(rng.random(a.shape)<.30,a,b)
        counts=a.sum(3)+b.sum(3)
        runs=[evaluate(c,w)for c in np.split(counts,15)]
        pos,neg=[np.concatenate([z[i]for z in runs])for i in (5,6)]
        measures={**{k:pos[:,j]for j,k in enumerate(PRIMARY)},
                  "total_and_menus":pos[:,0]&pos[:,1],"total_and_disclose":pos[:,0]&pos[:,2],
                  "any_direction":(pos|neg).any(1)}
        out.append(dict(zip(ARMS,probs),stress=stress,batches=len(counts),
                        **{k:round(100*v.mean(),2) for k,v in measures.items()}))
with (HERE/"power.csv").open("w",newline="")as f:
    writer=csv.DictWriter(f,list(out[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(out)
