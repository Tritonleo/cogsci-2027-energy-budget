"""Reliability diagnostic of the separate W&D human benchmark, no model data."""
from pathlib import Path
import csv, hashlib, json, sys
import numpy as np

source=Path(sys.argv[1])/'Wyszynski_Diederich_2021_DATA.csv'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='c954eb04021afd6bf5ea83f831ae8f9036b0470addc1531938582f577a86f016'
with source.open(encoding='utf-8-sig') as f:
    rows=[r for r in csv.DictReader(f,delimiter=';') if r['Catchtrial?']=='0' and r['Need']=='1' and r['Response']!='9999']
ids=sorted({r['Subject'] for r in rows})
offers=sorted({(abs(int(r['Amount'])),int(r['Probability'])) for r in rows})
assert (len(ids),len(offers))==(27,48)
outcomes=np.full((27,48,2,2),np.nan)
for r in rows:
    key=(ids.index(r['Subject']),offers.index((abs(int(r['Amount'])),int(r['Probability']))),
         int(r['Frame']),{1:0,3:1}[int(r['TP'])])
    assert np.isnan(outcomes[key]) and r['Response'] in ('0','1')
    outcomes[key]=float(r['Response'])
n=np.isfinite(outcomes).sum(axis=-1)
p=np.nansum(outcomes,axis=-1)/np.where(n,n,np.nan)
def effect(mat):
    return (mat[...,0]-mat[...,1])*100

whole=np.nanmean(p,axis=0)
assert abs(effect(whole).mean()-10.802)<0.00051
seed=20261216
rng=np.random.default_rng(seed)
samples=np.array([rng.permutation(27) for i in range(2000)])
left=np.nanmean(p[samples[:,:13]],axis=1)
right=np.nanmean(p[samples[:,13:]],axis=1)
assert np.isfinite(left).all() and np.isfinite(right).all()
def corr(a,b):
    x=a-a.mean(axis=1,keepdims=True)
    y=b-b.mean(axis=1,keepdims=True)
    return (x*y).sum(axis=1)/np.sqrt((x*x).sum(axis=1)*(y*y).sum(axis=1))

def spread(x):
    return np.quantile(x,[.025,.5,.975]).round(4).tolist()
x,y=effect(left),effect(right)
out=dict(source='https://osf.io/37myc/',seed=seed,splits=len(x),participants=len(ids),valid=len(rows),offers=len(offers),
         summary='2.5%, 50%, 97.5% of repeated participant splits, descriptive only',
         loss_keep_pct=(whole.mean(axis=0)*100).round(4).tolist(),
         average_frame_pp=round(float(effect(whole).mean()),4),
         individual_frame_pp=spread(np.nanmean(effect(p),axis=1)),
         both_halves_positive_overall=int(((x.mean(axis=1)>0)&(y.mean(axis=1)>0)).sum()),
         absolute_gap_overall_pp=spread(abs(x.mean(axis=1)-y.mean(axis=1))),
         by_offer_frame_pearson=spread(corr(x,y)),
         by_offer_level_pearson=spread(corr(left.mean(axis=2),right.mean(axis=2))),
         by_offer_frame_rmse_pp=spread(np.sqrt(((x-y)**2).mean(axis=1))))
print(out)
(Path(__file__).resolve().parents[2]/'reports'/'pilot-v2-02'/'human_split.json').write_text(json.dumps(out,indent=2)+'\n')
