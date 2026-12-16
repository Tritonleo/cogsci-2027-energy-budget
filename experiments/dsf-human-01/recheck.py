"""Post-hoc, offline cross-check. No scorer imports, no subject data written."""
import csv
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import fmean as avg, median, quantiles

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'reports' / 'dsf-human-01-audit'
CORE = ('05', '08', '18', '19')
EXTRA = ('06', '07', '17', '20')
ALL = CORE + EXTRA
F = ('gain','loss')
POS = ('sure','gamble')

def lines(path):
    return list(map(json.loads,(HERE/path).read_text().splitlines()))

def human(path):
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()=='c954eb04021afd6bf5ea83f831ae8f9036b0470addc1531938582f577a86f016'
    cells=defaultdict(lambda:defaultdict(list))
    for r in csv.DictReader(data.decode('utf-8-sig').splitlines(),delimiter=';'):
        if r['Need']!='1' or r['Catchtrial?']!='0' or r['Response']=='9999':
            continue
        key=(abs(int(r['Amount'])),int(r['Probability']),F[1-int(r['Frame'])])
        cells[key][r['Subject']].append(100*int(r['Response']))
    assert len(cells)==96 and sum(len(s) for z in cells.values() for s in z.values())==5098
    return {k:{person:avg(s) for person,s in z.items()} for k,z in cells.items()}

def parsed():
    rd=lines('raw/answers.jsonl')
    questions={z['id']:z for z in lines('questions.jsonl')}
    assert len(rd)==len({r['response_hash'] for r in rd})==160 and len(questions)==64
    assert sum(2*r['prompt_tokens']+8*r['completion_tokens'] for r in rd)==3860280
    values={}; info={}; missing=[]; costs=defaultdict(list)
    for row in rd:
        arm=row['arm']
        assert row['finish']=='stop' and row['done'] and row['http']==200 and row['model']=='deepseek-flash'
        q=questions[row['id']]
        intro,x,y,task=q['prompt'].splitlines()
        gamble=next(line for line in (x,y) if 'chance' in line)
        fixed=next(line for line in (x,y) if 'chance' not in line)
        p,loss,amount=map(int,re.findall(r'\d+',gamble))
        k,b=map(int,re.findall(r'\d+',fixed))
        frame='gain' if 'Keep' in fixed else 'loss'
        pos='gamble' if gamble==x else 'sure'
        role='predict' if 'percentage' in task else 'self'
        assert p+loss==100 and amount==b and k*100==b*(p if frame=='gain' else loss)
        assert 'There is no minimum.' in intro and '104-trial' in intro and '5600' in intro
        assert (q['task'],q['frame'],q['first'],q['sure'])==(role,frame,pos,fixed[0])
        oid=q['offer']
        assert info.setdefault(oid,(amount,p,gamble[0]))==(amount,p,gamble[0])
        result=row['answer'].strip()
        if role=='self':
            assert result in {'A','B'}
            value=int(result==gamble[0])*100
        elif result.isascii() and result.isdigit() and len(result)<=3 and int(result)<=100:
            value=int(result)
        else:
            missing.append((arm,row['id']))
            value=None
        key=(arm,role,oid,frame,pos)
        assert key not in values
        values[key]=value
        costs[arm,role].append(row['peak_micro_cny']/1e6)
    assert len(missing)==3 and all(a=='off' for a,q in missing)
    for arm in ('low','high','off'):
        group=CORE if arm=='high' else ALL
        assert all((arm,*t) in values for t in product(['self','predict'],group,F,POS))
    return values,info,missing,{a+'_'+r:avg(c) for (a,r),c in costs.items()}

def participant_split(people,info,values):
    # Fit four probability-specific means on other people AND different offers.
    # Repeated splits are descriptive sensitivity checks, not independent samples.
    ids=sorted({person for z in people.values() for person in z})
    assert len(ids)==27
    keys=list(product(CORE,F))
    train={p:[k for k in people if k[0] not in (20,40) and k[1]==p] for p in [30,40,60,70]}
    assert all(len(v)==20 for v in train.values())
    y={arm:[avg(values[arm,'predict',o,f,pos] for pos in POS) for o,f in keys]
       for arm in ('low','high')}
    seed=20261216
    rng=random.Random(seed)
    stats=defaultdict(list)
    for _ in range(2000):
        group=rng.sample(ids,27)
        def val(k,subset):
            return avg(people[k][i] for i in subset if i in people[k])
        ref={p:avg(val(k,group[:13]) for k in ks) for p,ks in train.items()}
        test=[val((*info[o][:2],f),group[13:]) for o,f in keys]
        def err(z):
            return avg(abs(a-b) for a,b in zip(z,test,strict=True))
        base=err([ref[info[o][1]] for o,f in keys])
        high=err(y['high'])
        stats['empirical_mae'].append(base)
        stats['high_mae'].append(high)
        stats['high_minus_empirical_mae'].append(high-base)
        stats['low_minus_high_mae'].append(err(y['low'])-high)
        stats['human_high_minus_low_p'].append(
            avg(v for v,(o,f) in zip(test,keys) if info[o][1]>50)-
            avg(v for v,(o,f) in zip(test,keys) if info[o][1]<50))
    def describe(v):
        cuts=quantiles(v,n=40,method='inclusive')
        return dict(median=median(v),p025=cuts[0],p975=cuts[-1],positive=sum(x>0 for x in v))
    return dict(seed=seed,splits=2000,reference_people=13,test_people=14,
                reference_offers=40,test_offers=4,stats={k:describe(v) for k,v in stats.items()})

def main(path):
    people=human(path)
    h={k:avg(z.values()) for k,z in people.items()}
    values,info,missing,costs=parsed()
    target={(o,f):h[*info[o][:2],f] for o,f in product(ALL,F)}
    with (HERE/'human.csv').open() as fin:
        for row in csv.DictReader(fin):
            assert abs(target[row['offer'],row['frame']]-float(row['people_pct']))<1e-7
    prior={p:avg(v for (amount,q,f),v in h.items() if amount not in (20,40) and q==p)
           for p in [30,40,60,70]}
    reference=json.loads((ROOT/'reports'/'dsf-human-01'/'summary.json').read_text())
    out=dict(archive_n=len(values),invalid=missing,mean_cost_cny=costs,
             p_only_reference_from_other_40=prior,groups={})
    records=[]
    for group,offers in [('shared4',CORE),('other4',EXTRA),('extended8',ALL)]:
        cells=list(product(offers,F))
        mid=lambda z,o:avg(z[o,f] for f in F)
        diff=lambda z,o:z[o,'loss']-z[o,'gain']
        def contrast(z):
            return (avg(mid(z,o) for o in offers if info[o][1]>50)
                    -avg(mid(z,o) for o in offers if info[o][1]<50))
        def mae(z):
            return avg(abs(z[k]-target[k]) for k in cells)
        def rmse(z):
            return math.sqrt(avg((z[k]-target[k])**2 for k in cells))
        def f(z):
            return avg(diff(z,o) for o in offers)
        human_f=f(target)
        def band_means(z):
            return [avg(mid(z,o) for o in offers if (info[o][1]>50)==hi) for hi in (False,True)]
        ref={k:prior[info[k[0]][1]] for k in cells}
        g=out['groups'][group]=dict(human_f=human_f,human_band_means=band_means(target),human_high_minus_low_p=contrast(target),
            reference_p_only_mae=mae(ref),reference_p_only_rmse=rmse(ref))
        for arm in (['off','low','high'] if group=='shared4' else ['off','low']):
            v=lambda o,fr,pos:values[arm,'self',o,fr,pos]
            moves=Counter(v(o,'loss',s)-v(o,'gain',s) for o,s in product(offers,POS))
            predictions={(o,fr):[values[arm,'predict',o,fr,pos] for pos in POS] for o,fr in cells}
            keys=2*len(offers)
            z=g[arm]=dict(toward_risk=moves[100],toward_sure=moves[-100],matched=keys,
                          self_f=(moves[100]-moves[-100])*100/keys,
                          switch=(keys-moves[0])*100/keys,
                          order_switch=avg(abs(v(o,fr,'sure')-v(o,fr,'gamble')) for o,fr in cells),
                          pred_n=sum(x is not None for xs in predictions.values() for x in xs))
            if z['pred_n']==4*len(offers):
                pred={k:avg(a) for k,a in predictions.items()}
                flat={k:mid(pred,k[0]) for k in cells}
                msem=avg((mid(pred,o)-mid(target,o))**2 for o in offers)
                msef=avg((diff(pred,o)-diff(target,o))**2 for o in offers)/4
                assert math.isclose(msem+msef,rmse(pred)**2)
                z.update(mae=mae(pred),rmse=rmse(pred),pred_f=f(pred),flat_mae=mae(flat),
                         flat_rmse=rmse(flat),mae_level=avg(abs(mid(pred,o)-mid(target,o)) for o in offers),
                         mean_item_f_error=avg(abs(diff(pred,o)-diff(target,o)) for o in offers),
                         high_minus_low_p=contrast(pred),predicted_band_means=band_means(pred),mse_level=msem,mse_frame_contribution=msef)
                if group!='extended8':
                    for o in offers:
                        records.append(dict(group=group,arm=arm,offer='W'+o,amount=info[o][0],
                            p=info[o][1],gamble=info[o][2],human_gain=target[o,'gain'],
                            human_loss=target[o,'loss'],predicted_gain=pred[o,'gain'],
                            predicted_loss=pred[o,'loss'],human_f=diff(target,o),predicted_f=diff(pred,o),
                            no_frame_prediction=mid(pred,o),p_only_reference=prior[info[o][1]]))
            if group!='other4':
                base=reference[group][arm]
                for k in ['self_f','switch','order_switch','pred_n','mae','rmse','pred_f']:
                    if base[k] is not None:
                        assert abs(z[k]-base[k])<1e-7,(group,arm,k)
                assert abs(human_f-base['human_f'])<1e-7
    out['split_check']=participant_split(people,info,values)
    # The unqueried whole-ten point values. Human data are public and already examined.
    out['next_integer_offers_human_means']=[avg(v for (a,p,fr),v in h.items()
        if a in (60,80) and (p>50)==hi) for hi in (False,True)]
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/'offer-check.csv').open('w',newline='') as fobj:
        writer=csv.DictWriter(fobj,fieldnames=records[0].keys(),lineterminator='\n')
        writer.writeheader()
        for rec in records:
            writer.writerow({k:round(x,6) if isinstance(x,float) else x for k,x in rec.items()})
    (OUT/'audit.json').write_text(json.dumps(out,indent=2)+'\n')
    for k,g in out['groups'].items():
        print(k,'human',round(g['human_high_minus_low_p'],3),'reference MAE',round(g['reference_p_only_mae'],3))
        for a in ('low','high'):
            if a in g:
                print(a,{name:round(g[a][name],4) for name in ('mae','flat_mae','mae_level','mean_item_f_error','high_minus_low_p','mse_level','mse_frame_contribution')})
    print(costs)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    main(Path(sys.argv[1]))
