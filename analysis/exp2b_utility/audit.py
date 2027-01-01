"""Offline sensitivity analysis for #6. Python 3.10+, standard library only."""
import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "K568"
DATA = ROOT / "continuation/data/replacement"
ACCEPTED = "USTDHW"
GRIDS = {
    "CRRA": (0, .1, .25, .5, .75, 1, 1.5, 2, 3, 5),
    "CARA": (0, .0005, .001, .0025, .005, .01, .02, .04),
    "mean_min": (0, .025, .05, .1, .2, .4, .75, 1, 2, 4),
    "loss_mean": (1, 1.25, 1.5, 2, 2.25, 3, 4, 6),
    "loss_median": (1, 1.25, 1.5, 2, 2.25, 3, 4, 6),
}
mean = statistics.fmean


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def emit(path, data):
    with path.open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, list(data[0]), lineterminator="\n")
        out.writeheader()
        for row in data:
            out.writerow({k: round(v, 9) if isinstance(v, float) else v for k, v in row.items()})


def sign(x):
    return 1 if x > 1e-11 else -1 if x < -1e-11 else 0


def utility(x, family, p, anchor):
    if family == "CRRA":
        return mean(math.log(z / 150) if p == 1 else
                    math.expm1((1-p)*math.log(z / 150))/(1-p) for z in x)
    if family == "CARA":
        return mean(-math.exp(-p*z) for z in x) if p else mean(x)
    if family == "mean_min":
        return mean(x)+p*min(x)
    if family in ("loss_mean", "loss_median"):
        return mean(min(t-anchor, 0)*p + max(t-anchor, 0) for t in x)
    raise ValueError(family)


def likelihood(v, menu, eps):
    prob = {-1: eps, 0: .5, 1: 1-eps}
    return math.prod(prob[sign(v[c]-v[r])] for c, r in zip(ACCEPTED, menu, strict=True))


def evaluate(s, family, h, a, b, eps):
    jobs = s[f"B{b}"]
    menu = s["menus"][2*h+a]
    today = jobs["X"] + jobs["Y"]
    anchor = statistics.median(today) if family == "loss_median" else mean(today)
    types = []
    for p in GRIDS[family]:
        v = {k: utility(x, family, p, anchor) for k, x in jobs.items()}
        types.append((p, sign(v["X"]-v["Y"]), likelihood(v, menu, eps)))
    assert types[0][1] == 1
    # Compare each type to risk neutrality. Record raw preference evidence
    # separately from forecast evidence when the two types favor the same job.
    null = types[0][2]
    for p, who, alt in types:
        raw = math.log(null/alt)
        yield str(p), "Y" if who < 0 else "X" if who > 0 else "indifferent", raw, raw if who < 0 else None
    # A second calculation integrates likelihoods within each forecast class.
    # Equal prior weight per grid node within class. Omit indifferent nodes.
    lx = [v for _, w, v in types if w == 1]
    ly = [v for _, w, v in types if w == -1]
    bf = math.log(mean(lx)/mean(ly)) if lx and ly else None
    yield "grid", "split" if bf is not None else "one_class", None, bf


def observed(sets):
    rows = read_csv(DATA/"answers.csv")
    diag = read_csv(DATA/"diagnostic_groups.csv")
    obs = {}
    assert len(sets) == len(diag) == 16
    for s in sets:
        g = s["group"]
        d, = [v for v in diag if v["group"] == g]
        items = [r for r in rows if r["group"] == g and r["test"] == "2"]
        core = [r for r in items if r["kind"] == "prediction"]
        base = [r for r in items if r["kind"] == "baseline"]
        assert all(r["state"] == "valid" and r["response"] in ("X", "Y") and
                   (r["answer"]==r["Xlabel"])==(r["response"]=="X") for r in core+base)
        assert len(core)==16 and len(base)==8 and {r["form"] for r in core} == {d["form"]}
        assert d["template"] == s["template"]
        def count(items):
            return sum(r["response"]=="X" for r in items)
        matched = [r for r in base if r["form"] == d["form"]]
        assert len(matched)==2
        assert [count(core), count(matched), count(base)] == [int(d[f]) for f in ("core_x","match_x","base_x")]
        for h in (0,1):
            y = [r for r in core if int(r["h"])==h]
            assert len(y)==8 and len({(r["A"],r["B"],r["rep"]) for r in y})==8
            obs[g,h] = dict(group=g, h=h, X_of_8=count(y), matched_X_of_2=count(matched),
                            change_pp=100*(count(y)/8-count(matched)/2))
    return obs


def run(out, full=False):
    if not __debug__:
        raise ValueError("Run Python without -O so validation is active")
    if ROOT.resolve() in (out.resolve(), *out.resolve().parents):
        raise ValueError("Keep outputs outside frozen K568")
    out.mkdir(parents=True, exist_ok=True)
    src = ROOT/"protocol/input/braid.json"
    sets = json.loads(src.read_text(encoding="utf-8"))
    obs = observed(sets)
    grid, records, detail = [], [], []
    for s in sets:
        assert s["menus"] == ["PQJVFZ","PQFVJZ","QVFPJZ","QVJPFZ"]
        for h in (0,1):
            # Positive control on the original piecewise utilities.
            for a in (0,1):
                for b in (0,1):
                    jobs = s[f"B{b}"]
                    for i,bonus in enumerate(s["bonuses"]):
                        v = {k:sum(t+sum(z for r,z in bonus.items() if t>=int(r)) for t in x) for k,x in jobs.items()}
                        assert sign(v["X"]-v["Y"]) == 1-2*i
                        assert math.isclose(likelihood(v,s["menus"][2*h+a],.1),.9**6 if h==i else .9**4*.1**2)
    for eps in (.05,.1,.2):
        for family in GRIDS:
            for h in (0,1):
                cells = {}
                for s in sets:
                    for a in (0,1):
                        for b in (0,1):
                            for param,kind,raw,llr in evaluate(s,family,h,a,b,eps):
                                key = (param,s["group"])
                                cells.setdefault(key,[]).append((kind,llr))
                                if full:
                                    detail.append(dict(family=family,param=param,eps=eps,group=s["group"],h=h,A=a,B=b,
                                                       candidate=kind,raw_log_ratio=raw,log_BF_XY=llr,
                                                       odds_if_equal_prior=math.exp(llr) if llr is not None else None))
                for param in [str(p) for p in GRIDS[family]]+["grid"]:
                    counts=Counter()
                    for s in sets:
                        g = s["group"]
                        vals = cells[param,g]
                        assert len(vals)==4 and len(set(x for x,_ in vals))==1
                        valid = vals[0][1] is not None
                        llr = mean(v for _,v in vals) if valid else None
                        direction = {1:"X", -1:"Y", 0:"tie"}[sign(llr)] if valid else "unclassified"
                        counts[direction]+=1
                        counts["mixed"]+=int(valid and min(v for _,v in vals)<-1e-11 and max(v for _,v in vals)>1e-11)
                        change=obs[g,h]["change_pp"]
                        counts["down"]+=int(change<0)
                        counts["Y_down"]+=int(direction=="Y" and change<0)
                        counts["X_down"]+=int(direction=="X" and change<0)
                        if param=="grid" or full:
                            records.append(dict(family=family,param=param,eps=eps,**obs[g,h],candidate=vals[0][0],
                                                mean_log_BF=llr,direction=direction))
                    grid.append(dict(family=family,param=param,eps=eps,h=h,
                                     **{k:counts[k]for k in ("X","Y","tie","unclassified","mixed","down","Y_down","X_down")}))
    emit(out/"counts.csv",grid)
    emit(out/("all_sets.csv" if full else "grid_sets.csv"),records)
    if full:
        emit(out/"cells.csv",detail)
    for r in grid:
        if r['eps']==.1 and r['param']=='grid':
            print(' '.join(str(x)for x in r.values()))
    print('Input SHA256')
    for p in (src,DATA/'diagnostic_groups.csv',DATA/'answers.csv'):
        print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument('--out',type=Path,default=HERE)
    cli.add_argument('--full',action='store_true',help='also export each menu and each parameter by set')
    args=cli.parse_args()
    run(args.out,args.full)
