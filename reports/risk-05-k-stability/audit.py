"""Post hoc checks from the published prompts and final codes. No network or collection."""

import csv
import re
from collections import Counter, defaultdict
from itertools import permutations, product
from math import log
from pathlib import Path
from statistics import mean

OUT = Path(__file__).resolve().parent
REPORTS = OUT.parent
SOURCES = {
    "original_DS": "risk-05-k-final/tables",
    "original_Kimi": "risk-05-k-final-kimi/tables",
    "probe_DS": "risk-05-k-probe/results",
}


def read(src):
    with src.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def question(q):
    c = {
        a: tuple(map(int, s.split("、")))
        for a, s in re.findall(r"(.)可得(\d+、\d+、\d+)份", q)
    }
    x, y = sorted("甲乙", key=lambda a: -sum(c[a]))
    assert sum(c[x]) > sum(c[y]) and c[x][0] < c[y][0]
    who = re.search("如果由(小[林沈])自己决定", q)[1]
    other = next(a for a in ("小林", "小沈") if a != who)
    m = {who: {}, other: {}}
    for line in q.splitlines():
        if "两人都选了" not in line:
            continue
        pick = re.search("都选了(.)。", line)[1]
        for name, a, b in re.findall("(小[林沈])可选(.)和(.)", line):
            assert pick in (a, b)
            m[name][pick] = b if a == pick else a
    assert len(m[who]) == len(m[other]) and len(c) == 2 * len(m[who]) + 2
    assert set(m[who].values()) == set(m[other].values())
    return c, x, y, who, m[who], m[other]


def cues(c, x, y, m):
    # Minimum number of observed pairs needed in a path. Dominance edges have cost zero.
    d = {
        (a, b): 0
        if a == b or all(i >= j for i, j in zip(c[a], c[b], strict=True))
        else 999
        for a, b in product(c, repeat=2)
    }
    for a, b in m.items():
        assert min(d[a, b], d[b, a]) == 999
        d[a, b] = 1
    for t in c:
        for i in c:
            for j in c:
                d[i, j] = min(d[i, j], d[i, t] + d[t, j])
    assert all(max(d[i, j], d[j, i]) == 999 for i, j in permutations(c, 2))
    assert max(d[x, y], d[y, x]) == 999 and min(d[x, y], d[y, x]) in (1, 2)

    def dist(a, b, fn=lambda z: z):
        return sum(abs(fn(i) - fn(j)) for i, j in zip(c[a], c[b], strict=True))

    def tag(a, metric=dist):
        dx, dy = metric(a, x), metric(a, y)
        return "X" if dx < dy else "Y" if dx > dy else "="

    def cnt(t):
        return sum(tag(a) + tag(b) == t for a, b in m.items())

    def cost(i, j):
        return min(dist(a, i) + dist(b, j) for a, b in m.items())

    dX, dY = cost(x, y), cost(y, x)
    metrics = [
        lambda a, b: dist(a, b, log),
        lambda a, b: abs(c[a][0] - c[b][0]),
        lambda a, b: abs(c[a][-1] - c[b][-1]),
    ]
    invariant = all(tag(a) == tag(a, f) for f in metrics for a in c)
    return dict(
        h=int(d[x, y] > d[y, x]),
        steps=min(d[x, y], d[y, x]),
        XY_cases=cnt("XY"),
        YX_cases=cnt("YX"),
        tied_job=int(any(tag(a) == "=" for a in c)),
        same_categories=int(invariant),
        dX=dX,
        dY=dY,
    )


def load():
    out = []
    for src, path in SOURCES.items():
        pairs = defaultdict(dict)
        for r in read(REPORTS / path / "questions_answers.csv"):
            if r["repeat"] not in ("1", "2"):
                continue
            assert r["repeat"] not in pairs[r["id"]]
            pairs[r["id"]][r["repeat"]] = r
        assert len(pairs) == (144 if src == "probe_DS" else 384)
        for uid, rs in sorted(pairs.items()):
            a, b = rs["1"], rs["2"]
            assert (a["question"], a["system"]) == (b["question"], b["system"])
            c, x, y, who, m, o = question(a["question"])
            p = cues(c, x, y, m)
            side = cues(c, x, y, o)["h"]
            new = src == "probe_DS"
            core = new and a["kind"] == "core"
            if new:
                assert p["steps"] == 2 and p["same_categories"] and not p["tied_job"]
                assert "XY"[p["h"]] == a["reference"] == b["reference"]
                assert (p["h"], side) == tuple(
                    map(int, uid[6:8] if core else uid[6:8][::-1])
                )
            else:
                assert (p["h"], side) == tuple(map(int, uid[4:6]))
            for r in [a, b]:
                if not r["answer"]:
                    assert (
                        src == "probe_DS"
                        and int(r["index"]) in (249, 274)
                        and r["finish"] == "unknown"
                    )
                else:
                    assert (
                        r["finish"] == "stop"
                        and r["answer"] in (x, y)
                        and r["physical"] == ("X" if r["answer"] == x else "Y")
                    )
            out.append(
                dict(
                    source=src,
                    id=uid,
                    group=uid[:3],
                    part="core" if core else "name" if new else "original",
                    k=uid[4] if new else "",
                    l=uid[5] if new else "",
                    **p,
                    o=side,
                    target=who,
                    x_label=x,
                    x_first=int(
                        a["question"].index(x + "可得")
                        < a["question"].index(y + "可得")
                    ),
                    answer1=a["answer"],
                    answer2=b["answer"],
                    pair=a["physical"] + (b["physical"] or "?"),
                    cache1=a["cached"],
                    cache2=b["cached"],
                    tokens1=a["output"],
                    tokens2=b["output"],
                )
            )
    return out


def summarize(rows, scope):
    ok = [r for r in rows if "?" not in r["pair"]]
    c = Counter(r["pair"] for r in ok)
    both = sum(r["pair"] == "XY"[r["h"]] * 2 for r in ok)
    switch = c["XY"] + c["YX"]
    return dict(
        scope=scope,
        planned=len(rows),
        n=len(ok),
        XX=c["XX"],
        XY=c["XY"],
        YX=c["YX"],
        YY=c["YY"],
        switch=switch,
        both_reference=both,
        both_opposite=len(ok) - both - switch,
        X1=sum(r["pair"][0] == "X" for r in rows),
        N1=len(rows),
        X2=sum(r["pair"][1] == "X" for r in ok),
        N2=len(ok),
        mean_output_complete=""
        if any(not r["tokens2"] for r in ok)
        else round(mean(int(r[key]) for r in ok for key in ["tokens1", "tokens2"]), 2),
        min_dX=min(r["dX"] for r in rows),
        max_dX=max(r["dX"] for r in rows),
        min_dY=min(r["dY"] for r in rows),
        max_dY=max(r["dY"] for r in rows),
    )


def contrast(rows, case):
    assert (
        len(
            {
                sum((r["h"], r["o"]) == ho for r in rows)
                for ho in product([0, 1], repeat=2)
            }
        )
        == 1
    )

    def share(h, o):
        return mean(
            r["pair"].count("X") / 2 for r in rows if (r["h"], r["o"]) == (h, o)
        )

    a, b, c, d = [share(*z) for z in product([0, 1], repeat=2)]
    T = (a + b - c - d) / 2
    other = (a + c - b - d) / 2
    z = summarize(rows, case)
    assert (
        len(rows) == z["n"]
        and abs(T - (z["both_reference"] - z["both_opposite"]) / len(rows)) < 1e-10
    )
    return dict(**z, T=T, O=other, S=a - d, D=b - c)


def aggregate(pairs):
    rows = []
    for src in SOURCES:
        rr = [r for r in pairs if r["source"] == src]
        rows.append(summarize(rr, src))
        base = [r for r in rr if r["part"] != "name"]
        for label, sub in [
            ("both_close", [r for r in base if max(r["dX"], r["dY"]) <= 39]),
            (
                "two_to_one",
                [
                    r
                    for r in base
                    if (r["XY_cases"], r["YX_cases"], r["tied_job"]) == (2, 1, 0)
                ],
            ),
            (
                "two_close_steps",
                [r for r in base if max(r["dX"], r["dY"]) <= 39 and r["steps"] == 2],
            ),
        ]:
            if sub:
                rows.append(summarize(sub, src + ":" + label))
        if src != "probe_DS":
            for s in [1, 2]:
                rows.append(
                    summarize([r for r in rr if r["steps"] == s], src + f":steps={s}")
                )
            for mixed in [False, True]:
                rows.append(
                    summarize(
                        [
                            r
                            for r in rr
                            if not r["tied_job"]
                            and bool(r["XY_cases"] * r["YX_cases"]) == mixed
                        ],
                        src + f":both_directions={mixed}_no_ties",
                    )
                )
            continue
        core = [r for r in rr if r["part"] == "core"]
        rows.extend(
            [
                summarize(core, "core"),
                summarize([r for r in rr if r["part"] == "name"], "names"),
            ]
        )
        for h, swap in product([0, 1], ["0", "1"]):
            cell = [r for r in core if r["l"] == swap and r["h"] == h]
            assert len(cell) == 32 and all(
                (r["XY_cases"], r["YX_cases"])
                == ((1, 0) if h == 0 and swap == "0" else (2, 1))
                for r in cell
            )
            rows.append(summarize(cell, f"h{h}_l{swap}"))
        for swap in "01":
            cell = [r for r in core if r["l"] == swap]
            rows.append(summarize(cell, f"l{swap}"))
            for v in (True, False):
                rows.append(
                    summarize(
                        [r for r in cell if (r["h"] == r["o"]) == v],
                        f"l{swap}_same_history={v}",
                    )
                )
            for h in [0, 1]:
                rows.append(
                    summarize(
                        [r for r in cell if r["h"] == h and int(r["cache1"]) == 0],
                        f"h{h}_l{swap}_no_first_cache",
                    )
                )
    for k in "01":
        for swap in "01":
            rows.append(
                summarize(
                    [r for r in core if r["k"] == k and r["l"] == swap], f"k{k}_l{swap}"
                )
            )
    write("summary.csv", rows)
    bounds = [
        contrast([r for r in pairs if r["source"] == s], s)
        for s in ("original_DS", "original_Kimi")
    ]
    groups = []
    for g in sorted({r["group"] for r in core}):
        groups.append(summarize([r for r in core if r["group"] == g], g + "_all"))
        for h, swap in product([0, 1], ["0", "1"]):
            groups.append(
                summarize(
                    [
                        r
                        for r in core
                        if r["group"] == g and r["l"] == swap and r["h"] == h
                    ],
                    f"{g}_h{h}_l{swap}",
                )
            )
    write("by_set.csv", groups)
    misses = sorted(r["id"] for r in core if "?" in r["pair"])
    assert misses == ["N03-1111", "N07-0111"]
    for letters in product("XY", repeat=2):
        alt = dict(zip(misses, letters, strict=True))
        rr = [dict(r, pair=r["pair"].replace("?", alt.get(r["id"], ""))) for r in core]
        # Experimental estimates are undefined for the missing token counts. Use only answer fields.
        tag = "hypothetical_N03_N07_" + "".join(letters)
        for scope in ["all", "00", "01", "10", "11"]:
            bounds.append(
                contrast(
                    [r for r in rr if scope == "all" or r["k"] + r["l"] == scope],
                    tag + "_" + scope,
                )
            )
    write("decomposition.csv", bounds)


def sensitivity(pairs):
    core = [r for r in pairs if r["part"] == "core"]
    missing = sorted(r["id"] for r in core if "?" in r["pair"])
    table = []
    for letters in product("XY", repeat=2):
        alt = dict(zip(missing, letters, strict=True))
        rr = [dict(r, pair=r["pair"].replace("?", alt.get(r["id"], ""))) for r in core]
        for subset in ["all", "l0", "l1", "round1", "round2"] + sorted(
            {r["group"] for r in rr}
        ):
            z = rr
            if subset in ("l0", "l1"):
                z = [r for r in rr if r["l"] == subset[1]]
            if subset.startswith("N"):
                z = [r for r in rr if r["group"] != subset]
            if subset.startswith("round"):
                z = [dict(r, pair=r["pair"][int(subset[-1]) - 1] * 2) for r in rr]
            data = contrast(z, subset)
            table.append(
                dict(
                    completion_N03_N07="".join(letters),
                    subset_or_omitted_set=subset,
                    T=data["T"],
                    O=data["O"],
                    S=data["S"],
                    D=data["D"],
                    R="" if subset.startswith("round") else data["switch"] / len(z),
                )
            )
    write("sensitivity.csv", table)


if __name__ == "__main__":
    pairs = load()
    write("pairs.csv", pairs)
    aggregate(pairs)
    sensitivity(pairs)
    print(
        "Paired",
        len(pairs),
        "distinct within-run prediction prompts. No missing response was replaced.",
    )
