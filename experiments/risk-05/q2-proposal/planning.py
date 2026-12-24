"""Q2 planning. No calls. The E2 data can only inform free vs random."""
import csv,json
from pathlib import Path
import numpy as np
from scipy.stats import t

ROOT=Path(__file__).resolve().parents[3]
with (ROOT/'reports/risk-05-e2/replay/Q-groups.csv').open() as f:
    groups=[r for r in csv.DictReader(f) if r['matched']=='1']
assert len(groups)==32
a=np.array([[float(r['free_P_pooled_lo'])-float(r['random_P_pooled_hi']),
             float(r['free_P_pooled_hi'])-float(r['random_P_pooled_lo'])] for r in groups])
billing=json.loads((ROOT/'reports/risk-05-q1/billing.json').read_text())
print('E2 paired bounds',a.mean(axis=0))
for n in (16,32,48,64):
    rng=np.random.default_rng([512326,n])
    m=a[rng.integers(0,32,(20000,n))]
    u=rng.random((20000,n))
    print(n, 'questions',67*n,'at Q1 estimated and conservative average',
          *(round(67*n*billing[k]/1024,3) for k in ('reference_cny','upper_cny')))
    for swap in (0,.25,.5):
        x=np.where((u<swap)[:,:,None],-m[:,:,::-1],m)
        center,rad=x.mean(axis=2),(x[:,:,1]-x[:,:,0])/2
        sd=center.std(axis=1,ddof=1)+np.linalg.norm(rad,axis=1)/np.sqrt(n-1)
        lower=x[:,:,0].mean(axis=1)-t.ppf(.9875,n-1)*sd/np.sqrt(n)
        print('label swap',swap,'lower>0 rate',round(np.mean(lower>0),5))
