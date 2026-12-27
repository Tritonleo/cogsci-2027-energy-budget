"""Offline audit and local authorization for the NEXT 200 only after an untruncated checkpoint."""

import sys, json, os
from pathlib import Path
import collect as c
from collect import require, sha


def audit(folder, batch, cache=None):
    if cache is None:
        cache = {}
    blob = (folder / "ledger.jsonl").read_bytes()
    entries = [json.loads(line) for line in blob.split(b"\n")[:-1]]
    start = entries[0]
    require(
        start["event"] == "start"
        and start["run"] == c.RUN
        and start["budget"] == c.CAP
        and start["hold"] == c.HOLD
    )
    issued = peak = upper = est = invalid = length = maxout = boundary = 0
    receipts = set()
    records = {}
    failed = set()
    reason = "collecting"
    closed = False
    for e in entries[1:]:
        require(not closed)
        k = e.get("index")
        typ = e["event"]
        if typ == "reserve":
            require(not failed and not boundary and k == issued + 1 and k <= 800 and e["hold"] == c.HOLD)
            require(all(e[key] == v for key, v in batch[issued][0].items()))
            if issued % 4 == 0:
                require(len(records) == issued and upper + 4 * c.HOLD <= c.CAP)
            issued += 1
            upper += c.HOLD
            peak = max(peak, upper)
            require(peak <= c.CAP)
        elif typ in ("settle", "unknown"):
            require(0 < k <= issued and k not in records and k not in failed)
            if typ == "unknown":
                failed.add(k)
                reason = "unknown"
                continue
            if k not in cache:
                cache[k] = c.recover(folder / f"{k:04d}.sse.gz")
            rec = cache[k]
            require(rec["receipt"] not in receipts and all(e[name] == v for name, v in rec.items()))
            receipts.add(rec["receipt"])
            records[k] = rec
            upper += rec["micro_cny"] - c.HOLD
            est += rec["estimate_e8"]
            length += rec["finish"] == "length"
            invalid += c.score.valid(rec) is None
            maxout = max(maxout, rec["output"])
        elif typ in ("checkpoint", "end"):
            for key, v in dict(
                length=length,
                invalid=invalid,
                max_output=maxout,
                upper_micro=upper,
                estimate_e8=est,
                peak_micro=peak,
            ).items():
                require(e[key] == v)
            if typ == "checkpoint":
                require(not boundary and e["n"] == issued == len(records) and issued in (200, 400, 600, 800))
                boundary = issued
                reason = "checkpoint"
            else:
                reason = e["stop"]
                require(reason in ("budget", "funds", "unknown", "truncation", "complete"))
                require(e["issued"] == issued and e["settled"] == len(records))
                if reason == "complete":
                    require(boundary == 800 and not failed)
                closed = True
        elif typ == "continue":
            require(boundary == e["n"] == issued and issued in (200, 400, 600) and length == 0)
            boundary = 0
            reason = "collecting"
        else:
            raise ValueError("unknown event type")
    meta = dict(
        run=c.RUN,
        started_utc=start["utc"],
        as_of_utc=entries[-1]["utc"],
        issued=issued,
        settled=len(records),
        unsettled=issued - len(records),
        truncated=length,
        invalid=invalid,
        max_output=maxout,
        estimate_cny=est / 1e8,
        upper_cny=upper / 1e6,
        peak_cny=peak / 1e6,
        budget_cny=300,
        status=reason,
        closed=closed,
    )
    return meta, records, failed, sha(blob)


def allow(folder, n, meta, digest):
    require(n in (200, 400, 600) and meta["status"] == "checkpoint" and not meta["closed"])
    require(meta["truncated"] == 0 and meta["issued"] == n == meta["settled"] and meta["unsettled"] == 0)
    require(sha((folder / "ledger.jsonl").read_bytes()) == digest)
    c.save(folder / f"allow-{n}", digest.encode())


if __name__ == "__main__":
    os.umask(0o077)
    m, records, _, digest = audit(c.WORK, c.verify())
    print(m)
    if len(sys.argv) == 3 and sys.argv[1] == "--release-reviewed":
        allow(c.WORK, int(sys.argv[2]), m, digest)
        print("Released after clean checkpoint", sys.argv[2])
