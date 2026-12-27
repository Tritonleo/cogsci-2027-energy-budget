"""Offline post-collection sensitivity: score ALL binary completions temporarily.
No completed row is treated as observed. Formal eligibility always remains false.
"""

import csv
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from replay_probe import OUT, read, replay, write
from score import score_file


def run():
    summary, _groups, sigs = replay()
    rows = read(OUT / "answers.csv")
    physical = read(OUT / "questions_answers.csv")
    miss = [i for i, r in enumerate(rows) if r["finish"] == "unknown"]
    assert miss == [248, 273] and not summary["quality"]
    # Verify the exact decision of the frozen analysis on the original input.
    try:
        score_file(OUT / "answers.csv")
    except AssertionError as e:
        assert "Invalid answer" in str(e)
    else:
        raise AssertionError("Observed batch must never be accepted as complete")
    sensitivity = []
    with TemporaryDirectory() as td:
        fp = Path(td) / "hypothetical.csv"
        for labels in product("甲乙", repeat=2):
            temp = [r.copy() for r in rows]
            for i, lab in zip(miss, labels, strict=True):
                temp[i].update(answer=lab, finish="stop")
            with fp.open("w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=temp[0].keys())
                w.writeheader()
                w.writerows(temp)
            z = score_file(fp)
            assert not z["transfer"] and not z["name_gate"] and not z["pass_all"]
            assert (
                summary["name_delta"] == z["name_delta"]
                and summary["checks"] == z["checks"]
            )
            sensitivity.append(
                {
                    "status": "counterfactual_only",
                    "assumed_249": labels[0],
                    "assumed_274": labels[1],
                    "T00": z["T"][0][0],
                    "T01": z["T"][0][1],
                    "T10": z["T"][1][0],
                    "T11": z["T"][1][1],
                    "S11": z["S"],
                    "D11": z["D"],
                    "positive11": z["positive11"],
                    "agree11": z["agree11"],
                    "X_h0_11": z["target0_X"],
                    "Y_h1_11": z["target1_Y"],
                    "switch": z["name_delta"],
                    "positive_name": z["positive_name"],
                    "transfer": z["transfer"],
                    "name_gate": z["name_gate"],
                    "pass_if_complete": z["pass_all"],
                }
            )
    for r in sigs:
        vals = [a["T" + r["kl"]] for a in sensitivity]
        assert (min(vals), max(vals)) == (r["T_lower"], r["T_upper"])
    write("bounds.csv", sensitivity)
    # Exploratory marginal counts and exact matched pairs (including primary core prompts only).
    x = {(r["id"], r["repeat"]): r["physical"] for r in physical if r["kind"] == "core"}
    shifts = []
    for col, index in [("k", 4), ("l", 5)]:
        for g in ["all"] + sorted({r[0][:3] for r in x}):
            for h in ("all", "0", "1"):
                keys = [
                    (uid, rep)
                    for uid, rep in x
                    if uid[index] == "0"
                    and (h == "all" or uid[6] == h)
                    and (g == "all" or uid[:3] == g)
                ]
                pairs = [
                    (x[uid, rep], x[uid[:index] + "1" + uid[index + 1 :], rep])
                    for uid, rep in keys
                ]
                n = len(pairs)
                m = sum(not a or not b for a, b in pairs)
                x0 = sum(a == "X" for a, b in pairs)
                x1 = sum(b == "X" for a, b in pairs)
                xy = sum(a == "X" and b == "Y" for a, b in pairs)
                yx = sum(a == "Y" and b == "X" for a, b in pairs)
                shifts.append(
                    {
                        "factor": col,
                        "group": g,
                        "h": h,
                        "planned_each": n,
                        "X0": x0,
                        "n0": sum(bool(a) for a, b in pairs),
                        "X1": x1,
                        "n1": sum(bool(b) for a, b in pairs),
                        "complete_pairs": n - m,
                        "X_to_Y": xy,
                        "Y_to_X": yx,
                        "delta_lower": (x0 - x1 - sum(not b for a, b in pairs)) / n,
                        "delta_upper": (x0 - x1 + sum(not a for a, b in pairs)) / n,
                    }
                )
    write("exploratory.csv", shifts)
    print(
        "Four hypothetical assignments checked without changing observed records. None satisfies the behavioral gates."
    )


if __name__ == "__main__":
    run()
