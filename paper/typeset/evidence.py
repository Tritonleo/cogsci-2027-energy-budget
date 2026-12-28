"""Post hoc tests of evidence sufficiency. Standard library, no API access.

The original and follow-up utility families differ. Within follow-up pairs
the same two utility functions apply before and after reassignment.
"""

from collections import Counter
from itertools import product
from pathlib import Path
import csv
import sys

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "reports/risk-05-k-probe"
sys.path.insert(0, str(ROOT / "experiments/risk-05/menu_c/kprobe"))
import design as m


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def verify():
    # Strict ordering needs two observations for 16 original set-history
    # combinations, but the two postulated worker types always differ on one.
    types = read(ROOT / "reports/risk-05-k-rebuttal/likelihood.csv")
    actual = [r for r in types if r["data"] == "archived_stimulus"]
    assert len(actual) == 96
    for r in actual:
        assert int(r["matched"]) == 4 - (r["type"] != r["history"])
        assert r["mean_only"] == "XY"[int(r["history"])]
    meta = {q["id"]: q for q in read(D / "predictions.csv") if q["reverse"] == "0"}
    rows = [r for r in read(D / "results/questions_answers.csv") if r["kind"] == "core"]
    assert len(rows) == 256
    by_id = {(r["id"], int(r["repeat"])): r for r in rows}
    assert len(by_id) == len(rows)
    out = []
    for g, k, h, o in product(m.DATA, (0, 1), (0, 1), (0, 1)):

        def uid(l):
            return f"{g['id']}-{k}{l}{h}{o}"

        a, b = (meta[uid(l)] for l in (0, 1))
        assert all(
            a[key] == b[key]
            for key in (
                "target_h",
                "other_h",
                "form",
                "X_label",
                "reference",
                "threshold",
                "local",
                "mirror",
                "path",
                "mean",
                "floor",
                "geometric",
            )
        )
        assert a["near"] == a["near_log"] == "XY"[h]
        assert b["near"] == b["near_log"] == "YX"[h]
        cat = m.payoffs(g, k)

        def score(t, item):
            bonus = g["bonuses"][t]
            return sum(
                x + sum(w for r, w in bonus.items() if x >= int(r)) for x in cat[item]
            )

        if g["id"] == "N01":
            # Pine and Willow in history 1 for the second candidate type.
            assert [
                [score(1, x) - score(1, m.moves(1, l)[x]) for x in "UH"] for l in (0, 1)
            ] == [[5, 38], [1, 42]]

        # Inspect all changed comparisons for both people, not just the total count.
        for person in (h, o):
            left, right = (m.moves(person, l) for l in (0, 1))
            edited = {x for x in left if left[x] != right[x]}
            assert len(edited) == 2
            for t in (0, 1):
                for menu in (left, right):
                    assert all(score(t, x) > score(t, menu[x]) for x in edited)
                    assert all(score(t, x) != score(t, y) for x, y in menu.items())
                    assert sum(
                        score(t, x) < score(t, y) for x, y in menu.items()
                    ) == 2 * (person != t)
        for rep in (1, 2):
            rec = [by_id[uid(l), rep] for l in (0, 1)]
            for l, r in enumerate(rec):
                assert r["question"] == m.prompt(
                    cat, m.config(int(g["id"][1:]) - 1), h, o, l
                )
                assert (r["finish"] == "stop" and r["answer"] in ("甲", "乙")) or (
                    r["finish"] == "unknown" and not r["answer"]
                )
                assert r["physical"] == (
                    ""
                    if not r["answer"]
                    else "X"
                    if r["answer"] == a["X_label"]
                    else "Y"
                )
            out.append((g["id"], h, rec[0]["physical"], rec[1]["physical"]))
    assert len(out) == 128
    for group in ["all"] + [g["id"] for g in m.DATA]:
        for h in (None, 0, 1):
            z = [
                (x, y)
                for g, j, x, y in out
                if (group == "all" or group == g) and (h is None or h == j)
            ]
            n = len(z)
            before = sum(x == "X" for x, y in z)
            after = sum(y == "X" for x, y in z)
            missing = sum(not y for x, y in z)
            assert all(x for x, y in z)
            lower = (after - before) / n
            upper = lower + missing / n
            if group == "all":
                print(
                    "History",
                    h,
                    "X before",
                    before,
                    "/",
                    n,
                    "after",
                    after,
                    "/",
                    n - missing,
                    "shift",
                    (lower, upper),
                )
                assert (before, after, missing) == {
                    None: (104, 54, 2),
                    0: (64, 35, 0),
                    1: (40, 19, 2),
                }[h]
            if h is None:
                assert upper < 0
    pairs = Counter()
    for uid in set(r["id"] for r in rows):
        p = "".join(by_id[uid, r]["physical"] for r in (1, 2))
        pairs[
            "incomplete"
            if len(p) < 2
            else "change"
            if p[0] != p[1]
            else "same"
            if p[0] == meta[uid]["reference"]
            else "opposite"
        ] += 1
    assert pairs == Counter(same=64, change=36, opposite=26, incomplete=2)
    print("Complete core prompts and omissions", dict(sorted(pairs.items())))
    print(
        "Both types favor all exchanged choices. Aggregate X decreases in all 8 sets."
    )


if __name__ == "__main__":
    verify()
