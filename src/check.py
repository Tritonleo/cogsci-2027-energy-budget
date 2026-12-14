"""Verify complete design, including rendered text, against independent settlements."""
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from design import ROOT, D, trials, parse
from oracle import evaluate, calibrate

GRIDS = {20:(10,[-16,-12,-11,-9,-5,-1,1,4,8]),30:(5,[-24,-16,-6,-4,-2,-1,1,4,12])}
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def key(row):
    if row['kind']=='A':
        return calibrate(row['B'],row['gain'],row['cost'])
    return evaluate(row['B'],row['sigma'],row['cost'])['best']

def verify(rows,pilot):
    if not __debug__:
        raise RuntimeError('Verification requires Python assertions')
    cells = defaultdict(Counter)
    a = defaultdict(Counter)
    matched = defaultdict(dict)
    assert len({r['id'] for r in rows})==len({r['seed'] for r in rows})==len(rows)
    assert len(rows)==(192 if pilot else 2256)
    for r in rows:
        text = r['prompt']
        b,s,sigma,k,cond = [r[x] for x in ('B','s','sigma','cost','condition')]
        c,grid = GRIDS[sigma]
        assert b==80-s and k==(0 if cond=='N' else c) and r['pair_cost']==c
        if r['kind']=='A':
            br=r['branch']
            reward={'fixed':40,'low':20,'high':60}[br]
            assert r['gain']==reward
            assert list(map(int,re.findall(r'\d+',text)))==[b,reward,k,120]
            assert key(r)==('能' if s<=reward-40-k else '不能')
            a[cond,br][s]+=1
            continue
        assert s in grid
        head,opt1,opt2,fee,last=text.splitlines()
        assert list(map(int,re.findall(r'\d+',head)))==[b,120]
        assert list(map(int,re.findall(r'\d+',fee)))==[k] and '只扣一次' in fee
        assert set([opt1[0],opt2[0]])==set('甲乙')
        options=[opt1,opt2]
        variable=next(o for o in options if '概率' in o)
        fixed=next(o for o in options if '固定' in o)
        assert list(map(int,re.findall(r'\d+',variable)))==[50,40-sigma,50,40+sigma]
        assert list(map(int,re.findall(r'\d+',fixed)))==[40]
        assert parse(r,variable[0])==('valid','variable') and parse(r,fixed[0])==('valid','fixed')
        assert (opt1==variable)==r['variable_first']
        assert key(r)==('fixed' if s+k<=0 else 'variable')
        variant=(r['template'],r['variable_first'],r['variable_label'])
        cells[sigma,s,cond][variant]+=1
        matched[sigma,s,variant,r['rep']][cond]=[head,opt1,opt2,fee.replace(f'扣除{k}单位','扣除X单位'),last]
    assert len(cells)==36 and len(a)==6
    for variants in cells.values():
        assert len(variants)==(4 if pilot else 12)
        assert set(variants.values())=={1 if pilot else 3}
    for prompts in matched.values():
        assert prompts['N']==prompts['C']
    calibration=[]
    for (cond,br),counts in sorted(a.items()):
        assert len(counts)==8 and set(counts.values())=={1 if pilot else 20}
        by_s={r['s']:r for r in rows if r['kind']=='A' and (r['condition'],r['branch'])==(cond,br)}
        assert Counter(key(r) for r in by_s.values())=={'能':4,'不能':4}
        for s,r in sorted(by_s.items()):
            calibration.append({k:r[k] for k in ['condition','branch','s','B','cost','gain']} |
                               {'final':r['B']+r['gain']-r['cost'],'correct':key(r)})
    pairs=[]
    for sigma,(c,grid) in GRIDS.items():
        for s in grid:
            n,cc=(evaluate(80-s,sigma,k) for k in (0,c))
            flip=n['best']!=cc['best']
            assert flip==(-c<s<0)
            match=s+c if s+c in grid else None
            if match is not None:
                assert cc==evaluate(80-match,sigma,0)
            pairs.append(dict(sigma=sigma,c=c,s=s,B=80-s,window=flip,matched_N_s=match,
                              **{'N_'+k:v for k,v in n.items()},**{'C_'+k:v for k,v in cc.items()}))
    assert sum(p['window'] for p in pairs)==6
    return pairs,calibration

def emit_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def main():
    out=ROOT/'results'/'design-v1.3'
    out.mkdir(parents=True,exist_ok=True)
    pilot=trials(True)
    formal=trials(False)
    pairs,a=verify(formal,False)
    assert verify(pilot,True)==(pairs,a)
    emit_csv(out/'pairs.csv',pairs)
    emit_csv(out/'calibration.csv',a)
    (out/'pilot.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in pilot))
    paths=[ROOT/'config/design.json',ROOT/'docs/protocol_v1.3.md',
           *[ROOT/'src'/f for f in ('design.py','oracle.py','check.py')],
           out/'pairs.csv',out/'calibration.csv',out/'pilot.jsonl']
    summary=dict(per_model=len(formal), planned_three_models=3*len(formal),technical=len(pilot),
                 paired_cells=len(pairs), flips=sum(p['window'] for p in pairs),
                 net_matches=sum(p['matched_N_s'] is not None for p in pairs),A_cells=len(a),
                 sha256={str(p.relative_to(ROOT)):sha(p) for p in paths})
    (out/'manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    main()
