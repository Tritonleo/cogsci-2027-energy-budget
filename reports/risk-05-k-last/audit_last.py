"""Independent offline replay of the final study using only sanitized files.

Never writes to observed inputs. Reports use the full schedule, including any
unissued slots. The primary decisions are those of the frozen score_last.py.
"""

from collections import Counter, defaultdict
from itertools import product
import csv, json, re, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
OBS = BASE / "results"
CELLS = tuple(arm + t for arm in "NF" for t in ["00", "01", "10", "11"]) + ("G0", "G1")
HOLD = 532480


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save(folder, name, rows):
    with (folder / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def signprob(d):
    # Enumerate sign assignments even for tied sets.
    assert len(d) == 16
    counts = [0]
    for delta in d:
        counts = [s + delta for s in counts] + [s - delta for s in counts]
    threshold = sum(d)
    return sum(n >= threshold for n in counts) / 65536


def pair(codes):
    return "".join(codes)


def xcount(codes):
    return sum(x == "X" for x in codes)


def changes(q):
    return int(q in ("XY", "YX"))


def summarize(pairs, c, cut, query):
    x0, x1 = 0, 0
    ids = [key for key, r in pairs.items() if r["cell"] == c and query(r)]
    a = [pairs[i]["pair"] for i in ids]
    v = Counter(a)
    n = len(ids)
    x0 = sum(q[0] == "X" for q in a)
    x1 = sum(q[1] == "X" for q in a)
    n0 = sum(q[0] != "?" for q in a)
    n1 = sum(q[1] != "?" for q in a)
    complete = sum("?" not in q for q in a)
    sw = v["XY"] + v["YX"]
    return dict(
        cell=c,
        subset=cut,
        planned_pairs=n,
        round1_X=x0,
        round1_valid=n0,
        round2_X=x1,
        round2_valid=n1,
        X=x0 + x1,
        valid=n0 + n1,
        XX=v["XX"],
        XY=v["XY"],
        YX=v["YX"],
        YY=v["YY"],
        switches=sw,
        complete_pairs=complete,
        Xlo=(x0 + x1) / (2 * n),
        Xhi=(x0 + x1 + 2 * n - n0 - n1) / (2 * n),
        Rlo=sw / n,
        Rhi=(sw + n - complete) / n,
    )


def calc(pairs):
    a = {c: {} for c in CELLS}
    for row in pairs.values():
        q = row["pair"]
        assert "?" not in q
        a[row["cell"]][row["group"]] = q

    def share(cell):
        return sum(map(xcount, a[cell].values())) / 32

    def sw(cell):
        return sum(map(changes, a[cell].values())) / 16

    d = [xcount(v) - xcount(a["N10"][k]) for k, v in a["N01"].items()]
    r = [changes(v) - changes(a["N01"][k]) for k, v in a["N10"].items()]
    pd, pr = signprob(d), signprob(r)
    ad, ar = (
        (min(1, 2 * pd), min(1, max(2 * pd, pr)))
        if pd <= pr
        else (min(1, max(2 * pr, pd)), min(1, 2 * pr))
    )
    old = share("G0") - share("G1")
    base = share("N00")
    retest = (sw("G0") + sw("G1")) / 2
    gate = old >= 0.5 and retest <= 0.125 and base >= 0.75
    return dict(
        old_T=old,
        old_R=retest,
        base_X=base,
        gate=gate,
        Dnear=sum(d) / 32,
        Rnear=sum(r) / 16,
        Dfar=share("F01") - share("F10"),
        Rfar=sw("F10") - sw("F01"),
        interaction=sum(d) / 32 - share("F01") + share("F10"),
        Rboth_minus_none=sw("N11") - sw("N00"),
        drop_both=base - share("N11"),
        p_direction=pd,
        p_repeat=pr,
        adjusted_direction=ad,
        adjusted_repeat=ar,
        pass_direction=gate and sum(d) >= 8 and ad <= 0.05,
        pass_repeat=gate and sum(r) >= 2 and ar <= 0.05,
    )


def audit(dest):
    q = {
        a["id"]: a
        for a in map(json.loads, (BASE / "questions.jsonl").read_text().splitlines())
    }
    full = read(OBS / "questions_answers.csv")
    raw = read(OBS / "answers.csv")
    plan = read(BASE / "schedule.csv")
    summary = json.loads((OBS / "summary.json").read_text())
    assert len(full) == len(raw) == len(plan) == 320 and len(q) == 160
    recorded = defaultdict(list)
    for r, a, t in zip(full, raw, plan, strict=True):
        assert all(r[k] == v for k, v in a.items())
        assert all(r[k] == t[k] for k in ("index", "id", "repeat"))
        uid = r["id"]
        assert all(q[uid][k] == r[k] for k in ("question", "system"))
        cat = {
            name: tuple(map(int, values.split("、")))
            for name, values in re.findall(
                r"([甲乙])可得(\d+、\d+、\d+)份", r["question"]
            )
        }
        x, y = sorted(cat, key=lambda k: -sum(cat[k]))
        assert (
            sum(cat[x]) > sum(cat[y])
            and cat[x][0] < cat[y][0]
            and q[uid]["x_label"] == x
        )
        assert r["finish"] in (
            "stop",
            "invalid",
            "unknown",
            "length",
            "unsent",
            "unsettled",
        )
        assert r["answer"] in (("甲", "乙") if r["finish"] == "stop" else ("",))
        assert r["physical"] == {"": "", x: "X", y: "Y"}[r["answer"]]
        recorded[uid].append(r)
        if r["factor"]:
            price = int(r["factor"])
            n, c, o = [int(r[k]) for k in ("input", "cached", "output")]
            assert price in (1, 2) and 0 <= c <= n <= 4096 and 0 <= o <= 65536
            assert int(r["estimate_e8"]) == price * (100 * (n - c) + 2 * c + 400 * o)
            assert int(r["upper_micro"]) == price * (n + 4 * o)
        else:
            assert int(r["upper_micro"]) == (0 if r["finish"] == "unsent" else HOLD)
    pairs = {}
    for uid, t in q.items():
        a, b = recorded[uid]
        assert (a["repeat"], b["repeat"]) == ("1", "2")
        name = re.search(r"如果由(小[林沈])自己决定", a["question"])[1]
        pos = int(
            a["question"].index(t["x_label"] + "可得")
            < a["question"].index(("乙" if t["x_label"] == "甲" else "甲") + "可得")
        )
        cell = t["arm"] + (t["cell"][0] if t["arm"] == "G" else t["cell"])
        pairs[uid] = dict(
            id=uid,
            group=t["group"],
            cell=cell,
            target=name,
            x_label=t["x_label"],
            x_first=pos,
            index1=a["index"],
            index2=b["index"],
            answer1=a["answer"],
            answer2=b["answer"],
            status1=a["finish"],
            status2=b["finish"],
            pair=pair([a["physical"] or "?", b["physical"] or "?"]),
        )
    assert all(sum(z["cell"] == c for z in pairs.values()) == 16 for c in CELLS)
    strata = [
        ("all", lambda z: True),
        ("jia", lambda z: z["x_label"] == "甲"),
        ("yi", lambda z: z["x_label"] == "乙"),
        ("first", lambda z: z["x_first"]),
        ("second", lambda z: not z["x_first"]),
    ]
    detailed = [summarize(pairs, c, n, fn) for n, fn in strata for c in CELLS]
    agg = {r["cell"]: r for r in detailed if r["subset"] == "all"}
    for cell, z in summary["cells"].items():
        assert all(agg[cell][k] == v for k, v in z.items())
    miss = [(r["id"], int(r["repeat"]) - 1) for r in raw if not r["answer"]]
    assert len(miss) == summary["missing"]
    assert sum(r["finish"] != "unsent" for r in raw) == summary["issued"]
    assert summary["eligible"] == (
        len(miss) <= 4 and all(r["finish"] not in ("unsent", "unsettled") for r in raw)
    )
    comps = []
    if len(miss) <= 4:
        for scenario in product("XY", repeat=len(miss)):
            pp = {k: dict(r) for k, r in pairs.items()}
            for (uid, j), x in zip(miss, scenario, strict=True):
                v = list(pp[uid]["pair"])
                assert v[j] == "?"
                v[j] = x
                pp[uid]["pair"] = pair(v)
            comps.append(
                dict(assumed_by_schedule=pair(scenario) or "observed", **calc(pp))
            )
        for k, bounds in summary["completion_range"].items():
            assert bounds == [fn(row[k] for row in comps) for fn in (min, max)]
    for k in ("pass_direction", "pass_repeat"):
        assert summary[k] == (summary["eligible"] and all(z[k] for z in comps))
    bound_rows = []
    for tag, positive, negative, field in [
        ("Dnear", "N01", "N10", "X"),
        ("Dfar", "F01", "F10", "X"),
        ("Rnear", "N10", "N01", "R"),
        ("Rfar", "F10", "F01", "R"),
        ("old_T", "G0", "G1", "X"),
        ("drop_both", "N00", "N11", "X"),
        ("Rboth_minus_none", "N11", "N00", "R"),
        ("Fdrop_both", "F00", "F11", "X"),
        ("FRboth_minus_none", "F11", "F00", "R"),
    ]:
        lo = agg[positive][field + "lo"] - agg[negative][field + "hi"]
        hi = agg[positive][field + "hi"] - agg[negative][field + "lo"]
        if tag in summary["all_missing_bounds"]:
            assert [lo, hi] == summary["all_missing_bounds"][tag]
        bound_rows.append(dict(contrast=tag, lo=lo, hi=hi))
    for tag in ["old_R", "interaction"]:
        lo, hi = summary["all_missing_bounds"][tag]
        bound_rows.append(dict(contrast=tag, lo=lo, hi=hi))
    lo = bound_rows[2]["lo"] - bound_rows[3]["hi"]
    hi = bound_rows[2]["hi"] - bound_rows[3]["lo"]
    bound_rows.append(dict(contrast="Rnear_minus_Rfar", lo=lo, hi=hi))
    costs = []
    for label, z in [("round1", raw[:160]), ("round2", raw[160:]), ("total", raw)]:

        def total(k):
            return sum(int(t[k] or 0) for t in z)

        cnt = Counter(t["finish"] for t in z)
        settled = [t for t in z if t["factor"]]
        est = total("estimate_e8") / 1e8
        bound = total("upper_micro") / 1e6
        conservative = (
            sum(
                (int(t["input"]) + 4 * int(t["output"])) * 2
                if t["factor"]
                else int(t["upper_micro"])
                for t in z
            )
            / 1e6
        )
        costs.append(
            dict(
                subset=label,
                issued=len(z) - cnt["unsent"],
                settled=len(settled),
                valid=cnt["stop"],
                truncated=cnt["length"],
                invalid=cnt["invalid"],
                unknown=cnt["unknown"],
                unsent=cnt["unsent"],
                input=total("input"),
                cached=total("cached"),
                output=total("output"),
                max_output=max([int(t["output"]) for t in settled] + [0]),
                factor1=sum(t["factor"] == "1" for t in z),
                factor2=sum(t["factor"] == "2" for t in z),
                estimated_cny=est,
                uncached_with_holds_cny=bound,
                peak_rate_with_holds_cny=conservative,
            )
        )
    sc = summary["costs"]
    assert sc["estimated_cny"] == est and sc["including_reserves_cny"] == bound
    assert (
        sc["peak_rate_including_reserves_cny"] == conservative <= sc["peak_cny"] <= 60
    )
    assert all(sc["peak_cny"] >= v for v in (est, bound))
    rules = []
    for rule, cond in summary["descriptive_only"].items():

        def predicted(c):
            return (
                "Y"
                if dict(
                    order=False,
                    target=c[1] == "1",
                    anyone="1" in c,
                    nearest=c[:2] == "N1",
                    other=c[0] == "N" and c[2] == "1",
                )[rule]
                else "X"
            )

        preds = [
            (predicted(z["cell"]), x)
            for z in pairs.values()
            if z["cell"][0] != "G"
            for x in z["pair"]
            if x != "?"
        ]
        assert cond["hits"] == sum(x == y for x, y in preds) and cond["valid"] == len(
            preds
        )
        rules.append(dict(rule=rule, **cond))
    dest.mkdir(exist_ok=True, parents=True)
    for fname, rows in [
        ("pairs", list(pairs.values())),
        ("cells_by_subset", detailed),
        ("logical_bounds", bound_rows),
        ("costs", costs),
        ("rule_counts", rules),
        ("completions", comps),
    ]:
        if rows:
            save(dest, fname + ".csv", rows)
    print(
        "Final batch verified against the sanitized schedule, codes, repeat pairs, costs and frozen decisions."
    )
    print(
        "Missing",
        len(miss),
        "enumerated scenarios",
        len(comps),
        "direction",
        summary["pass_direction"],
        "repeat",
        summary["pass_repeat"],
    )


if __name__ == "__main__":
    audit(Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "tables")
