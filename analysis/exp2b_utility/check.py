"""Independent log-versus-mean check via integer products and counts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from math import prod, log, isclose
import audit

with TemporaryDirectory() as directory:
    tmp = Path(directory)
    audit.run(tmp, True)
    assert (tmp/"counts.csv").read_bytes()==(audit.HERE/"counts.csv").read_bytes()
    cells = audit.read_csv(tmp/"cells.csv")
    assert len(cells)==16*8*3*sum(len(p)+1 for p in audit.GRIDS.values())
    sets = {z["group"]: z for z in audit.json.loads((audit.ROOT/"protocol/input/braid.json").read_text())}
    checked=0
    for r in cells:
        if r["family"]!="CRRA" or r["param"]!="1":
            continue
        g=sets[r["group"]]
        menu=g["menus"][2*int(r["h"])+int(r["A"])]
        t=g["B"+r["B"]]
        assert sum(t["X"])>sum(t["Y"]) and prod(t["X"])<prod(t["Y"])
        eps=float(r["eps"])
        def score(f):
            margins=[f(t[i])-f(t[j]) for i,j in zip("USTDHW",menu,strict=True)]
            return sum(log(1-eps if x>0 else eps if x<0 else .5) for x in margins)
        assert isclose(float(r["log_BF_XY"]),score(sum)-score(prod),abs_tol=1e-8)
        checked+=1
    assert checked==len(sets)*8*3
    for r in audit.read_csv(tmp/"counts.csv"):
        assert sum(int(r[k]) for k in ("X","Y","tie","unclassified"))==len(sets)
    print("Verified product comparisons:",checked)
