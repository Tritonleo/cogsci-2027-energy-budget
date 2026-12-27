"""Audit raw receipts in private. Export only typed, allow-listed research fields.
No network, no model access, no raw IDs or arbitrary strings in exported records.
"""

from collections import Counter
from pathlib import Path
from hashlib import sha256
from datetime import datetime
import csv, json, sys, os
import design as p
import collect as run
from score import valid, evaluate

COLUMNS = (
    "index",
    "id",
    "repeat",
    "state",
    "finish",
    "answer",
    "input",
    "cached",
    "output",
    "thinking",
    "factor",
    "upper_micro",
    "estimate_e8",
)


def snapshot(folder, seen):
    assert __debug__ and folder.name == run.RUN
    data = p.build()
    schedule = data[3]
    src = (folder / "ledger.jsonl").read_bytes()
    events = [json.loads(line) for line in src.split(b"\n")[:-1]]
    start = events.pop(0)
    assert (
        start["event"] == "start"
        and start["run"] == run.RUN
        and start["budget"] == run.CAP
        and start["hold"] == run.HOLD
    )
    reserves, settles = {}, {}
    receipts = set()
    failed = set()
    upper = peak = estimate = 0
    closed = False
    reason = "collecting"
    for row in events:
        assert not closed
        i = row.get("index")
        e = row["event"]
        if e == "reserve":
            assert i == len(reserves) + 1 and row["hold"] == run.HOLD
            assert all(row[k] == v for k, v in schedule[i - 1].items())
            assert not failed and len(reserves) - len(settles) < 4
            reserves[i] = row
            upper += run.HOLD
            peak = max(peak, upper)
            assert peak <= run.CAP
        elif e == "settle":
            assert i in reserves and i not in settles and i not in failed
            path = folder / f"{i:04d}.sse.gz"
            if i not in seen:
                seen[i] = run.recover(path, dict(cap=65536, hold=run.HOLD))
            rec = seen[i]
            assert all(row[k] == v for k, v in rec.items())
            assert rec["receipt"] not in receipts
            receipts.add(rec["receipt"])
            costs = run.costs(rec, reserves[i]["utc"], row["utc"])
            assert all(row[k] == v for k, v in costs.items())
            settles[i] = row
            upper += costs["upper_micro"] - run.HOLD
            estimate += costs["estimate_e8"]
        elif e == "unknown":
            assert i in reserves and i not in settles and i not in failed
            failed.add(i)
            reason = "unknown"
        elif e == "end":
            assert (
                row["issued"],
                row["settled"],
                row["peak_micro"],
                row["upper_micro"],
                row["estimate_e8"],
            ) == (len(reserves), len(settles), peak, upper, estimate)
            closed = True
            reason = row["stop"]
            assert reason in ("complete", "budget", "unknown")
            if reason == "complete":
                assert len(settles) == 800
        else:
            raise ValueError("unexpected event")
    public = []
    for i, job in reserves.items():
        rec = settles.get(i)
        pub = {k: job[k] for k in ("index", "id", "repeat")}
        if rec is None:
            pub.update(state="unresolved" if i in failed else "pending", upper_micro=run.HOLD)
        else:
            for k in COLUMNS[6:]:
                assert type(rec[k]) == int and rec[k] >= 0
                pub[k] = rec[k]
            assert rec["finish"] in ("stop", "length")
            pub.update(finish=rec["finish"], answer=valid(rec) or "", state="settled")
        public.append(pub)
    meta = dict(
        run=run.RUN,
        started_utc=datetime.fromisoformat(start["utc"]).isoformat(),
        as_of_utc=datetime.fromisoformat(events[-1]["utc"]).isoformat() if events else None,
        issued=len(reserves),
        settled=len(settles),
        unsettled=len(reserves) - len(settles),
        estimated_cny=estimate / 1e8,
        upper_cny=upper / 1e6,
        peak_cny=peak / 1e6,
        budget_cny=100,
        closed=closed,
        status=reason,
    )
    result = evaluate(data, settles) if closed and reason == "complete" else None
    return public, meta, result


def save(folder, seen):
    public, meta, result = snapshot(folder, seen)
    dest = p.OUT / "records"
    dest.mkdir(exist_ok=True)
    with (dest / "items.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(public)
    for k, o in [("progress", meta), ("analysis", result)]:
        if o is not None:
            (dest / (k + ".json")).write_text(json.dumps(o, ensure_ascii=False, indent=2) + "\n")
    return meta


def reproduce():
    dest = p.OUT / "records"
    meta = json.loads((dest / "progress.json").read_text())
    checks = list(csv.DictReader((dest / "items.csv").open(encoding="utf-8-sig")))
    data = p.build()
    assert len(checks) == meta["issued"]
    settled = {}
    upper = estimate = 0
    for i, r in enumerate(checks, 1):
        job = data[3][i - 1]
        assert all(str(job[k]) == r[k] for k in ("index", "id", "repeat"))
        assert r["answer"] in ("", "甲", "乙")
        if r["state"] == "settled":
            f, x, y, c = map(int, [r[k] for k in ("factor", "input", "output", "cached")])
            assert 0 <= c <= x <= 4096 and 0 < y <= 65536 and f in (1, 2)
            u = f * (x + 4 * y)
            cost = 100 * u - 98 * f * c
            assert cost == int(r["estimate_e8"]) and u == int(r["upper_micro"])
            estimate += cost
            settled[i] = r
        else:
            assert r["state"] in ("pending", "unresolved") and int(r["upper_micro"]) == run.HOLD
        upper += int(r["upper_micro"])
    assert (
        len(settled) == meta["settled"]
        and estimate / 1e8 == meta["estimated_cny"]
        and upper / 1e6 == meta["upper_cny"] <= 100
    )
    if meta["closed"] and meta["status"] == "complete":
        assert evaluate(data, settled) == json.loads((dest / "analysis.json").read_text())
    return meta


if __name__ == "__main__":
    run.verify()
    if len(sys.argv) == 2:
        save(Path(sys.argv[1]), {})
    print(reproduce())
