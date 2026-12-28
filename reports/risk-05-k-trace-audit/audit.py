"""Local audit only. Requires existing private archives, exports aggregates only.
Usage: python3 -B audit.py EXPERIMENT_TWO_DIRECTORY
With no private directory, only verifies the behavioral contrast using published data.
"""

import csv
import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
EXP = BASE / "risk-05-k-probe"
MEAN = re.compile(
    r"均值|平均|期望|(?a:\b(?:mean|average|expected value|expected payoff|EV)\b)",
    re.IGNORECASE,
)
DOM = re.compile(
    r"支配|占优|(?a:\b(?:dominance|dominant|dominat(?:e|es|ed|ing)|FOSD)\b)",
    re.IGNORECASE,
)
TRANS = re.compile(
    r"传递性|传递律|传递关系|(?a:\b(?:transitive|transitivity)\b)", re.IGNORECASE
)


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def flags(path, answer):
    bits = []
    response = []
    done = False
    finish = []
    with gzip.open(path, "rb") as stream:
        for line in stream:
            if not line.startswith(b"data:"):
                continue
            if line[5:].strip() == b"[DONE]":
                done = True
                continue
            for choice in json.loads(line[5:]).get("choices", []):
                delta = choice.get("delta") or {}
                bits.append(delta.get("reasoning_content") or "")
                response.append(delta.get("content") or "")
                if choice.get("finish_reason"):
                    finish.append(choice["finish_reason"])
    assert done and finish == ["stop"] and "".join(response).strip() == answer
    text = "".join(bits)
    assert text.strip()
    return tuple(bool(rule.search(text)) for rule in (MEAN, DOM, TRANS))


def inventory(rows, folder):
    totals = Counter()
    seen = {}
    for r in rows:
        if r["finish"] != "stop":
            continue
        a, b, c = flags(folder / f"{int(r['index']):04d}.sse.gz", r["answer"])
        for key in ("all", r["physical"]):
            totals[key, "n"] += 1
            totals[
                key, ("neither", "dominance_only", "mean_only", "both")[2 * a + b]
            ] += 1
            totals[key, "all_three"] += a and b and c
        seen[r["id"], int(r["repeat"])] = (r["physical"], a and b)
    for (uid, wave), (x, both) in seen.items():
        if wave != 1 or (uid, 2) not in seen:
            continue
        y, other = seen[uid, 2]
        group = "flip" if x != y else "same"
        totals[group, "pairs"] += 1
        totals[group, "both_in_both"] += both and other
    assert (
        totals["all", "n"] == 254
        and totals["flip", "pairs"] == 36
        and totals["same", "pairs"] == 90
    )
    for key in ("all", "X", "Y", "flip", "same"):
        print(key, {j: n for (i, j), n in totals.items() if i == key}, flush=True)


def behavioral(rows):
    preds = {r["id"]: r for r in read(EXP / "predictions.csv")}
    table = Counter()
    groups = Counter()
    for r in rows:
        p = preds[r["id"]]
        if p["target_h"] != "0":
            continue
        k, l = int(p["k"]), int(p["l"])
        assert (
            p["threshold"] == "XY"[k] and p["reference"] == "X" and p["near"] == "XY"[l]
        )
        assert r["finish"] == "stop" and r["physical"] in ("X", "Y")
        table[k, l, r["physical"]] += 1
        groups[k, l, p["group"]] += r["physical"] == "X"
    for k in range(2):
        for l in range(2):
            n = table[k, l, "X"] + table[k, l, "Y"]
            assert n == 32
            print("Target history 0, k, l, X, n:", k, l, table[k, l, "X"], n)
    print(
        "Only pairing change, X counts out of 4 per set:",
        [groups[0, 1, f"N{g:02d}"] for g in range(1, 9)],
    )
    old = read(BASE / "risk-05-k-last/results/questions_answers.csv")
    anchors = [r for r in old if r["id"].startswith("G")]
    assert len(anchors) == 64 and all(
        r["physical"] == "XY"[int(r["id"][4])] for r in anchors
    )
    print("Experiment 3 original items", dict(Counter(r["physical"] for r in anchors)))


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) in (1, 2)
    data = [
        r for r in read(EXP / "results/questions_answers.csv") if r["kind"] == "core"
    ]
    assert len(data) == 256
    behavioral(data)
    if len(sys.argv) == 2:
        inventory(data, Path(sys.argv[1]))
