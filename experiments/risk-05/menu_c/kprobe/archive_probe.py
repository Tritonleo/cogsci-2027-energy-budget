"""Local-only, post-freeze extraction. Never expose the ledger, response streams or request identifiers."""

import csv
import json
import sys
from pathlib import Path

from run_probe import CAP, HOLD, LIMIT, OUT, RUN, costs, pilot, recover, sha, verify


def export(folder, target):
    batch = verify()
    ledger = pilot.read(folder / "ledger.jsonl")
    assert (
        folder.name == RUN
        and ledger[0]["event"] == "start"
        and ledger[-1]["event"] == "end"
    )
    assert (
        ledger[0]["run"],
        ledger[0]["budget"],
        ledger[0]["hold"],
        ledger[0]["workers"],
    ) == (RUN, CAP, HOLD, LIMIT)
    assert ledger[-1]["stop"] == "complete"
    pending = {}
    ids = set()
    rows = {}
    counts = 0
    peak = upper = estimated = 0
    halves = 0
    for r in ledger[1:-1]:
        if r["event"] == "half":
            assert counts == len(rows) == 148 and not pending and not halves
            assert (r["settled"], r["estimate_e8"], r["upper_micro"]) == (
                148,
                estimated,
                upper,
            )
            halves += 1
            continue
        i = r["index"]
        job, b = batch[i - 1]
        if r["event"] == "reserve":
            assert (
                counts + 1 == i
                and i not in rows
                and i not in pending
                and (i <= 148 or halves == 1)
            )
            assert (
                all(r[k] == v for k, v in job.items())
                and sha(b) == r["sha256"]
                and r["hold"] == HOLD
            )
            counts += 1
            pending[i] = r["utc"]
            upper += HOLD
            peak = max(peak, upper)
            assert peak <= CAP and len(pending) <= LIMIT
            continue
        assert r["event"] == "settle" and i in pending
        a = recover(folder / f"{i:04d}.sse.gz", {"cap": 65536, "hold": HOLD})
        assert all(r[k] == v for k, v in a.items()) and a["receipt"] not in ids
        ids.add(a["receipt"])
        c = costs(a, pending.pop(i), r["utc"])
        assert all(r[k] == v for k, v in c.items())
        upper += c["upper_micro"] - HOLD
        estimated += c["estimate_e8"]
        answer = a["answer"].strip()
        assert a["finish"] == "stop" and answer in ("甲", "乙")
        rows[i] = (
            {k: job[k] for k in ("index", "id", "repeat")}
            | {"answer": answer}
            | {k: a[k] for k in ("finish", "input", "output", "cached")}
            | c
        )
    end = ledger[-1]
    assert not pending and halves == 1 and counts == len(rows) == len(ids) == 296
    assert len(list(folder.glob("*.sse.gz"))) == 296
    assert all(
        end[k] == v
        for k, v in {
            "issued": 296,
            "settled": 296,
            "invalid": 0,
            "truncated": 0,
            "unknown": 0,
            "estimate_e8": estimated,
            "upper_micro": upper,
            "peak_micro": peak,
        }.items()
    )
    target.mkdir(exist_ok=True)
    closure = {
        "requests": counts,
        "planned": 296,
        "unresolved": 0,
        "truncated": 0,
        "invalid": 0,
        "max_inflight": LIMIT,
        "hold_micro": HOLD,
        "budget_micro": CAP,
        "upper_micro": upper,
        "peak_reserved_micro": peak,
        "estimate_e8": estimated,
        "start": ledger[0]["utc"][:16] + "Z",
        "end": ledger[-1]["utc"][:16] + "Z",
        "half_check": "passed",
    }
    with (target / "answers.csv").open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, rows[1].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows[i] for i in range(1, 297))
    with (target / "closure.json").open("x") as f:
        f.write(json.dumps(closure, indent=2) + "\n")
    print(
        "Reconciled 296 unique responses. Verified one-shot order, half barrier, usage and holds."
    )


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 2
    export(Path(sys.argv[1]), OUT / "results")
