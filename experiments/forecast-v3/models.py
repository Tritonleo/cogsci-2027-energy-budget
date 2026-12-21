"""Offline forecasts. Axes: participant, amount, no-loss probability, frame."""
import csv
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'reports' / 'forecast-v3'
AMOUNTS = np.array([19,20,21,39,40,41,59,60,61,79,80,81])
P = np.array([30,40,60,70],float)
SOURCE = 'c954eb04021afd6bf5ea83f831ae8f9036b0470addc1531938582f577a86f016'
SEED = 20261216
PRIMARY = ('M1','M2','M3')


def participants(file):
    raw = Path(file).read_bytes()
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError('Wrong W&D file')
    rows = [r for r in csv.DictReader(raw.decode('utf-8-sig').splitlines(), delimiter=';')
            if r['Need']=='1' and r['Catchtrial?']=='0' and r['Response']!='9999']
    ids = sorted({r['Subject'] for r in rows})
    assert len(ids)==27 and len(rows)==5098
    y = np.full((27,12,4,2,2),np.nan)
    for r in rows:
        k = (ids.index(r['Subject']), list(AMOUNTS).index(abs(int(r['Amount']))),
             list(P).index(int(r['Probability'])), {'0':1,'1':0}[r['Frame']],
             {'1':0,'3':1}[r['TP']])
        assert np.isnan(y[k]) and r['Response'] in ('0','1')
        y[k]=int(r['Response'])*100
    assert np.isfinite(y).any(-1).all()
    return np.nanmean(y,axis=-1)


def designs():
    p=np.repeat(P,2)
    f=np.tile([-.5,.5],4)
    a=np.ones(8)
    g=(p>50).astype(float)
    d=np.repeat(np.eye(4),2,axis=0)
    # Each matrix maps an 8-cell training mean vector to fitted values.
    def project(*cols):
        X=np.column_stack(cols)
        assert np.linalg.matrix_rank(X)==X.shape[1]
        return X@np.linalg.pinv(X)
    return dict(M1=project(a),M2=project(a,p-50),M3=project(d,f),
                mean_F=project(a,f),line_F=project(a,p-50,f),
                four_only=project(d),step_F=project(a,g,f),
                line_step_F=project(a,p-50,g,f),
                cap60_F=project(a,np.minimum(p,60)-50,f))


def predict(train, rule):
    """Fit along the final eight balanced cells. Shape may include many folds."""
    fitted=np.broadcast_to(np.repeat(P,2),train.shape) if rule is None else train@rule.T
    return fitted.clip(0,100)


def signature(m):
    """m ends in (4,2), ordered p ascending, frame keep,loss."""
    y=m.mean(axis=-1)
    u,v=y[...,1]-y[...,0],y[...,3]-y[...,2]
    return np.stack([*np.moveaxis(y,-1,0),u,v,u-v,
                     y[...,2:].mean(-1)-y[...,:2].mean(-1),
                     (m[...,1]-m[...,0]).mean(-1)],axis=-1)


SIG=('p30','p40','p60','p70','d30_40','d60_70','C','G','F')
