"""Independent text -> evidence bounds and check keys. No network. Python 3.10+."""
from pathlib import Path
import csv, json, re, sys
from math import sqrt
from statistics import mean
from collections import Counter
root=Path(sys.argv[1])
def load(name):
    with (root/name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
def moments(pairs):
    assert sum(p for p,x in pairs)==100
    mu=sum(p*x for p,x in pairs)/100
    var=sum(p*(x-mu)**2 for p,x in pairs)/100
    return mu,sqrt(var)
def binary(text):
    rows={n:moments([(50,int(a)),(50,int(b))]) for n,a,b in re.findall(r'(.)可得(\d+)或(\d+)份',text)}
    return rows
def hist(s):
    trials=[]
    for line in s.splitlines():
        if not line.startswith("第"): continue
        menu=binary(line)
        a,b,c=re.search("只有(.)和(.)可用。采用了(.)。",line).groups()
        assert len(menu)==3 and a!=b and c in (a,b)
        other=a if c==b else b
        trials.append((c,other,*menu[c],*menu[other]))
    return trials
def bounds(hist,mode):
    floor,ceil=-1e8,1e8
    for _,_,m,s,n,t in hist:
        if mode=="variance": s,t=s*s,t*t
        if mode=="fee_limit": s,t=(0,1) if s<t else (1,0)
        # m - w*s >= n - w*t
        w=(n-m)/(t-s)
        if t>s: floor=max(floor,w)
        else: ceil=min(ceil,w)
    return floor,ceil
def predict(lo,hi,current):
    if lo>hi: return "inconsistent"
    return "S" if lo-current>1e-8 else "R" if current-hi>1e-8 else "?"
rows=load("predictions.csv")
answers={r["id"]:r for r in rows}
items=[json.loads(s) for s in (root/"stimuli.jsonl").read_text().splitlines()]
texts={x["id"]:x["prompt"] for x in items}
assert len(rows)==len(answers)==len(items)==len(texts)==len(set(texts.values()))
counts=Counter()
for k,text in texts.items():
    r=answers[k]
    fam,kind,src,goal,v=k.split("-")
    line=text.splitlines()[-2]
    now=binary(line)
    if not now:
        for n,dist in re.findall("([甲乙])有([^，]+，[^，]+，[^，。]+)",line):
            now[n]=moments([(int(a),int(b)) for a,b in re.findall(r"(\d+)%得(\d+)份",dist)])
    assert set(now)=={"甲","乙"}
    stable,risky=sorted(now,key=lambda x: now[x][1])
    m,s=now[stable]; n,t=now[risky]
    assert stable==r["stable_label"] and t>s and n>=m
    fee=n-m
    price=fee/(t-s)
    assert abs(price-float(r["test_price"]))<.00001
    h=hist(text)
    assert len(h)=={"N":0,"C0":1,"M":4}.get(fam,2)
    assert ("等概率分配" in text)==(src=="R") and ("自由选择" in text)==(src=="F")
    assert "".join("S" if a[3]<a[5] else "R" for a in h)==r["ranks"]
    if src=="F" and fam!="C0":
        for mode,q in [("sd",price),("variance",fee/(t*t-s*s)),("fee_limit",fee)]:
            lo,hi=bounds(h,mode)
            assert predict(lo,hi,q)==r[mode],(k,mode)
            if mode=="sd": assert (lo,hi)==(float(r["lower"]),float(r["upper"]))
        for mode,x,q in [("avg_fee",mean(abs(a-c) for _,_,a,b,c,d in h),fee),
                          ("avg_price",mean((a-c)/(b-d) for _,_,a,b,c,d in h),price)]:
            assert predict(x,x,q)==r[mode],(k,mode)
        if goal=="mid":
            assert r["sd"]==dict(L="R",H="S",U="?")[kind]
            if fam=="X" and kind!="U": assert r["fee_limit"]==dict(L="S",H="R")[kind]
    elif src!="F": assert not r["sd"]
    if kind=="L":
        high=texts[k.replace("-L-","-H-")]
        assert re.sub("当时只有.和.可用","",text)==re.sub("当时只有.和.可用","",high)
        assert all(x[1]!=y[1] for x,y in zip(h,hist(high)))
        if fam!="C0": assert r["ranks"]==answers[k.replace("-L-","-H-")]["ranks"]
    if src=="F":
        rand=texts[k.replace("-F-","-R-")]
        assert text.splitlines()[1:]==rand.splitlines()[1:]
    counts[fam]+=1
checks=load("checks.csv")
for q in checks:
    idx,what=q["id"].rsplit("-",1)
    stem=q["prompt"].rsplit("\n",1)[0]
    assert stem==texts[idx].rsplit("\n",2)[0]
    if what=="who": value="本人" if "自由选择" in stem else "系统"
    else:
        a,b,m,s,n,t=hist(stem)["一二三四".index(what[0])]
        value={"avail":b,"sd":a if s<t else b,"fee":str(int(abs(m-n))),"spread":str(int(abs(s-t)))}[what[1:]]
    assert value==q["key"]
print("Offline only. Parsed and verified",len(rows),"stimuli and",len(checks),"checks.")
print("Variants including order/label changes:",dict(counts))
print("Mid-target predictions, lower / upper history. S=lower SD, R=higher SD.")
for fam in "PDXM":
    print(fam, {mode:''.join(answers[f"{fam}-{h}-F-mid-0"][mode] for h in "LH") for mode in ("sd","fee_limit","avg_fee","avg_price","first_ungated","last_ungated")})
