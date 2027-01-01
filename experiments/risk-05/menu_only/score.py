"""Offline scoring. Inputs are sanitized terminal responses indexed by plan position."""
import argparse
import csv
from collections import Counter,defaultdict
import json
from pathlib import Path
import numpy as np
from validate import HERE,load,validate

ARMS=("N","M0","H0","M1","H1")
PRIMARY={
    "total0":[1,0,-1,0,0],
    "menus0":[1,-1,0,0,0],
    "disclose0":[0,1,-1,0,0],
    "selectivity":[0,-1,1,1,-1],
}
OTHER={"total1":[1,0,0,0,-1],"menus1":[1,0,0,-1,0],"disclose1":[0,0,0,1,-1]}


def weights(n):
    sets=json.loads((HERE.parents[2]/"K568/protocol/input/braid.json").read_text())
    rng=np.random.default_rng(270102)
    w=np.zeros((n,16),dtype=np.float32)
    for t in sorted({z["template"]for z in sets}):
        ix=[i for i,s in enumerate(sets)if s["template"]==t]
        assert len(ix)==8
        a=rng.choice(ix,(n,len(ix)))
        for i in ix:
            w[:,i]=(a==i).sum(axis=1)
    return w/16


def exact(d):
    # Each row is 16 integer group contrasts, possibly as large as ±16.
    lim=int(abs(d).max())*16
    a=np.zeros((len(d),2*lim+1),dtype=np.int32)
    a[:,lim]=1
    for col in abs(d.T):
        c=np.zeros_like(a)
        for k in np.unique(col):
            mask=col==k
            if not k:
                c[mask]=2*a[mask]
            else:
                c[mask,k:]+=a[mask,:-k]
                c[mask,:-k]+=a[mask,k:]
        a=c
    tails=abs(np.arange(-lim,lim+1))>=abs(d.sum(1))[:,None]
    return (a*tails).sum(1)/(2**16)


def evaluate(counts,w):
    matrix=np.array(list(PRIMARY.values()))
    d=(counts@matrix.T).transpose(0,2,1)
    shape=d.shape[:2]
    v=d.reshape(-1,16)
    p=exact(v).reshape(shape)
    order=p.argsort(axis=1)
    mult=np.take_along_axis(p,order,axis=1)*np.arange(len(PRIMARY),0,-1)
    adj=np.minimum(1,np.take_along_axis(np.maximum.accumulate(mult,axis=1),order.argsort(axis=1),axis=1))
    ci=np.percentile(v.astype(np.float32)@w.T,[2.5,97.5],axis=1)
    lo,hi=[x.reshape(shape)*12.5 for x in ci]
    pp=v.mean(1).reshape(shape)*12.5
    pos=(adj<=.05)&(lo>0)&(pp>=10)
    neg=(adj<=.05)&(hi<0)&(pp<=-10)
    small=(lo>-10)&(hi<10)
    return pp,p,adj,lo,hi,pos,neg,small


def valid(r):
    if (r.get("http_status")=="200" and r.get("finish_reason")=="stop" and
        r.get("error")=="" and (r.get("content")or "").strip() in ("甲","乙")):
        return r["content"].strip()
    return None


def score(rows,nboot=200000):
    prompts=load(HERE/"prompts.jsonl")
    plan=load(HERE/"plan.jsonl")
    validate(prompts,plan,json.loads((HERE/"params.json").read_text()))
    bank={q["id"]:q for q in prompts}
    records={}
    for r in rows:
        i=int(r["index"])
        if not (1<=i<=len(plan)) or i in records or r["body_sha256"]!=plan[i-1]["body_sha256"]:
            raise ValueError("unknown position, duplicate or request mismatch")
        records[i]=r
    x=np.zeros((16,5,4),int);miss=np.zeros_like(x)
    checks=Counter();repeats=defaultdict(list)
    for s in plan:
        r=bank[s["id"]];a=valid(records.get(s["index"],{}))
        if r["key"]:
            checks[r["arm"][1]]+=int(a==r["key"])
            checks["missing"]+=int(a is None)
            continue
        idx=(int(r["group"][1:])-1, ARMS.index(r["arm"]), "ABCD".index(r["form"]))
        miss[idx]+=int(a is None)
        x[idx]+=int(a=="甲乙甲乙"[idx[2]])
        repeats[r["id"]].append(a)
    w=weights(nboot)
    X=x.sum(2); M=miss.sum(2)
    ok=not M.any() and not checks["missing"] and min(checks["H"],checks["M"])>=15
    effects={}
    if ok:
        _,p,adj,_,_,pos,neg,small=evaluate(X[None],w)
    for j,(k,c) in enumerate({**PRIMARY,**OTHER}.items()):
        coeff=np.array(c)
        byform=(x*coeff[None,:,None]).sum(1)
        lo=byform+(miss*coeff.clip(max=0)[None,:,None]).sum(1)
        hi=byform+(miss*coeff.clip(min=0)[None,:,None]).sum(1)
        def bound(l,u,scale):
            return dict(pp_min=float(l.mean()*scale),pp_max=float(u.mean()*scale),
                        ci_min=float(np.percentile(w@l,2.5)*scale),ci_max=float(np.percentile(w@u,97.5)*scale))
        point=bound(lo.sum(1),hi.sum(1),12.5)
        point["by_format_bounds"]=[list(i) for i in zip(lo.mean(0)*50,hi.mean(0)*50)]
        # (BA drop) - (AB drop), where A,D display 甲乙 and B,C display 乙甲.
        sign=np.array([-1,1,1,-1])
        point["BA_minus_AB"]=bound(np.minimum(lo*sign,hi*sign).sum(1),np.maximum(lo*sign,hi*sign).sum(1),25)
        if k in PRIMARY and ok:
            point.update(p=float(p[0,j]),holm=float(adj[0,j]),
                         decision="positive"if pos[0,j]else "negative"if neg[0,j]else "small"if small[0,j]else "unclear")
        effects[k]=point
    complete=[pair for pair in repeats.values()if None not in pair]
    flips=sum(a!=b for a,b in complete)
    return dict(eligible=bool(ok),missing_predictions=int(M.sum()),checks=dict(checks),
                X_by_set_arm_format=x.tolist(),missing_by_set_arm_format=miss.tolist(),
                pairs_complete=len(complete),flips=flips,flips_max=flips+320-len(complete),effects=effects)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("responses",type=Path)
    args=parser.parse_args()
    with args.responses.open(encoding="utf-8-sig") as f:
        print(json.dumps(score(csv.DictReader(f)),indent=2))
