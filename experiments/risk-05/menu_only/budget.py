"""Off-peak CNY from archived Flash rates and actual historical output lengths."""
import math, csv, statistics
from build import ROOT,HERE
from collections import defaultdict

usage=defaultdict(list)
with (ROOT/"K568/continuation/data/attempts.csv").open(encoding="utf-8-sig") as f:
    for z in csv.DictReader(f):
        if z["state"]=="valid" and z["id"].startswith("K"):
            kind="check" if "check" in z["id"] else "N" if "baseline" in z["id"] else "history"
            usage[kind].append(int(z["completion"]))
for name,n in (("history",256),("N",128),("check",16)):
    assert len(usage[name])==n
for scenario in ("mean","p95","ceiling"):
    total=0
    for k,n in (("N",128),("history",512),("check",32)):
        o=sorted(usage[k])
        output={"mean":statistics.mean(o),"p95":o[math.ceil(.95*len(o))-1],"ceiling":65536}[scenario]
        inp=4096 if scenario=="ceiling" else 512
        total+=n*(inp+4*output)/1000000
    print(scenario,round(total,6))
