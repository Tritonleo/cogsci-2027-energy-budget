"""Offline post-review checks against the published 32fff3c tables. Standard library only."""

import csv, json
from collections import Counter
from itertools import combinations, product
from statistics import median
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "risk-05-k-final"
G = {z["group"]: z for z in map(json.loads, (BASE / "data/groups.jsonl").read_text().splitlines())}
F = "ABCD"
H = ["00", "01", "10", "11"]


def read(p):
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (HERE / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def sign(v):
    # Inclusive, two-sided sign-flip test of a signed sum, zeros retained.
    d = {0: 1}
    for x in v:
        temp = Counter()
        for t, n in d.items():
            temp[t + x] += n
            temp[t - x] += n
        d = temp
    return sum(n for t, n in d.items() if abs(t) >= abs(sum(v))) / 2 ** len(v)


def counts(v):
    return [sum(x > 0 for x in v), sum(x == 0 for x in v), sum(x < 0 for x in v)]


def holm(rows):
    high = 0
    for i, z in enumerate(sorted(rows, key=lambda z: z["p_two_sided"])):
        high = max(high, (len(rows) - i) * z["p_two_sided"])
        z["holm_eight"] = min(1, high)


def likelihood_check():
    # Per-set witnesses fixed in the frozen materials. This probabilistic interpretation is post hoc.
    rows = []
    examples = list(G.items()) + [("G01_cf", dict(G["G01"], cat=dict(G["G01"]["cat"], D=[70, 161, 182])))]
    for g, z in examples:
        c = z["cat"]
        for h, v in enumerate(("PFQV", "FQPV")):
            cross = any(sum(c[i]) < sum(c["X"]) < sum(c[j]) for i, j in zip("UTDS", v))
            assert cross == (h == 1 or g == "G01_cf")
            for t, w in enumerate(z["weights"]):

                def value(a):
                    return 10 * sum(c[a]) + w * sum(min(j, z["kink"]) for j in c[a])

                deltas = {i + j: value(i) - value(j) for i, j in zip("UTDS", v)}
                assert all(deltas.values()) and value("XY"[t]) > value("YX"[t])
                miss = [a for a, d in deltas.items() if d < 0]
                assert miss == ([] if h == t else [("UP", "TQ")[h]])
                rows.append(
                    dict(
                        group=g,
                        history=h,
                        type=t,
                        kink=z["kink"],
                        weight=w,
                        preferred="XY"[t],
                        matched=4 - len(miss),
                        miss=",".join(miss),
                        mean_only="Y" if cross else "X",
                        data="hypothetical" if g.endswith("_cf") else "archived_stimulus",
                    )
                )
    write("likelihood.csv", rows)


def shortcuts():
    out = []
    for g, z in G.items():
        c = z["cat"]
        assert sum(c["X"]) > sum(c["Y"])
        for h, v in enumerate(("PFQV", "FQPV")):
            cross = [a + b for a, b in zip("UTDS", v) if sum(c[a]) < sum(c["X"]) < sum(c[b])]
            assert cross == (["TQ"] if h else [])
            out.append(
                dict(
                    group=g,
                    history=h,
                    reference="XY"[h],
                    cross=",".join(cross),
                    mean_only="Y" if cross else "X",
                )
            )
    write("threshold.csv", out)
    # New mathematical counterexample only. All three yields are equally likely.
    z = G["G01"]
    c = dict(z["cat"], D=[70, 161, 182])
    assert z["weights"] == [13, 40] and z["kink"] == 79
    margins = []
    for h, v in enumerate(("PFQV", "FQPV")):

        def val(a):
            return 10 * sum(c[a]) + z["weights"][h] * sum(min(t, z["kink"]) for t in c[a])

        diffs = [val(a) - val(b) for a, b in zip("UTDS", v)] + [val("XY"[h]) - val("YX"[h])]
        assert min(diffs) > 0
        assert any(
            sum(c[a]) < sum(c["X"]) < sum(c[b]) and all(i >= j for i, j in zip(c[b], c["X"]))
            for a, b in zip("UTDS", v)
        )
        margins.append(diffs)
    return margins


def get(model):
    root = BASE if model == "DeepSeek" else HERE.parent / "risk-05-k-final-kimi"
    q = read(root / "tables/questions_answers.csv")
    rules = read(root / "tables/rule_predictions.csv")
    assert len(q) == 800 and all(r["finish"] == "stop" for r in q) and len(rules) == 768
    tokens = [int(r["output"]) for r in q if r["type"] == "预测"]
    assert len(tokens) == 768
    x = {}
    for r in rules:
        a = q[int(r["index"]) - 1]
        assert all(a[k] == r[k] for k in ("id", "repeat", "answer", "physical"))
        g, h, f = r["id"][:3], r["id"][4:6], r["id"][-1]
        assert r["person"] == r["local"] == "XY"[int(h[0])]
        assert (r["answer"] == ("甲" if f in "AC" else "乙")) == (r["physical"] == "X")
        x[g, h, f, int(r["repeat"])] = int(r["physical"] == "X")
    assert len(x) == 768
    return (
        rules,
        x,
        dict(
            total=sum(tokens),
            median=median(tokens),
            mean=sum(tokens) / 768,
            maximum=max(tokens),
            checks=(sum(int(r["output"]) for r in q) - sum(tokens)) / 32,
        ),
    )


def metrics(x, g):
    def s(hs=H, fs=F):
        return sum(x[g, h, f, r] for h, f, r in product(hs, fs, [1, 2]))

    c = [s([h]) for h in H]
    a, b, c0, d = c
    z = dict(
        group=g,
        family=G[g]["family"],
        cell=G[g]["cell"],
        T=a + b - c0 - d,
        O=a + c0 - b - d,
        high=s() - 16,
        first=s(fs="AB") - s(fs="CD"),
        jia=s(fs="AC") - s(fs="BD"),
        label_T=sum((1 if h[0] == "0" else -1) * (s([h], "AC") - s([h], "BD")) for h in H),
    )
    flips = Counter()
    for h, f in product(H, F):
        flips["repeat"] += 2 * (x[g, h, f, 1] != x[g, h, f, 2])
        for key, j, t in [
            ("target", "1" + h[1], f),
            ("other", h[0] + "1", f),
            ("label", h, "BADC"[F.index(f)]),
            ("position", h, "CDAB"[F.index(f)]),
            ("both", h, "DCBA"[F.index(f)]),
        ]:
            if (h, f) < (j, t):
                flips[key] += sum(x[g, h, f, r] != x[g, j, t, u] for r, u in product([1, 2], repeat=2))
    z.update(flips)
    return z


def summarise(model, x, gs, name, reps=(1, 2)):
    n = len(gs) * len(reps)
    c = {(h, f): sum(x[g, h, f, r] for g, r in product(gs, reps)) for h, f in product(H, F)}
    head = [v for (h, f), v in c.items() if h[0] == "0"]
    tail = [v for (h, f), v in c.items() if h[0] == "1"]
    ct = [sum(c[h, f] for f in F) for h in H]
    a, b, c0, d = ct
    return dict(
        model=model,
        subset=name,
        groups=len(gs),
        n_per_cell=n,
        low_h0=min(head),
        high_h1=max(tail),
        worst_gap_pp=100 * (min(head) - max(tail)) / n,
        smallest_matched_pp=100 * min(i - j for i, j in zip(head, tail)) / n,
        T_pp=100 * (a + b - c0 - d) / (8 * n),
        O_pp=100 * (a + c0 - b - d) / (8 * n),
        Ds_pp=100 * (a - d) / (4 * n),
        Dd_pp=100 * (b - c0) / (4 * n),
        **{h + f: c[h, f] for h, f in product(H, F)},
    )


def main():
    likelihood_check()
    info = {"illustrative_margins": shortcuts()}
    groups = []
    bias = []
    conflicts = []
    subsets = []
    for model in ["DeepSeek", "Kimi"]:
        r, x, tokens = get(model)
        z = [metrics(x, g) for g in G]
        groups.extend(dict(model=model, **s) for s in z)
        for col in ["high", "first", "jia", "O"]:
            v = [s[col] for s in z]
            bias.append(
                dict(
                    model=model,
                    contrast=col,
                    numerator=sum(v),
                    denom=768 if col == "high" else 384,
                    pp=100 * sum(v) / (768 if col == "high" else 384),
                    signs=counts(v),
                    p_two_sided=sign(v),
                )
            )
        zr = {
            key: counts([s["target"] - s[key] for s in z])
            for key in ["other", "label", "position", "both", "repeat"]
        }
        changes = [(g, h, f) for g, h, f in product(G, H, F) if x[g, h, f, 1] != x[g, h, f, 2]]
        info[model] = dict(
            tokens=tokens,
            beats_ties_losses=zr,
            flips=len(changes),
            flips_conflict=sum(h[0] != h[1] for g, h, f in changes),
            flips_lin=sum(G[g]["target"] == "小林" for g, h, f in changes),
            O_nonzero=[s["group"] for s in z if s["O"]],
            T_label_interaction_pp=100 * sum(s["label_T"] for s in z) / 192,
            interaction_p=sign([s["label_T"] for s in z]),
            T_gt_abs_O=counts([s["T"] - abs(s["O"]) for s in z]),
            T_gt_abs_nuisance=counts([s["T"] - max(abs(s[k]) for k in ("O", "first", "jia")) for s in z]),
        )
        for code in ["pair_l1", "pair_log", "max_rejection_l1", "log_trace", "median_trace", "local"]:
            a = [t for t in r if t[code] != t["person"]]
            hist = [sum(t["person"] == i for t in a) for i in "XY"]
            hits = [sum(t["person"] == t["physical"] == i for t in r) for i in "XY"]
            conflicts.append(
                dict(
                    model=model,
                    rule=code,
                    n=len(a),
                    sets=len({t["id"][:3] for t in a}),
                    refX=hist[0],
                    refY=hist[1],
                    ref_hits=sum(t["physical"] == t["person"] for t in a),
                    history_weighted_hits=sum(i * j / 384 for i, j in zip(hits, hist)),
                )
            )
        near = {t["id"][:3] for t in r if t["pair_l1"] != t["person"]}
        assert near == {"G01", "G02", "G04", "G08"}
        for g in near:
            assert len({t["pair_l1"] for t in r if t["id"][:3] == g}) == 1
        for name, gs in [
            ("all", list(G)),
            ("F0_near", sorted(near)),
            ("F0_tail", [g for g in G if G[g]["family"] == 0 and g not in near]),
            ("F1+2", [g for g in G if G[g]["family"] != 0]),
        ] + [(f"F{f}", [g for g in G if G[g]["family"] == f]) for f in range(3)]:
            subsets.append(summarise(model, x, gs, name))
        for rep in (1, 2):
            subsets.append(summarise(model, x, list(G), f"round{rep}", (rep,)))
        v = [s["T"] for s in z]
        observed = abs(3 * sum(v[:8]) - sum(v))
        perm = Counter(abs(3 * sum(a) - sum(v)) >= observed for a in combinations(v, 8))
        info[model]["family_perm_unrestricted"] = perm[True] / sum(perm.values())
        # Matched sensitivity. For each generator cell keep all three scores together.
        matched = [[s["T"] for s in z if s["cell"] == j] for j in range(8)]
        info[model]["family_perm_cell"] = (
            sum(abs(3 * sum(a) - sum(v)) >= observed for a in product(*matched)) / 3**8
        )
    holm(bias)
    write("effects.csv", bias)
    write("groups.csv", groups)
    write("conflicts.csv", conflicts)
    write("subsets.csv", subsets)
    (HERE / "audit.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(info)


if __name__ == "__main__":
    main()
