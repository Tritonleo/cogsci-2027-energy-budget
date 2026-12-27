"""Independent counts from released final codes and question text. Standard library."""

import csv
import json
import re
from collections import Counter
from itertools import product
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
        k: sum(int(r[k]) for r in rows)
        for k in ["input", "cached", "output", "estimate_e8", "upper_micro"]
    }
    return dict(
        n=len(rows),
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
    for n, (r, p) in enumerate(zip(records, protocol, strict=True), 1):
        uid = r["id"]
        rep = int(r["repeat"])
        assert (
            all(p[k] == r[k] for k in p)
            and n == int(r["index"])
            and (uid, rep) not in seen
        )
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
            x = int(r["answer"] == target)
            seen[uid, rep] = x
            actual = "YX"[x]
            h = int(uid[6]) ^ int(uid.endswith("R"))
            assert "XY"[h] == preds[uid]["reference"] == preds[uid]["mirror"]
            extra.update(
                kind="name" if uid.endswith("R") else "core",
                physical=actual,
                reference="XY"[h],
                ref_match=int(actual == "XY"[h]),
            )
            if not uid.endswith("R"):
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

    def freq(uid):
        return seen[uid, 1] + seen[uid, 2]

    def change(uid):
        return int(seen[uid, 1] != seen[uid, 2])

    signatures = []
    by_group = []
    name_rows = []
    for kl in ["00", "01", "10", "11"]:
        cells = ["00", "01", "10", "11"]
        sub = []
        for g in groups:
            pre = g + "-" + kl
            freqs = {h: freq(pre + h) for h in cells}
            s = freqs["00"] - freqs["11"]
            d = freqs["01"] - freqs["10"]
            row = {
                "group": g,
                "kl": kl,
                **{"X_" + h: freqs[h] for h in cells},
                "T": (s + d) / 4,
                "O": (s - d) / 4,
                "S": s / 2,
                "D": d / 2,
                "changes": sum(change(pre + h) for h in cells),
            }
            sub.append(row)
            by_group.append(row)
            if kl == "11":
                a, b = pre + "01", pre + "10"
                nd = freq(a) + freq(b + "R") - freq(b) - freq(a + "R")
                name_rows.append(
                    {
                        "group": g,
                        "X_01": freq(a),
                        "X_01R": freq(a + "R"),
                        "X_10": freq(b),
                        "X_10R": freq(b + "R"),
                        "delta": nd / 4,
                        "extra_changes": change(a + "R") + change(b + "R"),
                    }
                )
        counts = {h: sum(r["X_" + h] for r in sub) for h in cells}
        x0 = counts["00"] + counts["01"]
        y1 = 32 - counts["10"] - counts["11"]
        summary = {
            "kl": kl,
            **{"X_" + h: counts[h] for h in cells},
            "X_h0": x0,
            "Y_h1": y1,
            "match": x0 + y1,
            **{u: sum(r[u] for r in sub) / 8 for u in ("T", "O", "S", "D")},
            "positive": sum(r["T"] > 0 for r in sub),
            "changes": sum(r["changes"] for r in sub),
        }
        assert summary["T"] == (x0 + y1 - 32) / 32
        signatures.append(summary)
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
        )
        repeat_rows.append(
            {
                "subset": kl,
                "pairs": len(keep),
                "both_match": correct_pairs[1, 1],
                "first_only": correct_pairs[1, 0],
                "repeat_only": correct_pairs[0, 1],
                "neither_match": correct_pairs[0, 0],
                "changes": sum(change(u) for u in keep),
            }
        )
    write("repeats.csv", repeat_rows)
    a, b, c, d = signatures
    transfer = all(
        [
            a["T"] >= 0.5,
            b["T"] >= 0.25,
            c["T"] >= 0.25,
            d["T"] >= 0.5,
            d["positive"] >= 7,
            d["changes"] <= 8,
            min(d["S"], d["D"]) >= 0.25,
            min(d["X_h0"], d["Y_h1"]) >= 22,
        ]
    )
    name = sum(r["delta"] for r in name_rows) / 8
    count = sum(r["delta"] > 0 for r in name_rows)
    ok = name >= 0.5 and count >= 7
    target = json.loads((OUT / "frozen_score.json").read_text())
    assert all(
        target[k] == v
        for k, v in {
            "T": [[a["T"], b["T"]], [c["T"], d["T"]]],
            "checks": correct,
            "target0_X": d["X_h0"],
            "target1_Y": d["Y_h1"],
            "S": d["S"],
            "D": d["D"],
            "positive11": d["positive"],
            "agree11": 32 - d["changes"],
            "transfer": transfer,
            "name_gate": ok,
            "name_delta": name,
            "positive_name": count,
            "pass_all": (transfer and ok and correct >= 7),
        }.items()
    )
    assert all(matches[k] == v for k, v in target["agreements"].items())
    assert (
        matches["near"] == matches["near_log"]
        and matches["mirror"] == matches["reference"]
    )
    assert (
        sum(r["extra_changes"] for r in name_rows)
        == target["repeat_name_disagreements"]
    )
    for i, g in enumerate(groups):
        for k, l in product(range(2), repeat=2):
            row = next(
                r for r in by_group if r["group"] == g and r["kl"] == str(k) + str(l)
            )
            assert row["T"] == target["T_by_group"][i][k][l]
            assert (
                target["repeat_disagreements"][k][l] == signatures[k * 2 + l]["changes"]
            )
    for k, l, h, o in product(range(2), repeat=4):
        assert (
            target["X_by_cell"][k][l][h][o]
            == signatures[k * 2 + l]["X_" + str(h) + str(o)] / 16
        )
    print(
        "Verified all physical directions, controls, group effects, costs, competing rules and decisions."
    )


if __name__ == "__main__":
    replay()
