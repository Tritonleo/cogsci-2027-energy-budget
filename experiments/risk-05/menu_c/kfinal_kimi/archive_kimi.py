"""Reproduce the stripped Kimi ledger and, only at closure, the original tests."""

import csv, json, sys, os
from pathlib import Path
import collect as c
import review
import crosscheck as cc
import tables
from datetime import datetime

DEST = c.OUT / "records"
FIELDS = "index id repeat stage state finish answer input cached cache_write output thinking upper_micro estimate_e8".split()


def export(source, batch, cache):
    meta, rs, failed, _ = review.audit(source, batch, cache)
    public = []
    for key in ("started_utc", "as_of_utc"):
        meta[key] = datetime.fromisoformat(meta[key]).isoformat()
    for j, b in batch[: meta["issued"]]:
        i = j["index"]
        r = {k: j[k] for k in ("index", "id", "repeat", "stage")}
        if i in rs:
            z = rs[i]
            r.update(
                state="settled", finish=z["finish"], answer=c.score.valid(z) or "", upper_micro=z["micro_cny"]
            )
            for key in ("input", "cached", "cache_write", "output", "thinking", "estimate_e8"):
                v = z[key]
                assert type(v) is int and v >= 0 or (key == "thinking" and v is None)
                r[key] = v
        else:
            r.update(state="unresolved" if i in failed else "pending", upper_micro=c.HOLD)
        assert set(r).issubset(FIELDS)
        public.append({k: r.get(k, "") for k in FIELDS})
    DEST.mkdir(exist_ok=True)
    (DEST / "items.csv").write_bytes(tables.csvbytes(public))
    (DEST / "progress.json").write_text(json.dumps(meta, indent=2) + "\n")
    if meta["closed"] and meta["status"] == "complete":
        assert len(rs) == 800 and not failed
        a = c.score.evaluate(c.p.build(), rs)
        (DEST / "analysis.json").write_text(json.dumps(a, ensure_ascii=False, indent=2) + "\n")
    return meta


def reproduce():
    meta = json.loads((DEST / "progress.json").read_bytes())
    rows = list(csv.DictReader((DEST / "items.csv").open(encoding="utf-8-sig")))
    assert set(rows[0]) == set(FIELDS)
    assert len(rows) == meta["issued"] <= 800 and meta["run"] == c.RUN
    upper = cost = invalid = truncated = maxout = 0
    settled = {}
    for r, (j, body) in zip(rows, c.build()):
        assert all(r[k] == str(j[k]) for k in ("index", "repeat", "id", "stage"))
        assert r["answer"] in ("", "甲", "乙")
        if r["state"] == "settled":
            assert r["finish"] in ("stop", "length") and (r["finish"] == "stop" or not r["answer"])
            x, y, cache, write = map(int, [r[k] for k in ("input", "output", "cached", "cache_write")])
            assert 0 < x <= 4096 and 0 < y <= 65536 and min(cache, write) >= 0 and cache + write <= x
            assert not r["thinking"] or 0 <= int(r["thinking"]) <= y
            u = 13 * x + 68 * y
            assert u == int(r["upper_micro"]) and u * 100 - 1170 * cache == int(r["estimate_e8"])
            cost += u * 100 - 1170 * cache
            invalid += not r["answer"]
            truncated += r["finish"] == "length"
            maxout = max(maxout, y)
            settled[j["index"]] = r
        else:
            assert r["state"] in ("pending", "unresolved") and int(r["upper_micro"]) == c.HOLD
        upper += int(r["upper_micro"])
    assert len(settled) == meta["settled"] == meta["issued"] - meta["unsettled"]
    assert (maxout, invalid, truncated) == (meta["max_output"], meta["invalid"], meta["truncated"])
    assert upper / 1e6 == meta["upper_cny"] <= meta["peak_cny"] <= meta["budget_cny"] == 300
    assert cost / 1e8 == meta["estimate_cny"]
    if meta["closed"] and meta["status"] == "complete":
        assert len(settled) == 800
        a = json.loads((DEST / "analysis.json").read_bytes())
        q = cc.unpack()
        assert a == c.score.evaluate(c.p.build(), settled) == cc.recompute(q, rows)
        return meta, tables.render(q, rows)
    return meta, {}


if __name__ == "__main__":
    assert __debug__
    batch = c.verify()
    if len(sys.argv) == 3 and sys.argv[1] == "--private-source":
        source = Path(sys.argv[2])
        assert source.name == c.RUN
        export(source, batch, {})
    else:
        assert len(sys.argv) == 1
    meta, files = reproduce()
    for fn, blob in files.items():
        dst = c.OUT / "tables" / fn
        if dst.exists():
            assert dst.read_bytes() == blob
        else:
            dst.parent.mkdir(exist_ok=True)
            with dst.open("xb") as f:
                f.write(blob)
    print(meta)
