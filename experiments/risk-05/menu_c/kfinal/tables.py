"""Render tables from an independently checked COMPLETE archive. No model access."""

from collections import Counter, defaultdict
import csv
from io import StringIO
from pathlib import Path
from itertools import product
import crosscheck as cc
import audit, design


def csvbytes(rows):
    buf = StringIO()
    out = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")


def predictions(z, h, t):
    u, v = map(int, h)
    lab, order = design.FORM[t]
    return dict(
        person="XY"[u],
        bystander="XY"[v],
        invert="YX"[v],
        first="XY"[u if z["target"] == z["people"][0] else v],
        fixed_jia="X" if lab == "甲" else "Y",
        fixed_yi="Y" if lab == "甲" else "X",
        top=order[0],
        bottom=order[1],
        **audit.predict(z, u),
    )


def render(questions, records):
    assert len(records) == 800
    gs = design.materials()
    by_id = defaultdict(list)
    long = []
    trials = []
    rules = defaultdict(Counter)
    for r in records:
        k = r["id"]
        by_id[k].append(r)
        q = questions[k]
        a = r["answer"]
        check = k.startswith("Q")
        assert r["state"] == "settled" and a in ("", "甲", "乙") and r["finish"] in ("stop", "length")
        assert r["finish"] == "stop" or not a
        x = "" if check or not a else ("X" if a == q["xlabel"] else "Y")
        long.append(
            dict(
                index=r["index"],
                id=k,
                repeat=r["repeat"],
                type="核对" if check else "预测",
                person=q["person"],
                form=k[-1],
                history=q.get("h", ""),
                system=design.SYSTEM,
                question=q["text"],
                answer=a,
                finish=r["finish"],
                physical=x,
                check_key=q.get("correct", ""),
                input=r["input"],
                output=r["output"],
                cached=r["cached"],
                estimated_cny=f"{int(r['estimate_e8'])/1e8:.8f}",
            )
        )
        if check:
            continue
        choices = predictions(gs[k[:3]], q["h"], q["form"])
        assert choices["local"] == choices["person"]
        for key, guess in choices.items():
            z = rules[key]
            if guess == "-":
                z["abstain"] += 1
                continue
            if guess != choices["person"]:
                z["conflict_total"] += 1
            if x:
                z["valid"] += 1
                z["matches"] += int(guess == x)
                if guess != choices["person"]:
                    z["conflict_valid"] += 1
                    z["conflict_rule"] += int(guess == x)
                    z["conflict_person"] += int(x == choices["person"])
        trials.append(dict(index=r["index"], id=k, repeat=r["repeat"], answer=a, physical=x, **choices))
    summary = [
        dict(
            rule=name,
            valid=z["valid"],
            matches=z["matches"],
            abstain=z["abstain"],
            conflict_total=z["conflict_total"],
            conflict_valid=z["conflict_valid"],
            conflict_person=z["conflict_person"],
            conflict_rule=z["conflict_rule"],
        )
        for name, z in rules.items()
    ]
    assert len(summary) == 18 and len(trials) == 768
    assert all(r["conflict_valid"] == r["conflict_rule"] + r["conflict_person"] for r in summary)
    assert len(by_id) == 416
    cells = []
    for g in cc.GROUPS:
        for t in cc.FORMATS:
            row = {"group": g, "target": questions[g + "-00" + t]["person"], "format": t}
            for h in cc.HISTORIES:
                k = g + "-" + h + t
                a, b = by_id[k]
                assert int(a["repeat"]) == 1 and int(b["repeat"]) == 2
                for r in [a, b]:
                    label = r["answer"]
                    suffix = f"{h}_{r['repeat']}"
                    row["answer_" + suffix] = label
                    row["physical_" + suffix] = (
                        ("X" if questions[k]["xlabel"] == label else "Y") if label else ""
                    )
            cells.append(row)
    alternatives = []
    for t in ("ABCD", "A", "B", "C", "D"):
        for h in cc.HISTORIES:
            subset = [z for z in long if z["form"] in t and z["history"] == h]
            counts = Counter(z["physical"] for z in subset)
            assert len(subset) == 48 * len(t)
            alternatives.append(
                dict(form=t, history=h, X=counts["X"], Y=counts["Y"], missing=counts[""], total=len(subset))
            )
    return {
        "questions_answers.csv": csvbytes(long),
        "four_cells.csv": csvbytes(cells),
        "format_counts.csv": csvbytes(alternatives),
        "rule_predictions.csv": csvbytes(trials),
        "rule_agreement.csv": csvbytes(summary),
    }


def main():
    assert __debug__
    questions, records, results, meta = cc.complete()
    dest = cc.BASE / "tables"
    dest.mkdir(exist_ok=True)
    for k, data in render(questions, records).items():
        target = dest / k
        if target.exists():
            assert target.read_bytes() == data, k
        else:
            with target.open("xb") as f:
                f.write(data)
        print(k, len(data))
    print("Reproduced", results["pooled"], results["robust"], "estimated CNY", meta["estimated_cny"])


if __name__ == "__main__":
    main()
