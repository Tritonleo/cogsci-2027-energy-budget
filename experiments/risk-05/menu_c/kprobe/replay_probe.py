"""Independent counts from released final codes and question text. Standard library."""

import csv
import json
import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[4] / "reports/risk-05-k-probe"
OUT = BASE / "results"


def read(p):
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def total_cost(rows):
    t = {
        k: sum(int(r[k] or 0) for r in rows)
        for k in ["input", "cached", "output", "estimate_e8", "upper_micro"]
    }
    return dict(
        n=len(rows),
        missing=sum(r["finish"] != "stop" for r in rows),
        **t,
        estimate_cny=f"{t['estimate_e8'] / 1e8:.8f}",
        upper_cny=f"{t['upper_micro'] / 1e6:.6f}",
    )


def replay():
    records = read(OUT / "answers.csv")
    protocol = read(BASE / "schedule.csv")
    meta = json.loads((OUT / "closure.json").read_text())
    qs = {
        a["id"]: a
        for a in map(json.loads, (BASE / "questions.jsonl").read_text().splitlines())
    }
    preds = {a["id"]: a for a in read(BASE / "predictions.csv")}
    checks = {a["id"]: a["answer"] for a in read(BASE / "checks.csv")}
    assert len(qs) == 152 and len(preds) == 144 and len(checks) == 8
    seen = {}
    full = []
    matches = Counter()
    correct = 0
    missing = []
    for n, (r, p) in enumerate(zip(records, protocol, strict=True), 1):
        uid = r["id"]
        rep = int(r["repeat"])
        assert (
            all(p[k] == r[k] for k in p)
            and n == int(r["index"])
            and (uid, rep) not in seen
        )
        if r["finish"] == "unknown":
            assert (
                rep == 2
                and not uid.endswith("R")
                and not any(
                    r[k]
                    for k in [
                        "answer",
                        "input",
                        "output",
                        "cached",
                        "factor",
                        "estimate_e8",
                    ]
                )
            )
            assert int(r["upper_micro"]) == meta["hold_micro"] == 532480
            missing.append(n)
        else:
            assert r["finish"] == "stop" and r["answer"] in ("甲", "乙")
            i, o, c, f = [int(r[k]) for k in ("input", "output", "cached", "factor")]
            assert 0 <= c <= i <= 4096 and 0 < o <= 65536 and f in (1, 2)
            assert int(r["estimate_e8"]) == f * ((i - c) * 100 + c * 2 + 400 * o)
            assert int(r["upper_micro"]) == f * (i + 4 * o)
        u = qs[uid]
        extra = {
            "kind": "check",
            "physical": "",
            "key": checks.get(uid, ""),
            "reference": "",
            "ref_match": "",
            "system": u["system"],
            "question": u["question"],
        }
        if uid in checks:
            assert rep == 0
            correct += int(r["answer"] == checks[uid])
            seen[uid, rep] = r["answer"]
        else:
            assert rep == 1 + int(n > 148)
            nums = {
                a: sum(map(int, s.split("、")))
                for a, s in re.findall(r"([甲乙])可得(\d+、\d+、\d+)份", u["question"])
            }
            target = max(nums, key=nums.get)
            assert (
                len(nums) == 2
                and nums["甲"] != nums["乙"]
                and target == preds[uid]["X_label"]
            )
            x = int(r["answer"] == target) if r["answer"] else None
            seen[uid, rep] = x
            actual = "YX"[x] if x is not None else ""
            h = int(uid[6]) ^ int(uid.endswith("R"))
            assert "XY"[h] == preds[uid]["reference"] == preds[uid]["mirror"]
            extra.update(
                kind="name" if uid.endswith("R") else "core",
                physical=actual,
                reference="XY"[h],
                ref_match=int(actual == "XY"[h]) if actual else "",
            )
            if not uid.endswith("R") and actual:
                d = preds[uid]
                for key in [
                    "reference",
                    "mirror",
                    "threshold",
                    "local",
                    "near",
                    "near_log",
                    "bystander",
                    "mean",
                    "floor",
                    "geometric",
                ]:
                    matches[key] += int(d[key] == actual)
                matches["invert"] += int(d["bystander"] != actual)
        full.append({**r, **extra})
    assert len(seen) == len(records) == len(protocol) == 296
    assert (
        missing == meta["unresolved_indices"] == [249, 274]
        and meta["quality_pass"] is False
    )
    assert (meta["settled"], meta["unresolved"], meta["status"]) == (294, 2, "unknown")
    dollar = total_cost(records)
    assert all(meta[k] == dollar[k] for k in ("estimate_e8", "upper_micro"))
    assert (
        dollar["estimate_e8"]
        <= dollar["upper_micro"] * 100
        <= meta["peak_reserved_micro"] * 100
        <= 4000000000
    )
    write("questions_answers.csv", full)
    write(
        "costs.csv",
        [
            dict(subset=name, **total_cost(x))
            for name, x in [
                ("all", full),
                ("first_half", full[:148]),
                ("second_half", full[148:]),
            ]
            + [
                (s, [r for r in full if r["kind"] == s])
                for s in ["core", "name", "check"]
            ]
        ],
    )
    groups = sorted({uid[:3] for uid in preds})
    assert len(groups) == 8

    def observed(uid):
        return [seen[uid, i] for i in (1, 2) if seen[uid, i] is not None]

    def changes(uid):
        return int(len(set(observed(uid))) == 2)

    unknown = [r["id"] for r in full if r["finish"] == "unknown"]
    assert unknown == ["N07-0111", "N03-1111"]
    assert all(seen[u, 2] is None for u in unknown)
    signatures = []
    by_group = []
    name_rows = []
    for kl in ["00", "01", "10", "11"]:
        for g in groups + ["all"]:
            selected = groups if g == "all" else [g]
            values = {
                h: [v for t in selected for v in observed(t + "-" + kl + h)]
                for h in ["00", "01", "10", "11"]
            }
            result = {"group": g, "kl": kl}
            for h, v in values.items():
                result["X_" + h] = sum(v)
                result["n_" + h] = len(v)
            a, b, c, d = map(sum, values.values())
            expected = 2 * len(selected)
            absent = expected - len(values["11"])
            assert all(len(values[h]) == expected for h in ["00", "01", "10"])
            ids = [t + "-" + kl + h for t in selected for h in values]
            result.update(
                X_h0=a + b,
                n_h0=2 * expected,
                Y_h1=2 * expected - absent - c - d,
                n_h1=2 * expected - absent,
                match=a + b + 2 * expected - absent - c - d,
                n=4 * expected - absent,
                T_lower=(a + b - c - d - absent) / (2 * expected),
                T_upper=(a + b - c - d) / (2 * expected),
                S_lower=(a - d - absent) / expected,
                S_upper=(a - d) / expected,
                D=(b - c) / expected,
                O_lower=(a + c - b - d - absent) / (2 * expected),
                O_upper=(a + c - b - d) / (2 * expected),
                changes=sum(changes(u) for u in ids),
                pairs=len(ids) - absent,
            )
            if g == "all":
                signatures.append(result)
            else:
                by_group.append(result)
    for g in groups:
        a, b = g + "-1101", g + "-1110"
        x, y, z, w = (sum(observed(u)) for u in (a, a + "R", b, b + "R"))
        name_rows.append(
            {
                "group": g,
                "X_01": x,
                "X_01R": y,
                "X_10": z,
                "X_10R": w,
                "delta": (x + w - y - z) / 4,
                "extra_changes": changes(a + "R") + changes(b + "R"),
            }
        )
    write("conditions.csv", signatures)
    write("groups.csv", by_group)
    write("names.csv", name_rows)
    # Descriptive diagnostics only. The frozen decisions do not use these rows.
    conflicts = []
    for rule in ("threshold", "local", "near", "near_log", "mirror"):
        for ref in ("X", "Y", "all"):
            data = [
                r
                for r in full
                if r["kind"] == "core"
                and r["physical"]
                and (ref == "all" or r["reference"] == ref)
                and preds[r["id"]][rule] != r["reference"]
            ]
            conflicts.append(
                {
                    "rule": rule,
                    "reference_side": ref,
                    "n": len(data),
                    "groups": len({r["id"][:3] for r in data}),
                    "reference_hits": sum(r["ref_match"] for r in data),
                    "rule_hits": sum(1 - r["ref_match"] for r in data),
                }
            )
    write("conflicts.csv", conflicts)
    repeat_rows = []
    for kl in ["00", "01", "10", "11", "names", "all"]:
        keep = [
            u
            for u in preds
            if kl == "all"
            or (kl == "names" and u.endswith("R"))
            or (u[4:6] == kl and not u.endswith("R"))
        ]
        correct_pairs = Counter(
            tuple(int("YX"[seen[u, r]] == preds[u]["reference"]) for r in (1, 2))
            for u in keep
            if len(observed(u)) == 2
        )
        repeat_rows.append(
            {
                "subset": kl,
                "pairs": sum(len(observed(u)) == 2 for u in keep),
                "both_match": correct_pairs[1, 1],
                "first_only": correct_pairs[1, 0],
                "repeat_only": correct_pairs[0, 1],
                "neither_match": correct_pairs[0, 0],
                "changes": sum(changes(u) for u in keep),
            }
        )
    write("repeats.csv", repeat_rows)
    name = sum(r["delta"] for r in name_rows) / 8
    count = sum(r["delta"] > 0 for r in name_rows)
    assert (
        matches["near"] == matches["near_log"]
        and matches["mirror"] == matches["reference"]
    )
    assert (
        len(records) == 296
        and sum(r["kind"] == "core" and bool(r["physical"]) for r in full) == 254
    )
    assert all(
        r["pairs"] == r["both_match"] + r["neither_match"] + r["changes"]
        for r in repeat_rows
    )
    summary = {
        "valid": 294,
        "unresolved": 2,
        "checks": correct,
        "quality": False,
        "formal_pass": False,
        "frozen_decision": "ineligible_incomplete",
        "name_delta": name,
        "positive_name": count,
        "name_gate": name >= 0.5 and count >= 7,
        "agreements": dict(matches),
        "denominator": 254,
    }
    (OUT / "observed.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        "Observed records checked. Formal success ineligible because of two missing final codes."
    )
    return summary, by_group, signatures


if __name__ == "__main__":
    replay()
