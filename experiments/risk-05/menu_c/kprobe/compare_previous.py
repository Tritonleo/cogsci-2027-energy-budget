"""Post hoc mirror-rule audit on completed material. Does not touch either archive."""

import csv
import json
from pathlib import Path

from design import OUT, write

root = Path(__file__).resolve().parents[4] / "reports"
gpath = root / "risk-05-k-final/data/groups.jsonl"
groups = {g["group"]: g["cat"] for g in map(json.loads, gpath.read_text().splitlines())}
data = []
for service, folder in [
    ("DeepSeek", "risk-05-k-final"),
    ("Kimi", "risk-05-k-final-kimi"),
]:
    with (root / folder / "tables/rule_predictions.csv").open(
        encoding="utf-8-sig"
    ) as f:
        rows = list(csv.DictReader(f))
    for name, c in groups.items():
        for h, rejected in enumerate(["PFQV", "FQPV"]):
            pair = [
                a + b
                for a, b in zip("UTDS", rejected)
                if all(i >= j for i, j in zip(c["Y"], c[a])) and sum(c[b]) > sum(c["X"])
            ]
            mirror = "Y" if pair else "X"
            r = [t for t in rows if t["id"].startswith(name + "-" + str(h))]
            assert len(r) == 16 and all(t["person"] == "XY"[h] for t in r)
            data.append(
                {
                    "model": service,
                    "group": name,
                    "history": h,
                    "n": 16,
                    "reference": "XY"[h],
                    "mirror": mirror,
                    "trigger": " ".join(pair),
                    "reference_hits": sum(t["physical"] == t["person"] for t in r),
                    "mirror_hits": sum(t["physical"] == mirror for t in r),
                }
            )
    conflict = [
        r for r in data if r["model"] == service and r["reference"] != r["mirror"]
    ]
    assert len(conflict) == 8 and all(r["history"] == 1 for r in conflict)
    print(
        service,
        sum(t["reference_hits"] for t in conflict),
        "/",
        sum(t["n"] for t in conflict),
        "in favor of benchmark on conflicts with mirror",
    )
write("previous_mirror.csv", data)
assert (OUT / "previous_mirror.csv").exists()
