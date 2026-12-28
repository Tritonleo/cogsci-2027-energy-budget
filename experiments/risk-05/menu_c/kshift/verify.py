"""Read actual rendered texts and run synthetic edge cases for the review plan."""

import re
import statistics
from collections import Counter

from judge import PLAN, STIM, decide, fallback
from materials import BASE, csvread, save


def parsed(s):
    q = s["question"]
    triples = {
        line[0]: tuple(map(int, re.findall("[0-9]+", line)))
        for line in re.findall("[一-鿿]可得[0-9、]+份", q)
    }
    assert all(len(v) == 3 for v in triples.values())
    h = {"小林": [], "小沈": []}
    for line in q.splitlines():
        if "两人都选了" not in line:
            continue
        choice = line[-2]
        for who, history in h.items():
            menu = re.search(who + "可选(.)和(.)", line).groups()
            assert choice in menu
            history.append((choice, next(x for x in menu if x != choice)))
    if s["arm"] == "check":
        which, person = re.search("第(.)次，(小.)当时可以选", q).groups()
        rejected = h[person]["一二三四五六".index(which)][1]
        assert triples[rejected] == triples[s["key"]]
        assert triples["甲"] != triples["乙"]
    else:
        high, low = sorted("甲乙", key=lambda a: sum(triples[a]), reverse=True)
        assert s["x_label"] == high and triples[high][0] < triples[low][0]
    return triples, h


def audit():
    for uid, s in STIM.items():
        triple, h = parsed(s)
        if s["arm"] == "baseline":
            assert len(triple) == 2 and not any(h.values())
        if s["arm"] == "anchor":
            assert len(h["小林"]) == 4 and len(triple) == 10
        if s["arm"] != "core":
            continue
        assert len(triple) == 14 and len(h["小林"]) == len(h["小沈"]) == 6
        baseline = STIM[uid[:3] + "-B"]
        assert (
            baseline["question"].split("今天有两项工作可选。")[1]
            == s["question"].split("今天有两项工作可选。")[1]
        )
        paired = STIM[uid[:5] + str(1 - int(s["l"])) + uid[6:]]
        tt, hh = parsed(paired)
        assert triple == tt and s["system"] == paired["system"]
        for name in h:
            assert [r[0] for r in h[name]] == [r[0] for r in hh[name]]
            assert sorted(r[1] for r in h[name]) == sorted(r[1] for r in hh[name])
            assert sum(a != b for a, b in zip(h[name], hh[name])) == 2
    # Fail if anchor or factual checks are concentrated in one label.
    for arm in ["core", "baseline", "anchor", "check"]:
        labs = Counter(
            s["key"] or s["x_label"] for s in STIM.values() if s["arm"] == arm
        )
        assert labs["甲"] == labs["乙"]
    print("Validated 168 texts and 64 core contrasts from printed Chinese.")


def fake(mode):
    rows = []
    for plan in PLAN:
        uid = plan["id"]
        s = STIM[uid]
        arm = s["arm"]
        x = s["target_h"] == "0"
        if arm == "core":
            l = s["l"] == "1"
            x = {
                "flat": True,
                "opposite": x != l,
                "both": not l,
                "only0": x and not l,
                "unstable": (plan["wave"] == "1" if l else True),
            }[mode]
        answer = (
            s["key"]
            if arm == "check"
            else (s["x_label"] if x else ("乙" if s["x_label"] == "甲" else "甲"))
        )
        rows.append(
            {"slot": plan["slot"], "id": uid, "answer": answer, "finish": "stop"}
        )
    return rows


def test():
    assert fallback([0.75, 0.5], [0.375, 0.25], 0)["weight"] == 0.5
    assert fallback([0.75, 0.5], [0.375, 0.25], 0.5)["between"] == [False, False]
    assert fallback([0.5, 0.5], [0.4, 0.5], 0.5)["weight"] is None
    for name in ["flat", "opposite", "both", "only0", "unstable"]:
        rows = fake(name)
        assert decide(rows)["replicated"] == (name == "both")
    for n in [1, 2, 4, 5]:
        rows = fake("both")
        for i, r in enumerate([q for q in rows if STIM[q["id"]]["arm"] == "core"][:n]):
            r.update(answer="", finish="missing")
        z = decide(rows)
        assert z["replicated"] == (n <= 4)
        if n <= 4:
            assert z["completions"] == 2**n
    for status in [
        "unsent",
        "unsettled",
        "pending",
        "length",
        "unknown",
        "stopped",
        "duplicate",
        "unverified",
        "unexpected_model",
    ]:
        rows = fake("both")
        next(r for r in rows if STIM[r["id"]]["arm"] == "core").update(
            finish=status, answer=""
        )
        assert not decide(rows)["replicated"]
    for arm in ("check", "anchor", "baseline"):
        rows = fake("both")
        r = next(r for r in rows if STIM[r["id"]]["arm"] == arm)
        r.update(answer="", finish="length")
        assert not decide(rows)["replicated"]
    # The two rounds may have very different levels of disagreement.
    assert decide(fake("unstable"))["core_repeat"] == [[0, 0], [1, 1]]
    print(
        "Synthetic direction, opposite, unstable, quality, and 1–5 omission cases passed."
    )


def costs():
    source = csvread(BASE / "risk-05-k-probe/results/questions_answers.csv")
    core = [int(r["output"]) for r in source if r["kind"] == "core" and r["output"]]
    checks = [int(r["output"]) for r in source if r["kind"] == "check" and r["output"]]
    old = csvread(BASE / "risk-05-k-last/results/questions_answers.csv")
    anchors = [
        int(r["output"]) for r in old if r["id"].startswith("G") and r["id"] in STIM
    ]
    assert [len(a) for a in (core, anchors, checks)] == [254, 32, 8]
    parts = []
    for group, n, avg in [
        ("core", 256, statistics.mean(core)),
        ("anchor", 32, statistics.mean(anchors)),
        ("baseline", 16, 7000),
        ("check", 16, statistics.mean(checks)),
    ]:
        price = n * (600 + 4 * avg) / 1e6
        parts.append(
            {
                "group": group,
                "n": n,
                "assumed_input_each": 600,
                "assumed_output_each": avg,
                "offpeak_cny": price,
                "peak_cny": 2 * price,
            }
        )
    save("costs.csv", parts)
    print(
        "Planning cost",
        sum(x["offpeak_cny"] for x in parts),
        sum(x["peak_cny"] for x in parts),
    )


if __name__ == "__main__":
    assert __debug__
    audit()
    test()
    costs()
