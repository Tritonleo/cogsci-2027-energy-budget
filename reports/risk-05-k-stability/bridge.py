"""Unsent draft in a separate output directory. No collection code."""

import sys
from copy import deepcopy
from itertools import product
from math import log

from audit import OUT, REPORTS, cues, question, read, write

sys.path.insert(0, str(OUT.parents[1] / "experiments/risk-05/menu_c/kprobe"))
import design as p

# Change only F at constant sum. N02 needs a new near version as well.
FAR = [
    [56, 207, 280],
    [69, 156, 306],
    [104, 248, 338],
    [105, 193, 371],
    [92, 250, 321],
    [131, 225, 331],
    [75, 217, 293],
    [77, 181, 310],
]


def combine(q0, q1, target, other, u, v):
    out = []
    for a, b in zip(q0.splitlines(), q1.splitlines(), strict=True):
        if a == b:
            out.append(a)
            continue
        assert a.startswith("第") and b.startswith("第")
        chunks = []
        for i, j in zip(a.split("，"), b.split("，"), strict=True):
            if i == j:
                chunks.append(i)
            else:
                assert i[:2] == j[:2] and i[:2] in {target, other}
                chunks.append((i, j)[u if i[:2] == target else v])
        out.append("，".join(chunks))
    return "\n".join(out)


def check(c, g, m):
    def value(a, h):
        return sum(
            x + sum(r for q, r in g["bonuses"][h].items() if x >= int(q)) for x in c[a]
        )

    for h in (0, 1):
        deltas = [value(a, h) - value(b, h) for a, b in m.items()]
        assert all(deltas) and sum(z < 0 for z in deltas) == 2 * h
        assert (value("X", h) - value("Y", h)) * (1 - 2 * h) > 0
    assert not any(sum(c[a]) < sum(c["X"]) < sum(c[b]) for a, b in m.items())
    assert not any(p.dom(c, "Y", a) and sum(c[b]) > sum(c["X"]) for a, b in m.items())


def create():
    original = {
        r["id"]: r
        for r in read(REPORTS / "risk-05-k-final/tables/questions_answers.csv")
        if r["repeat"] == "1"
    }
    sent = {
        r["question"]
        for r in read(REPORTS / "risk-05-k-probe/results/questions_answers.csv")
    }
    draft = []
    for n, g in enumerate(p.DATA):
        cfg = p.config(n)
        target, other = cfg["target"], cfg["other"]
        label = cfg["code"]["F"]
        previous = None
        for dist, vals in [
            ("near", g["base"]["F"] if n != 1 else [80, 153, 298]),
            ("far", FAR[n]),
        ]:
            c = deepcopy(g["base"])
            c["F"] = vals
            assert sum(vals) == sum(g["base"]["F"])
            assert len(set(map(tuple, c.values()))) == 14 and all(
                0 < a < b < d for a, b, d in c.values()
            )
            if previous is not None:
                assert p.edges(previous) == p.edges(c)
            previous = c
            qs = [p.prompt(c, cfg, 0, 0, swap) for swap in range(2)]
            for u, v in product([0, 1], repeat=2):
                q = combine(*qs, target, other, u, v)
                if u == v:
                    assert q == qs[u]
                cc, x, y, who, m, o = question(q)
                assert who == target and len(m) == len(o) == 6
                for bit, record in [(u, m), (v, o)]:
                    moves = p.moves(0, bit)
                    assert record == {
                        cfg["code"][i]: cfg["code"][j] for i, j in moves.items()
                    }
                    check(c, g, moves)
                    info = cues(cc, x, y, record)
                    assert (
                        info["h"],
                        info["steps"],
                        info["XY_cases"],
                        info["YX_cases"],
                        info["same_categories"],
                    ) == (0, 2, 1 + bit, bit, 1)
                    for fn, gap in [(lambda z: z, 5), (log, 0.022)]:
                        winner, dx, dy, *_ = p.nearest(c, moves, fn)
                        assert abs(dx - dy) >= gap and winner == (
                            "Y" if bit and dist == "near" else "X"
                        )
                z = cues(cc, x, y, m)
                draft.append(
                    dict(
                        id=f"B{n + 1:02}-{dist}-{u}{v}",
                        type="six",
                        target_swap=u,
                        other_swap=v,
                        varied_job=label,
                        yields="、".join(map(str, vals)),
                        X_label=x,
                        reference="X",
                        raw_and_log_nearest="Y" if u and dist == "near" else "X",
                        cost_X=z["dX"],
                        cost_Y=z["dY"],
                        previously_shown=int(q in sent),
                        system=p.SYSTEM,
                        question=q,
                    )
                )
        # Deterministic spaced selection made AFTER observing the original runs.
        for h in [0, 1]:
            uid = f"G{2 + 3 * n:02}-{h}{n % 2}{'ABCD'[n % 4]}"
            item = original[uid]
            cc, x, y, who, m, o = question(item["question"])
            assert cues(cc, x, y, m)["h"] == h and item["system"] == p.SYSTEM
            draft.append(
                dict(
                    id=uid,
                    type="old_anchor",
                    target_swap="",
                    other_swap="",
                    varied_job="",
                    yields="",
                    X_label=x,
                    reference="XY"[h],
                    raw_and_log_nearest="",
                    cost_X="",
                    cost_Y="",
                    previously_shown=1,
                    system=p.SYSTEM,
                    question=item["question"],
                )
            )
    assert len(draft) == len({r["question"] for r in draft}) == 80
    write("offline_only.csv", draft)
    print("Offline only, 64 six-choice prompts and 16 original anchors, no requests.")


if __name__ == "__main__":
    create()
