"""Post hoc checks for the crossing argument, Figure 2, Kimi, term flags and token counts.

Only reads the published observation tables and materials. No requests.
"""

from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path
import csv
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
INITIAL = REPORTS / "risk-05-k-final"
KIMI = REPORTS / "risk-05-k-final-kimi"
PROBE = REPORTS / "risk-05-k-probe"
LAST = REPORTS / "risk-05-k-last"
sys.path.insert(0, str(ROOT / "experiments/risk-05/menu_c/kprobe"))
import design as m


def rows(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def check_paths(cat, choices, h):
    total = {k: sum(v) for k, v in cat.items()}
    assert total["Y"] < total["X"]
    assert all(total[t] != total["X"] for t in cat if t != "X")
    crossings = {(a, b) for a, b in choices if total[a] < total["X"] < total[b]}
    edges = set(choices)
    for a, b in permutations(cat, 2):
        if cat[a] != cat[b] and all(x >= y for x, y in zip(cat[a], cat[b])):
            assert total[a] > total[b]
            edges.add((a, b))
    assert not any("X" in e or "Y" in e for e in choices)

    def reachable(start, omit):
        seen = {start}
        for _ in range(len(cat)):
            seen |= {b for a, b in edges - omit if a in seen}
        return seen

    assert ("X" in reachable("Y", set())) == bool(h)
    assert ("Y" in reachable("X", set())) != bool(h)
    # Removing every observed upward crossing must break every path from Y to X.
    assert "X" not in reachable("Y", crossings)
    return bool(crossings)


def paths():
    original = [
        json.loads(s) for s in (INITIAL / "data/groups.jsonl").read_text().splitlines()
    ]
    assert len(original) == 24
    for item in original:
        for h, rejects in enumerate(("PFQV", "FQPV")):
            assert check_paths(item["cat"], set(zip("UTDS", rejects)), h) == bool(h)
    for g in m.DATA:
        for k in (0, 1):
            cat = m.payoffs(g, k)
            for l in (0, 1):
                for h in (0, 1):
                    cross = check_paths(cat, set(m.moves(h, l).items()), h)
                    assert cross == bool(h or k)
    example = m.DATA[0]
    assert example["id"] == "N01"
    assert [
        (m.payoffs(example, k)["T"][2], m.payoffs(example, k)["D"][2]) for k in (0, 1)
    ] == [(256, 254), (260, 250)]
    assert [sum(m.payoffs(example, 1)[a]) for a in "TDXQSV"] == [
        552,
        548,
        550,
        554,
        517,
        556,
    ]
    print("Crossing deletion verified on 48 original and 64 transfer histories.")


def kimi():
    data = rows(KIMI / "tables/rule_predictions.csv")
    assert len(data) == 768
    near = {r["id"][:3] for r in data if r["person"] != r["pair_l1"]}
    assert near == {"G01", "G02", "G04", "G08"}
    for h, n in [("X", 326), ("Y", 268)]:
        part = [r for r in data if r["person"] == h]
        assert len(part) == 384 and sum(r["physical"] == h for r in part) == n
    for group, pair in zip(sorted(near), [(14, 6), (5, 16), (8, 15), (6, 14)]):
        for conflict, count in zip([True, False], pair):
            part = [
                r
                for r in data
                if r["id"].startswith(group)
                and (r["person"] != r["pair_l1"]) == conflict
            ]
            assert len(part) == 16 and len({r["person"] for r in part}) == 1
            assert sum(r["person"] == r["physical"] for r in part) == count
        print(group, "benchmark responses when conflicting, agreeing:", pair)


def transfer():
    data = [
        r for r in rows(PROBE / "results/questions_answers.csv") if r["kind"] == "core"
    ]
    pred = {r["id"]: r for r in rows(PROBE / "predictions.csv")}
    cells = defaultdict(list)
    conflicts = []
    for r in data:
        x = pred[r["id"]]
        cells[x["k"] + x["l"], x["target_h"]].append(r["physical"])
        if x["threshold"] != x["reference"]:
            assert x["reference"] == "X"
            conflicts.append(r["physical"])
    assert Counter(conflicts) == {"X": 48, "Y": 16}
    for r in rows(PROBE / "results/conditions.csv"):
        if r["group"] != "all":
            continue
        a, b = (cells[r["kl"], h] for h in "01")
        assert len(a) == len(b) == 32
        assert (a.count("X"), 32 - a.count("")) == (int(r["X_h0"]), int(r["n_h0"]))
        assert (b.count("Y"), 32 - b.count("")) == (int(r["Y_h1"]), int(r["n_h1"]))
        print(r["kl"], "history 0 and 1", Counter(a), Counter(b))


def terms():
    codes = {
        (r["id"], r["repeat"]): r["physical"]
        for r in rows(PROBE / "results/questions_answers.csv")
        if r["kind"] == "core" and r["finish"] == "stop"
    }
    flags = rows(REPORTS / "risk-05-k-trace-audit/terms.csv")
    assert len(codes) == len(flags) == 254
    assert set(codes) == {(r["id"], r["repeat"]) for r in flags}
    by_job = Counter()
    pairs = defaultdict(dict)
    for r in flags:
        values = [r[k] for k in ("mean", "dominance", "transitivity")]
        assert set(values) <= {"0", "1"} and r["mean"] == "1"
        job = codes[r["id"], r["repeat"]]
        both = r["dominance"] == "1"
        by_job[job, "total"] += 1
        by_job[job, "both"] += both
        by_job[job, "three"] += both and r["transitivity"] == "1"
        pairs[r["id"]][r["repeat"]] = job, both
    counts = Counter()
    for v in pairs.values():
        if len(v) == 2:
            (a, x), (b, y) = v["1"], v["2"]
            counts[a != b, x and y] += 1
    assert len(pairs) == 128
    assert counts == {(True, True): 36, (False, True): 85, (False, False): 5}
    for job, expected in (("X", (158, 156, 100)), ("Y", (96, 93, 66))):
        assert tuple(by_job[job, k] for k in ("total", "both", "three")) == expected
    print("Mean and dominance terms in both responses: 36/36 switches, 85/90 repeats without a switch.")


def cache():
    for path, keep, expected in [
        (INITIAL / "tables", lambda r: r["repeat"] in ("1", "2"), (384, 8, 0)),
        (PROBE / "results", lambda r: r["kind"] == "core", (126, 36, 2)),
        (LAST / "results", lambda r: r["id"].startswith("L"), (128, 3, 0)),
    ]:
        pairs = defaultdict(dict)
        for r in rows(path / "questions_answers.csv"):
            if keep(r):
                assert r["repeat"] not in pairs[r["id"]]
                pairs[r["id"]][r["repeat"]] = r
        n = changed = omitted = 0
        for pair in pairs.values():
            a, b = pair["1"], pair["2"]
            assert (a["system"], a["question"]) == (b["system"], b["question"])
            if not (a["physical"] and b["physical"]):
                omitted += 1
                continue
            assert int(b["cached"]) == 128 < int(b["input"])
            n += 1
            changed += a["physical"] != b["physical"]
        assert (n, changed, omitted) == expected
        print(
            path.parent.name,
            "pairs with 128 cached tokens at repeat, changes, omitted:",
            expected,
        )


if __name__ == "__main__":
    assert __debug__
    paths()
    kimi()
    transfer()
    terms()
    cache()
