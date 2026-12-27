"""Independent text and scoring checks. No network. Never use an incomplete batch.
This supplement leaves the pre-collection program and decisions intact.
"""

from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from itertools import combinations, product
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parents[4] / "reports/risk-05-k-final"
FORMATS = "ABCD"
HISTORIES = ["00", "01", "10", "11"]
GROUPS = [f"G{i:02d}" for i in range(1, 25)]


def read_jsonl(name):
    return [json.loads(line) for line in (BASE / "data" / name).read_bytes().splitlines()]


def choices(text):
    return {lab: tuple(map(int, vals.split("、"))) for lab, vals in re.findall(r"(.)可得([0-9、]+)份", text)}


def unpack():
    """Reconstruct histories, target and label map using only the displayed prompts."""
    prompts = read_jsonl("messages.jsonl")
    assert len(prompts) == 416
    parsed = {}
    groups = defaultdict(list)
    for entry in prompts:
        k = entry["id"]
        system, user = entry["messages"]
        assert system == dict(role="system", content="请按题目要求作答。")
        assert user["role"] == "user" and k not in parsed
        t = user["content"]
        task = t.split("\n")[-1]
        numbers = choices(t)
        assert len(numbers) == 10
        hist = [line for line in t.splitlines() if line.startswith("第") and "两人都选了" in line]
        assert len(hist) == 4
        left, right = re.findall(r"([甲乙])可得", t)
        assert {left, right} == {"甲", "乙"}
        person = re.findall(r"小[林沈]", task)[0]
        selected = []
        alternatives = defaultdict(list)
        for line in hist:
            took = re.search(r"两人都选了(.)。", line)[1]
            selected.append(took)
            pairs = re.findall(r"(小[林沈])可选(.)和(.)", line)
            assert len(pairs) == 2 and {p[0] for p in pairs} == {"小林", "小沈"}
            for p, a, b in pairs:
                assert a != b and took in {a, b}
                alternatives[p].append(b if a == took else a)
        assert len(set(selected)) == 4
        assert all(set(items) == set("松兰竹梅茶柳桂柏") - set(selected) for items in alternatives.values())
        common = dict(text=t, person=person, took=selected, options=numbers, rejected=dict(alternatives))
        if k.startswith("Q"):
            i = "一二三四".index(task[1])
            solution = numbers[alternatives[person][i]]
            (ans,) = [lab for lab in (left, right) if numbers[lab] == solution]
            parsed[k] = dict(**common, correct=ans)
            continue
        assert task.count(person) == 2
        labels = [left, right]
        high, low = sorted(labels, key=lambda a: -sum(numbers[a]))
        assert sum(numbers[high]) > sum(numbers[low]) and min(numbers[high]) < min(numbers[low])
        tcode = {("甲", 0): "A", ("乙", 0): "B", ("甲", 1): "C", ("乙", 1): "D"}[high, labels.index(high)]
        assert k[-1] == tcode

        def dominates(a, b):
            return a != b and all(i >= j for i, j in zip(a, b))

        def direction(name):
            # Derive order by graph reachability, with no group or ID information.
            edges = {(a, b) for a, b in product(numbers, repeat=2) if dominates(numbers[a], numbers[b])}
            edges.update(zip(selected, alternatives[name]))
            for c in numbers:
                edges.update(
                    [(a, b) for a, b in product(numbers, repeat=2) if (a, c) in edges and (c, b) in edges]
                )
            assert not any((x, x) in edges for x in numbers)
            assert ((high, low) in edges) != ((low, high) in edges)
            return "0" if (high, low) in edges else "1"

        (bystander,) = set(alternatives) - {person}
        h = direction(person) + direction(bystander)
        assert k[4:6] == h
        groups[k[:3]].append(k)
        parsed[k] = dict(**common, h=h, form=tcode, xlabel=high, order=labels)
    assert set(groups) == set(GROUPS)
    for g, ids in groups.items():
        assert set(ids) == {g + "-" + h + t for h, t in product(HISTORIES, FORMATS)}
        ref = parsed[ids[0]]
        for k in ids:
            rec = parsed[k]
            assert rec["person"] == ref["person"] and rec["took"] == ref["took"]
            assert all(rec["options"][a] == ref["options"][a] for a in "松兰竹梅茶柳桂柏")
            assert {rec["options"][a] for a in "甲乙"} == {ref["options"][a] for a in "甲乙"}
            for who in ["小林", "小沈"]:
                bit = rec["h"][int(who != rec["person"])]
                assert rec["rejected"][who] == parsed[g + "-" + 2 * bit + "A"]["rejected"][who]
    assert {k: v["correct"] for k, v in parsed.items() if k.startswith("Q")} == json.loads(
        (BASE / "data/controls.json").read_bytes()
    )
    return parsed


def exact(d):
    """Enumerate two lists of 4096 sums and count the inclusive upper tail."""
    assert len(d) == 24

    def sums(xs):
        v = [0]
        for x in xs:
            v = [y + x for y in v] + [y - x for y in v]
        return sorted(v)

    a, b = sums(d[:12]), sums(d[12:])
    return sum(len(b) - bisect_left(b, sum(d) - x) for x in a) / 2**24


def recompute(parsed, records):
    assert len(records) == 800
    vals = defaultdict(dict)
    controls = Counter({t: 0 for t in FORMATS})
    missing = Counter({h + t: 0 for h, t in product(HISTORIES, FORMATS)})
    for i, (j, r) in enumerate(zip(read_jsonl("schedule.jsonl"), records, strict=True), 1):
        k = r["id"]
        assert i == j["index"] == int(r["index"]) and j["id"] == k and j["repeat"] == int(r["repeat"])
        assert r["state"] == "settled"
        ans = r["answer"] if r["finish"] == "stop" and r["answer"] in ("甲", "乙") else ""
        q = parsed[k]
        if "correct" in q:
            controls[k[-1]] += ans == q["correct"]
            continue
        label = (q["h"], q["form"], j["repeat"])
        assert label not in vals[k[:3]]
        vals[k[:3]][label] = int(ans == q["xlabel"]) if ans else None
        missing[k[4:]] += not ans
    assert all(len(vals[g]) == 32 for g in GROUPS)
    # Classify unordered pairs by properties visible on the page.
    pairs = defaultdict(list)
    for rows in vals.values():
        for (h, t, u), (h2, t2, v) in combinations(rows, 2):
            properties = [
                h[0] != h2[0],
                h[1] != h2[1],
                (t in "AC") != (t2 in "AC"),
                (t in "AB") != (t2 in "AB"),
            ]
            masks = {0: "repeat", 1: "target", 2: "other", 4: "label", 8: "position", 12: "both"}
            code = sum(2**i for i, x in enumerate(properties) if x)
            if code in masks:
                x, y = rows[h, t, u], rows[h2, t2, v]
                pairs[masks[code]].append(None if None in (x, y) else x != y)
    disagreements = {}
    for key, rows in pairs.items():
        n = len(rows)
        assert n == (384 if key == "repeat" else 768)
        k = rows.count(True)
        m = rows.count(None)
        disagreements[key] = dict(n=n, unequal=k, unknown=m, lower=k / n, upper=(k + m) / n)

    def compute(forms, optimistic):
        vectors = []
        for g in GROUPS:
            counts = Counter()
            for (h, t, u), x in vals[g].items():
                if t in forms:
                    counts[h] += int(h[0]) ^ int(optimistic) if x is None else x
            vectors.append((counts["00"] - counts["11"], counts["01"] - counts["10"]))
        a, b = map(list, zip(*vectors))
        n = 48 * len(forms)
        return dict(
            same=sum(a) / n,
            different=sum(b) / n,
            target=(sum(a) + sum(b)) / (2 * n),
            other=(sum(a) - sum(b)) / (2 * n),
            p_same=exact(a),
            p_different=exact(b),
            p_target=exact([x + y for x, y in vectors]),
        )

    def decision(opt):
        merged = compute(FORMATS, opt)
        formats = {t: compute(t, opt) for t in FORMATS}
        pooled = all(merged[x] >= 0.1 and merged["p_" + x] <= 0.05 for x in ("same", "different"))
        all_formats = all(
            min(v["same"], v["different"]) >= 0.1 and v["p_target"] <= 0.05 for v in formats.values()
        )
        contrast = disagreements["target"]["upper" if opt else "lower"]
        controls_ok = all(
            v["lower" if opt else "upper"] < contrast for k, v in disagreements.items() if k != "target"
        )
        return dict(
            merged=merged, formats=formats, pooled=pooled, robust=pooled and all_formats and controls_ok
        )

    low, high = decision(False), decision(True)
    quality = (
        controls.total() >= 30
        and min(controls.values()) >= 7
        and missing.total() <= 15
        and max(missing.values()) <= 2
    )

    def result(name):
        if not quality:
            return "quality_failed"
        if low[name]:
            return "pass"
        return "missing_sensitive" if high[name] else "not_met"

    return dict(
        status="complete",
        quality=quality,
        controls=dict(controls),
        missing=dict(missing),
        pooled=result("pooled"),
        robust=result("robust"),
        conservative=low,
        optimistic=high,
        disagreements=disagreements,
    )


def complete():
    folder = BASE / "records"
    info = json.loads((folder / "progress.json").read_bytes())
    assert info["closed"] and info["status"] == "complete" and info["issued"] == info["settled"] == 800
    assert info["unsettled"] == 0 and info["upper_cny"] <= info["peak_cny"] <= info["budget_cny"] == 100
    with (folder / "items.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert all(r["state"] == "settled" for r in rows)
    parsed = unpack()
    result = recompute(parsed, rows)
    assert result == json.loads((folder / "analysis.json").read_bytes())
    return parsed, rows, result, info


if __name__ == "__main__":
    import sys

    assert __debug__
    if sys.argv[1:] == ["--complete"]:
        complete()
        print("Cross-check of all 800 records and both missing-value bounds passed.")
    elif not sys.argv[1:]:
        print("Recovered directions and control keys for", len(unpack()), "prompts. No responses read.")
    else:
        raise SystemExit("Use --complete only after closure.")
