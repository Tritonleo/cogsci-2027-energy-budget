"""Independent reconstruct/check on the licensed local file. Run after validate.py."""
from collections import Counter, defaultdict
import csv
import sys
import numpy as np
from models import AMOUNTS, P, OUT, ROOT, SEED, designs, participants, signature
from validate import folds, split_people


def rows(path):
    with open(path,encoding='utf-8') as fp:
        return list(csv.DictReader(fp))


def check(path):
    y=participants(path)
    values=defaultdict(list)
    count=Counter()
    risky=Counter()
    with open(path,encoding='utf-8-sig') as raw:
        for r in csv.DictReader(raw,delimiter=';'):
            if (int(r['Need']),int(r['Catchtrial?']))!=(1,0) or int(r['Response']) not in (0,1):
                continue
            cell=(-int(r['Amount']),int(r['Probability']),('loss','gain')[int(r['Frame'])])
            k=(*cell,int(r['TP']))
            count[k]+=1
            risky[k]+=int(r['Response'])
            values[(*cell,r['Subject'])].append(int(r['Response']))
    old=rows(ROOT/'experiments'/'proposal-v2'/'wd_cells.csv')
    assert len(count)==192
    for r in old:
        if int(r['threshold'])!=0: continue
        k=(int(r['amount']),int(r['percent']),r['frame'],int(r['seconds']))
        assert (risky[k],count[k])==(int(r['risk_count']),int(r['valid_count']))
        del count[k]
    assert not count and len(values)==y.size
    people=sorted(set(k[-1] for k in values))
    for i,s in enumerate(people):
        block=[[[np.mean(values[a,p,f,s])*100 for f in ('gain','loss')] for p in P] for a in AMOUNTS]
        np.testing.assert_allclose(block,y[i])
    mats=designs()
    assert [np.linalg.matrix_rank(m) for m in mats.values()]==[1,2,5,2,3,4,3,4,3]
    for name,m in mats.items():
        np.testing.assert_allclose(m,m.T,atol=1e-12)
        np.testing.assert_allclose(m@m,m,atol=1e-12)
        if name in ('M1','M2','line_F','line_step_F','step_F'):
            assert abs(signature((m@np.arange(8)).reshape(4,2))[6])<1e-10
    ids=np.random.default_rng(SEED).permutation(27)
    x=split_people(y,1)[0]
    np.testing.assert_allclose(x[0],y[ids[:13]].mean(0).reshape(12,8))
    np.testing.assert_allclose(x[1],y[ids[13:]].mean(0).reshape(12,8))
    for fam,tr,te in folds(AMOUNTS):
        assert not np.any(tr&te) and te.sum()==3 and np.all(abs(AMOUNTS[te]-fam)<=1)
        t=y[ids[:13]][:,tr].mean(0).reshape(-1)
        X=np.tile(np.array([[1,min(p,60),f] for p in P for f in (1,2)]),(tr.sum(),1))
        fit=X[:8]@np.linalg.lstsq(X,t,rcond=None)[0]
        np.testing.assert_allclose(fit,mats['cap60_F']@x[0,tr].mean(0))
    for r in rows(OUT/'recovery.csv'):
        assert abs(sum(float(r[k] or 0) for k in [*mats,'tie'])-1)<1e-6
    for r in rows(OUT/'scores.csv'):
        group=[float(b['rmse']) for b in rows(OUT/'by_family.csv') if b['rule']==r['rule']]
        assert abs(np.mean(np.square(group))**.5-float(r['rmse']))<1e-6
    print('PASS: 192 old cells, 2592 person means, designs, folds, OLS, simulated mass and CV totals')


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run without -O')
    check(sys.argv[1])
