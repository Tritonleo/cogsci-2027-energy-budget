"""Post-collection consistency checks for numbers quoted in the report. Offline."""

from collections import Counter, defaultdict
from pathlib import Path
import csv, json
from itertools import combinations
from crosscheck import BASE, complete
from tables import render


def verify():
    assert __debug__
    q, rows, stats, meta = complete()
    for k, blob in render(q, rows).items():
        assert (BASE / "tables" / k).read_bytes() == blob
    data = list(csv.DictReader((BASE / "tables/rule_predictions.csv").open(encoding="utf-8-sig")))
    assert (
        len(data) == 768
        and len(rows) == 800
        and all(r["finish"] == "stop" and r["answer"] in ("甲", "乙") for r in rows)
    )
    assert stats["quality"] and stats["pooled"] == stats["robust"] == "pass"
    assert stats["controls"] == dict.fromkeys("ABCD", 8)
    assert stats["optimistic"] == stats["conservative"]
    assert [
        stats["disagreements"][k]["unequal"]
        for k in ("target", "other", "label", "position", "both", "repeat")
    ] == [754, 16, 16, 16, 16, 8]
    assert all(stats["conservative"]["merged"][k] == 2**-24 for k in ("p_same", "p_different"))
    assert all(r["p_target"] == 2**-24 for r in stats["conservative"]["formats"].values())
    assert Counter(r["id"][4:6] for r in data if r["physical"] == "X") == {
        "00": 192,
        "01": 188,
        "10": 3,
        "11": 1,
    }
    by_id = defaultdict(list)
    for r in data:
        by_id[r["id"]].append(r)

    def match(r):
        return r["person"] == r["physical"]

    assert all(r["person"] == r["local"] for r in data)
    assert Counter(sum(map(match, v)) for v in by_id.values()) == {2: 376, 1: 8}
    exc = [r for r in data if not match(r)]
    assert {r["id"] for r in exc} == set(
        "G08-01A G10-01C G12-01C G12-11C G13-01D G15-10B G17-10D G24-10A".split()
    )
    assert Counter(r["repeat"] for r in exc) == {"1": 4, "2": 4}
    assert Counter(r["id"][-1] for r in exc) == dict(A=2, B=1, C=3, D=2)
    assert len(set(r["id"][:3] for r in exc)) == 7
    assert sum(r["id"][4] != r["id"][5] for r in exc) == 7
    assert [sum(match(r) for r in data if r["one_step"] == c) for c in ("-",)] == [251]
    for k, reference, other in [
        ("pair_l1", 63, 1),
        ("pair_log", 47, 1),
        ("log_trace", 285, 3),
        ("bystander", 377, 7),
        ("invert", 383, 1),
    ]:
        vs = [r for r in data if r[k] != r["person"]]
        assert (sum(map(match, vs)), sum(r["physical"] == r[k] for r in vs)) == (reference, other)
    assert [sum(int(r[k]) for r in rows) for k in ("input", "cached", "output", "thinking")] == [
        237552,
        49152,
        5377533,
        5375933,
    ]
    assert sum(int(r["output"]) > 16384 for r in rows) == 4 and max(int(r["output"]) for r in rows) == 28613
    assert [sum(int(r["estimate_e8"]) for r in rows if r["repeat"] == rep) for rep in "120"] == [
        1078852800,
        1086937504,
        4161200,
    ]
    assert sum(int(r["estimate_e8"]) for r in rows) == 2169951504
    assert sum(int(r["upper_micro"]) for r in rows) == 21747684
    assert meta["peak_cny"] == 23.725344
    for h in ("00", "01", "10", "11"):
        for t in "ABCD":
            assert all(match(r) for r in by_id["G01-" + h + t])
    print("All report checks passed.")


if __name__ == "__main__":
    verify()
