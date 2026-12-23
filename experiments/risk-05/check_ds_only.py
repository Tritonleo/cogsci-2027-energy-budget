"""Offline second implementation of the DS descriptive checks. Standard library only."""
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import datetime
from decimal import Decimal

import crosscheck_e2 as x
from crosscheck_e2 import require

OUT = x.BASE.parents[1] / "reports" / "risk-05-e2"
RUN = "05-e2-20261222-v1"


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def check_seal():
    seal = (x.BASE / "archive-DS.sha256").read_bytes()
    expected = {"DS-answers.jsonl", "DS-holds.jsonl"} | {f"DS-frames-{i:02d}.gz" for i in range(94)}
    for line in seal.decode().splitlines():
        digest, path = line.split("  ")
        name = path.removeprefix("e2-data/")
        require(path.startswith("e2-data/") and name in expected, "archive scope")
        with (x.BASE / path).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == digest, name)
        expected.remove(name)
    require(not expected, "missing files")
    return hashlib.sha256(seal).hexdigest()


def same(a, b):
    return len(a) == len(b) and all(math.isclose(l, r, abs_tol=1e-11) for l, r in zip(a, b))


def verify_items(plan, bill):
    with (OUT / "DS-items.csv").open(encoding="utf-8", newline="") as f:
        items = list(csv.DictReader(f))
    require([r["ticket"] for r in items] == list(plan), "ticket order")
    items = {r["ticket"]: r for r in items}
    holds = x.lines("e2-data/DS-holds.jsonl")
    require([h["ticket"] for h in holds] == list(plan) and all(
        h["micro_cny"] == 140000 and h["run_id"] == RUN and h["configuration"] == "DS" for h in holds), "holds")
    total = failed = known = 0
    counts = Counter()
    start = datetime.fromisoformat("2026-12-22T18:00:00+08:00")
    end = datetime.fromisoformat("2026-12-23T08:50:00+08:00")
    for r in x.lines("e2-data/DS-answers.jsonl"):
        item = items.pop(r["ticket"])
        require(r["sent"] and item["sent"] == "True" and r["run_id"] == RUN, r["ticket"])
        require(item["id"] == plan[r["ticket"]][0]["id"] and item["answer"] == (r.get("answer") or ""), "answer")
        y = item["answer"].strip()
        if r.get("error"):
            status = "error"
            failed += 140000
            upper = 140000
        else:
            require(start <= datetime.fromisoformat(r["begin"]) <= datetime.fromisoformat(r["end"]) < end, "rate")
            status = "length" if r["finish"] == "length" else (y if y in ("甲", "乙") else "format")
            u = r["usage"]
            exact = 100 * u["prompt_tokens"] - 98 * u.get("prompt_cache_hit_tokens", 0) + 400 * u["completion_tokens"]
            known += exact
            upper = (exact + 99) // 100
        require(status == item["result"] and r["micro_cny"] == upper, r["ticket"])
        counts["valid" if status in ("甲", "乙") else status] += 1
        total += upper
    require(not items and failed == bill["unknown_micro"] and total == bill["reserved_micro"] <= 85000000,
            "billing ceiling")
    require(Decimal(known) / 100000000 == Decimal(str(bill["cny_estimate"])), "known usage")
    return counts


def run():
    digest = check_seal()
    plan, core, leaders, _ = x.material()
    x.weights()
    audit = x.archive("DS", plan, core, leaders)
    summary = load("DS-summary.json")
    z = summary["frozen"]
    chain, bill = load("sequence.json"), load("billing.json")
    require(summary["archive_sha256"] == digest and summary["schedule_sha256"] == x.ORDERED, "seal")
    require(set(chain) == {"DS_T2"} and set(bill["configurations"]) == {"DS"}, "scope")
    test = chain["DS_T2"]
    require(summary["run_id"] == audit["run_id"] == bill["run_id"] == RUN, "run ID")
    require(summary["billing"] == bill["configurations"]["DS"] and bill["limit_micro"] == 85000000, "ledger")
    require(audit["quality"] == verify_items(plan, bill), "quality")
    require(z["descriptive_only"] and not audit["eligible"] and not test["tested"] and not test["passed"],
            "DS is descriptive only")
    require(z["arithmetic_gate"] == audit["arithmetic_gate"] and
            z["source_quality_ok"] == audit["source_quality_ok"], "interpretation checks")
    for k, n in audit["checks"].items():
        require(n == (z["checks"]["U"][k[2:] + "_correct"] if k.startswith("U_") else z["checks"][k]["correct"]), k)
    for k, v in audit["direction_bounds"].items():
        require(same(z["free"][k]["mean_bounds"], v), k)
    for k, v in audit["source_delta_bounds"].items():
        require(same(z["source_delta"][k]["mean_bounds"], v), k)
    t = z["free"]["T2"]
    for k, v in audit["T2"].items():
        require(same(t[k], v) if isinstance(v, tuple) else t[k] == v, k)
    require(t["mean_bounds"] == test["bounds"] and t["sensitivity_interval"] == test["ci"], "T2 record")
    require(math.isclose(t["mean_bounds"][1] - t["mean_bounds"][0], audit["missing"]["free"] / 256),
            "influence of missing slots")
    print(json.dumps(audit, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    run()
