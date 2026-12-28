"""Reconstruct the exploratory observation only from historical Experiment 2.
Never apply the new decision rule to the old evidence.
"""

from collections import Counter
from itertools import product

from judge import STIM
from materials import BASE, csvread, save


def summarize():
    rows = [
        r
        for r in csvread(BASE / "risk-05-k-probe/results/questions_answers.csv")
        if r["kind"] == "core"
    ]
    fields = {(r["id"], int(r["repeat"])): r for r in rows}
    assert len(rows) == len(fields) == 256
    counts = Counter()
    patterns = Counter()
    out = []
    for g, k, h, o in product(range(1, 9), range(2), range(2), range(2)):
        pair = {"set": f"N{g:02d}", "k": k, "h": h, "o": o}
        pat = ""
        for l, name in enumerate(("before", "after")):
            uid = f"N{g:02d}-{k}{l}{h}{o}"
            pair[name] = uid
            for r in (1, 2):
                old = fields[uid, r]
                assert all(old[x] == STIM[uid][x] for x in ("question", "system"))
                if old["finish"] == "stop":
                    assert old["answer"] in ("甲", "乙")
                    code = "X" if old["answer"] == STIM[uid]["x_label"] else "Y"
                    assert code == old["physical"]
                else:
                    assert not old["answer"] and old["finish"] == "unknown"
                    code = "?"
                counts[h, l, code] += 1
                pair[f"{name}_original_answer_{r}"] = old["answer"] or "缺失"
                pat += code
        pair["pattern"] = pat
        out.append(pair)
        patterns[pat] += 1
    assert [counts[h, l, "X"] for h, l in product(range(2), repeat=2)] == [
        64,
        35,
        40,
        19,
    ]
    assert (
        counts[1, 1, "?"] == sum(v for key, v in counts.items() if key[2] == "?") == 2
    )
    assert (patterns["XXYY"], patterns["YYXX"]) == (12, 1)
    for g in range(1, 9):
        group = [r["pattern"] for r in out if r["set"] == f"N{g:02d}"]
        assert sum(s[:2].count("X") for s in group) > sum(
            s[2:].count("X") + s[2:].count("?") for s in group
        )
    assert [
        sum(
            count
            for code, count in patterns.items()
            if "?" not in code[u : u + 2] and code[u] != code[u + 1]
        )
        for u in (0, 2)
    ] == [10, 26]
    for i, limits in enumerate([(18, 18), (30, 32)]):
        drop = sum(
            count * ((code[i] == "X") - (code[i + 2] == "X"))
            for code, count in patterns.items()
        )
        missing = sum(count for code, count in patterns.items() if code[i + 2] == "?")
        assert (drop - missing, drop) == limits
    print("Historical counts only", counts)
    print("Historical repeated pairs", patterns)
    save("historical_pairs.csv", out)


if __name__ == "__main__":
    assert __debug__
    summarize()
