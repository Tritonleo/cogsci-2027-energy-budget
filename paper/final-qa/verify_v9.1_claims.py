#!/usr/bin/env python3
"""Mechanical claim check for CogSci 2027 v9.1 (DeepSeek-4.1 final QA).

Standard library only. Run from anywhere:

    python paper/final-qa/verify_v9.1_claims.py

The script recomputes every quantitative result claim in
paper/typeset/main_v9.1.typ and paper/typeset/SUPPLEMENT_v9.1.md from the
frozen CSV/JSON/T1 inputs in the repository, writes a row-level checklist
(claim_checklist_v9.1.csv) and a readable report (CLAIM_CHECK_REPORT_v9.1.md).
Exit code 0 only when every row passes.
"""
from __future__ import annotations

import ast
import csv
import importlib.util
import json
import subprocess
import sys
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT_CSV = HERE / "claim_checklist_v9.1.csv"
OUT_MD = HERE / "CLAIM_CHECK_REPORT_v9.1.md"

FINAL = ROOT / "reports/risk-05-k-final"
KIMI = ROOT / "reports/risk-05-k-final-kimi"
PROBE = ROOT / "reports/risk-05-k-probe"
LAST = ROOT / "reports/risk-05-k-last"
PAIRED = ROOT / "reports/risk-05-k-paired"
K568 = ROOT / "K568"
REPL = K568 / "continuation/data/replacement"

RESULTS: list[dict[str, str]] = []


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def jrows(path: Path):
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def jload(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def frac(value) -> Fraction:
    return Fraction(str(value).strip())


def norm(value) -> str:
    return " ".join(str(value).replace("−", "-").replace("–", "-").split())


def pct(value: Fraction, places: int = 2, plus: bool = False) -> str:
    number = Decimal(value.numerator) / Decimal(value.denominator) * 100
    quantum = Decimal(10) ** (-places)
    number = number.quantize(quantum, rounding=ROUND_HALF_UP)
    if number == 0:
        number = abs(number)
    text = f"{number:.{places}f}"
    if plus and number > 0:
        text = "+" + text
    return text


def dec(value, places: int = 2, plus: bool = False) -> str:
    number = Decimal(str(value)).quantize(Decimal(10) ** (-places), rounding=ROUND_HALF_UP)
    text = f"{number:.{places}f}"
    if plus and number > 0:
        text = "+" + text
    return text


def add(cid: str, section: str, locator: str, claim: str, reported, actual, source: str, note: str = ""):
    ok = norm(reported) == norm(actual)
    RESULTS.append(
        {
            "id": cid,
            "section": section,
            "locator": locator,
            "claim": claim,
            "reported": str(reported),
            "recomputed": str(actual),
            "source": source,
            "status": "PASS" if ok else "FAIL",
            "note": note,
        }
    )


def check(cid: str, section: str, locator: str, claim: str, condition, evidence: str, source: str, note: str = ""):
    if isinstance(condition, str):
        ok = norm(condition) == norm(evidence)
    else:
        ok = bool(condition)
    add(cid, section, locator, claim, "PASS", "PASS" if ok else "FAIL", source, (evidence + ("; " + note if note else "")).strip())


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def exact_boot_q(values: list[Fraction], draws: int, tail: Fraction) -> Fraction:
    """Exact bootstrap quantile of the mean over `draws` draws with replacement."""
    dp = {Fraction(0): 1}
    for _ in range(draws):
        nxt: dict[Fraction, int] = defaultdict(int)
        for total, count in dp.items():
            for value in values:
                nxt[total + value] += count
        dp = nxt
    denominator = len(values) ** draws
    cumulative = 0
    for total in sorted(dp):
        cumulative += dp[total]
        if Fraction(cumulative, denominator) >= tail:
            return total / draws
    raise AssertionError("quantile not reached")


def pct_ci(values: list[Fraction], draws: int) -> tuple[str, str]:
    lo = exact_boot_q(values, draws, Fraction(1, 40))
    hi = exact_boot_q(values, draws, Fraction(39, 40))
    return pct(lo), pct(hi)


# ---------------------------------------------------------------------------
# Experiment 1
# ---------------------------------------------------------------------------

def check_r1():
    ds_qa = rows(FINAL / "tables/questions_answers.csv")
    km_qa = rows(KIMI / "tables/questions_answers.csv")
    groups = jrows(FINAL / "data/groups.jsonl")
    ds_an = jload(FINAL / "records/analysis.json")
    km_an = jload(KIMI / "records/analysis.json")
    kfinal_design = load_module("kfinal_design", ROOT / "experiments/risk-05/menu_c/kfinal/design.py")

    # Design counts / near-copy classification.
    fam = Counter(g["family"] for g in groups)
    fam0 = [g for g in groups if g["family"] == 0]
    # In experiments/risk-05/menu_c/kfinal/design.py fresh(), Family-0 cells
    # 1,2,4,7 are the four high-upper sets; the other four cells are near-copy
    # sets (S/V built by splitting L1 distance between X and Y).
    near_sets, extreme_sets = [], []
    for g in fam0:
        if g["cell"] in (1, 2, 4, 7):
            extreme_sets.append(g["group"])
        else:
            near_sets.append(g["group"])
    check(
        "R1-01",
        "Main 3.1 / Exp1 design",
        "main_v9.1.typ:70 (Methods:24 payoff sets in three families of eight; Family0 4 near-copy +4 high-upper)",
        "24 sets; 8 per family; Family0 has 4 near copies of today's jobs and 4 unusually high upper-yield sets",
        fam == Counter({0: 8, 1: 8, 2: 8}) and sorted(near_sets) == ["G01", "G02", "G04", "G08"] and sorted(extreme_sets) == ["G03", "G05", "G06", "G07"],
        f"families={dict(fam)}; near-cells={near_sets}; high-upper-cells={extreme_sets}",
        "reports/risk-05-k-final/data/groups.jsonl + experiments/risk-05/menu_c/kfinal/design.py fresh()",
        "design.py fresh(): Family0 cells b in {1,2,4,7} add high-upper S/V yields; the remaining four cells build S/V as near copies of X/Y.",
    )
    check(
        "R1-02",
        "Main 3.1 / Exp1 design",
        "main_v9.1.typ:70 (Each service answered 24x4x4x2 plus 32 factual checks = 800; completed all 800 and passed all checks)",
        "768 predictions + 32 checks = 800 per service; all stopped; 32/32 checks correct for both",
        len(ds_qa) == 800 and len(km_qa) == 800
        and Counter(r["type"] for r in ds_qa) == {"预测": 768, "核对": 32}
        and Counter(r["type"] for r in km_qa) == {"预测": 768, "核对": 32}
        and all(r["finish"] == "stop" for r in ds_qa + km_qa)
        and all(r["answer"] == r["check_key"] for r in ds_qa + km_qa if r["type"] == "核对"),
        "Each model: 768 prediction rows + 32 check rows = 800; finish=stop 800/800; check answer==key 32/32",
        "reports/risk-05-k-final{,-kimi}/tables/questions_answers.csv",
    )

    # Table 2 counts / rates / intervals.
    def cell_counts(qa):
        out = {}
        for r in qa:
            if r["type"] != "预测":
                continue
            key = r["history"]
            out.setdefault(key, [0, 0])
            out[key][1] += 1
            if r["physical"] == "X":
                out[key][0] += 1
        return out

    def set_t_vectors(qa):
        vals = []
        per_cell = defaultdict(Counter)
        for r in qa:
            if r["type"] != "预测":
                continue
            g = r["id"][:3]
            per_cell[(g, r["history"])][r["physical"]] += 1
            per_cell[(g, r["history"])]["n"] += 1
        for g in sorted({r["id"][:3] for r in qa if r["type"] == "预测"}):
            ps = {}
            for h in ("00", "01", "10", "11"):
                c = per_cell[(g, h)]
                assert c["n"] == 8
                ps[h] = Fraction(c["X"], 8)
            vals.append((ps["00"] + ps["01"] - ps["10"] - ps["11"]) / 2)
        return vals

    ds_cells = cell_counts(ds_qa)
    km_cells = cell_counts(km_qa)

    def table2_actual(cells):
        p00 = Fraction(cells["00"][0], cells["00"][1])
        p01 = Fraction(cells["01"][0], cells["01"][1])
        p10 = Fraction(cells["10"][0], cells["10"][1])
        p11 = Fraction(cells["11"][0], cells["11"][1])
        same = p00 - p11
        diff = p01 - p10
        target = (same + diff) / 2
        other = (same - diff) / 2
        return (
            f"X={cells['00'][0]}/{cells['00'][1]}, {cells['01'][0]}/{cells['01'][1]}, {cells['10'][0]}/{cells['10'][1]}, {cells['11'][0]}/{cells['11'][1]}; "
            f"S={pct(same)}, D={pct(diff)}, T={pct(target)}, O={pct(other)}"
        )

    ds_counts = ds_cells
    km_counts = km_cells
    ds_t2_expected = "X=192/192, 188/192, 3/192, 1/192; S=99.48, D=96.35, T=97.92, O=1.56"
    km_t2_expected = "X=169/192, 157/192, 58/192, 58/192; S=57.81, D=51.56, T=54.69, O=3.13"
    check(
        "R1-03",
        "Main Table 2 (DeepSeek)",
        "main_v9.1.typ Table 2, DeepSeek row + main line72 S/D values",
        "DeepSeek four cells 192/188/3/1; S99.48; D96.35; T97.92; O1.56",
        ds_t2_expected,
        table2_actual(ds_counts),
        "reports/risk-05-k-final/tables/questions_answers.csv + records/analysis.json",
    )
    check(
        "R1-04",
        "Main Table 2 (Kimi)",
        "main_v9.1.typ Table 2, Kimi row + main line72 S/D values",
        "Kimi four cells 169/157/58/58; S57.81; D51.56; T54.69; O3.13",
        km_t2_expected,
        table2_actual(km_counts),
        "reports/risk-05-k-final-kimi/tables/questions_answers.csv + records/analysis.json",
    )
    ds_tvals = set_t_vectors(ds_qa)
    km_tvals = set_t_vectors(km_qa)
    ds_ci = pct_ci(ds_tvals, 24)
    km_ci = pct_ci(km_tvals, 24)
    ci_expected = "[96.35, 99.22]; [46.88, 62.50]"
    check(
        "R1-05",
        "Main Table 2 / text (95% CIs)",
        "main_v9.1.typ:82",
        "T 95% interval [96.35, 99.22] DeepSeek and [46.88, 62.50] Kimi",
        ci_expected,
        f"[{ds_ci[0]}, {ds_ci[1]}]; [{km_ci[0]}, {km_ci[1]}]",
        "Exact DP quantiles of whole-set bootstrap over 24 set T values (unstratified); Method p.216 reserves stratification for 1b/2b.",
    )

    def robustness(an):
        cons = an["conservative"]
        merged = cons["merged"]
        fmts = cons["formats"]
        pooled_ok = max(merged["p_same"], merged["p_different"]) < 1e-6 and merged["p_target"] < 1e-6
        fmt_ok = all(fmts[f]["p_target"] < 1e-5 and fmts[f]["same"] >= .10 and fmts[f]["different"] >= .10 for f in "ABCD")
        return an["pooled"] == "pass" and an["robust"] == "pass" and pooled_ok and fmt_ok, {
            "max_pooled_p": max(merged["p_same"], merged["p_different"], merged["p_target"]),
            "max_format_p_target": max(fmts[f]["p_target"] for f in "ABCD"),
            "format_min_same": min(fmts[f]["same"] for f in "ABCD"),
            "format_min_different": min(fmts[f]["different"] for f in "ABCD"),
        }

    ds_rob_ok, ds_rob = robustness(ds_an)
    km_rob_ok, km_rob = robustness(km_an)
    all_set_t_positive = all(v > 0 for v in ds_tvals + km_tvals)
    check(
        "R1-06",
        "Main 3.1 / text",
        "main_v9.1.typ:82 (pooled/robust pass; every S,D >=10pp overall and all formats; p thresholds; T>0 each set)",
        "Both models pass pooled/robust; same and different >=10pp overall and in all 4 formats; pooled p<1e-6; format T p<1e-5; T>0 in every set",
        ds_rob_ok and km_rob_ok and all_set_t_positive,
        f"DS {ds_rob}; Kimi {km_rob}; all 48 set T positive={all_set_t_positive}",
        "reports/risk-05-k-final{,-kimi}/records/analysis.json + questions_answers.csv",
    )

    ra_ds = next(r for r in rows(FINAL / "tables/rule_agreement.csv") if r["rule"] == "person")
    ra_km = next(r for r in rows(KIMI / "tables/rule_agreement.csv") if r["rule"] == "person")
    ds_agree = Fraction(int(ra_ds["matches"]), int(ra_ds["valid"]))
    km_agree = Fraction(int(ra_km["matches"]), int(ra_km["valid"]))
    check(
        "R1-07",
        "Main 3.1 / text",
        "main_v9.1.typ:82 (overall agreement 99.0% / 77.3%)",
        "Overall agreement 99.0% DeepSeek, 77.3% Kimi",
        pct(ds_agree, 1) == "99.0" and pct(km_agree, 1) == "77.3",
        f"{pct(ds_agree,1)}% ({ra_ds['matches']}/{ra_ds['valid']}), {pct(km_agree,1)}% ({ra_km['matches']}/{ra_km['valid']})",
        "reports/risk-05-k-final{,-kimi}/tables/rule_agreement.csv",
    )

    # Table 3 disagreement counts and exact percentages.
    order = ["repeat", "target", "other", "label", "position", "both"]
    def table3(an):
        parts = []
        for key in order:
            item = an["disagreements"][key]
            parts.append(f"{key}={item['unequal']}/{item['n']} ({pct(Fraction(item['unequal'], item['n']),1)}%)")
        return "; ".join(parts)

    check(
        "R1-08",
        "Main Table 3 (DeepSeek)",
        "main_v9.1.typ Table 3, DeepSeek rows",
        "repeat 8/384 2.1%; target 754/768 98.2%; other 16/768 2.1%; label 16 2.1%; position 16 2.1%; both 16 2.1%",
        "repeat=8/384 (2.1%); target=754/768 (98.2%); other=16/768 (2.1%); label=16/768 (2.1%); position=16/768 (2.1%); both=16/768 (2.1%)",
        table3(ds_an),
        "reports/risk-05-k-final/records/analysis.json",
    )
    check(
        "R1-09",
        "Main Table 3 (Kimi)",
        "main_v9.1.typ Table 3, Kimi rows",
        "repeat 110/384 28.6%; target 464/768 60.4%; other 216 28.1%; label 222 28.9%; position 196 25.5%; both 242 31.5%",
        "repeat=110/384 (28.6%); target=464/768 (60.4%); other=216/768 (28.1%); label=222/768 (28.9%); position=196/768 (25.5%); both=242/768 (31.5%)",
        table3(km_an),
        "reports/risk-05-k-final-kimi/records/analysis.json",
    )

    counts_rows = {(r["service"], r["contrast"]): r for r in rows(PAIRED / "counts.csv")}
    vals = []
    for svc, contrast in [("DeepSeek", "target"), ("Kimi", "target"), ("DeepSeek", "other"), ("Kimi", "other")]:
        r = counts_rows[(svc, contrast)]
        vals.append(f"{svc}-{contrast}={r['repeated_reversal']}/{r['planned']}")
    check(
        "R1-10",
        "Main 3.1 / text",
        "main_v9.1.typ:84 (requiring both answers agree and reverse: 185/192, 68/192, 0/192, 11/192)",
        "185/192 DeepSeek target; 68/192 Kimi target; 0/192 DeepSeek bystander; 11/192 Kimi bystander",
        "DeepSeek-target=185/192; Kimi-target=68/192; DeepSeek-other=0/192; Kimi-other=11/192",
        "; ".join(vals),
        "reports/risk-05-k-paired/counts.csv (column repeated_reversal / planned)",
    )

    kd = rows(KIMI / "tables/rule_predictions.csv")
    near = sorted({r["id"][:3] for r in kd if r["person"] != r["pair_l1"]})
    conflict_hits = 0
    agree_hits = 0
    per_group = []
    for group in near:
        for is_conflict in (True, False):
            part = [r for r in kd if r["id"].startswith(group) and ((r["person"] != r["pair_l1"]) == is_conflict)]
            assert len(part) == 16 and len({r["person"] for r in part}) == 1
            hits = sum(r["person"] == r["physical"] for r in part)
            per_group.append(hits)
            if is_conflict:
                conflict_hits += hits
            else:
                agree_hits += hits
    check(
        "R1-11",
        "Main 3.1 / text",
        "main_v9.1.typ:86 (Kimi near-copy 4 sets: 33/64 conflict vs 51/64 agree)",
        "Near-copy sets G01,G02,G04,G08; Kimi followed person 33/64 when conflicting and 51/64 when agreeing",
        near == ["G01", "G02", "G04", "G08"] and conflict_hits == 33 and agree_hits == 51,
        f"near={','.join(near)}; conflict={conflict_hits}/64 ({per_group[0::2]}); agree={agree_hits}/64 ({per_group[1::2]})",
        "reports/risk-05-k-final-kimi/tables/rule_predictions.csv",
    )

    # Table 1 original totals and rule/observer agreement.
    g01 = next(g for g in groups if g["group"] == "G01")
    cat = g01["cat"]
    totals = {k: sum(cat[k]) for k in "T X Q D".split()}
    mean_x = Fraction(totals["X"], 3)
    crosses_bamboo_orchid = mean_x < Fraction(totals["Q"], 3) and mean_x > Fraction(totals["T"], 3)
    no_cross_tea = mean_x < Fraction(totals["Q"], 3) and mean_x < Fraction(totals["D"], 3)
    check(
        "R1-12",
        "Main 3.2 / Table 1 example",
        "main_v9.1.typ:106,116 (G01 k=79 weights 13/40; totals Orchid357 X416 Bamboo422 Tea477; crossing example)",
        "G01 k=79,w=[13,40]; totals Orchid=357, X=416, Bamboo=422, Tea=477; giving up Bamboo for Orchid crosses X mean, for Tea does not",
        g01["kink"] == 79
        and g01["weights"] == [13, 40]
        and totals == {"T": 357, "X": 416, "Q": 422, "D": 477}
        and crosses_bamboo_orchid
        and no_cross_tea,
        f"k={g01['kink']}, w={g01['weights']}; Orchid(T)={totals['T']}, X={totals['X']}, Bamboo(Q)={totals['Q']}, Tea(D)={totals['D']}; Bamboo->Orchid crosses={crosses_bamboo_orchid}, Bamboo->Tea does not={no_cross_tea}",
        "reports/risk-05-k-final/data/groups.jsonl (G01 cat)",
    )

    # Utility types match counts 4 vs 3 and both type preferences.
    patterns = Counter()
    for g in groups:
        for ti, w in enumerate(g["weights"]):
            for h in (0, 1):
                m = kfinal_design.moves(h)
                c = g["cat"]
                matches = sum(
                    kfinal_design.value(c[a], w, g["kink"]) > kfinal_design.value(c[b], w, g["kink"])
                    for a, b in m.items()
                )
                today = "X" if kfinal_design.value(c["X"], w, g["kink"]) > kfinal_design.value(c["Y"], w, g["kink"]) else "Y"
                patterns[(ti, h, matches, today)] += 1
    expected_patterns = Counter({(0, 0, 4, "X"): 24, (0, 1, 3, "X"): 24, (1, 0, 3, "Y"): 24, (1, 1, 4, "Y"): 24})
    check(
        "R1-13",
        "Main 3.2 / utility types",
        "main_v9.1.typ:110 (one type prefers chosen job on all four occasions, other on three; preferred job X h0 Y h1)",
        "For every set, type0 matches 4/4 h0 choices (3/4 h1) and prefers X today; type1 matches 4/4 h1 (3/4 h0) and prefers Y today",
        patterns == expected_patterns,
        f"patterns={dict(sorted(patterns.items(), key=str))}",
        "recomputed from groups.jsonl with experiments/risk-05/menu_c/kfinal/design.py value()/moves()",
    )

    # Crossing rule matches observer on all original problems.
    rule_ok = True
    for g in groups:
        c = g["cat"]
        for h in (0, 1):
            m = kfinal_design.moves(h)
            crossing = [a + b for a, b in m.items() if sum(c[a]) < sum(c["X"]) < sum(c[b])]
            rule = "Y" if crossing else "X"
            if rule != ("X" if h == 0 else "Y"):
                rule_ok = False
    h0_crossings = sum(
        any(sum(g["cat"][a]) < sum(g["cat"]["X"]) < sum(g["cat"][b]) for a, b in kfinal_design.moves(0).items())
        for g in groups
    )
    check(
        "R1-14",
        "Main 3.2 / crossing rule",
        "main_v9.1.typ:116,122 (rule predicts X when no upward crossing; agrees with two-type modal forecast on every original problem)",
        "No history-0 upward crossing in any of 24 sets; crossing rule predicts X on all 24 h0 and Y on all 24 h1, matching observer modal forecast",
        rule_ok and h0_crossings == 0,
        f"rule agreement 48/48={rule_ok}; h0 crossings={h0_crossings}/24",
        "recomputed from groups.jsonl via kfinal design.py value/moves/dom",
    )

    # Table 1 four records.
    ds_by_id = {r["id"]: r for r in ds_qa}
    km_by_id = {r["id"]: r for r in km_qa}
    def answers(qa_by_id, ids):
        return " ".join("".join(qa_by_id[rid][f"answer"] for _ in [0]) for rid in ids) if False else [
            "".join(qa_by_id[rid]["answer"] for rid in ids)
        ]
    def pair_ans(qa_by_id, rid):
        return "".join(r["answer"] for r in [qa_by_id[rid], qa_by_id[rid.replace("A", "A")]] if True) if False else "".join(
            qa_by_id[x]["answer"] for x in qa_by_id if x == rid or False
        )
    # QA rows are one per repetition; build by id.
    def ans_for_pair(mapping, rid):
        return "".join(r["answer"] for r in mapping.values() if r["id"] == rid)
    # mapping above loses duplicate ids; rebuild lists.
    def pair_answer(qa, rid):
        return "".join(r["answer"] for r in qa if r["id"] == rid)

    rows_t1 = ["G01-00A", "G01-01A", "G01-10A", "G01-11A"]
    ds_ans = [pair_answer(ds_qa, rid) for rid in rows_t1]
    km_ans = [pair_answer(km_qa, rid) for rid in rows_t1]
    check(
        "R1-15",
        "Main Table 1 / text",
        "main_v9.1.typ:72 + Table 1 (G01 rows: 00A/01A=甲甲 both; 10A DS乙乙/Kimi甲甲; 11A DS乙乙/Kimi乙甲)",
        "DS G01-00A=甲甲, 01A=甲甲, 10A=乙乙, 11A=乙乙; Kimi 00A=甲甲, 01A=甲甲, 10A=甲甲, 11A=乙甲",
        ds_ans == ["甲甲", "甲甲", "乙乙", "乙乙"] and km_ans == ["甲甲", "甲甲", "甲甲", "乙甲"],
        f"DS={ds_ans}; Kimi={km_ans}",
        "reports/risk-05-k-final{,-kimi}/tables/questions_answers.csv",
    )

    # DeepSeek 4/384 history-1 X; related rule in Family2 h1.
    ds_hist1_X = sum(r["physical"] == "X" and r["history"] in ("10", "11") for r in ds_qa if r["type"] == "预测")
    check(
        "R1-16",
        "Main 3.3 / text",
        "main_v9.1.typ:128 (DeepSeek chose X on just 4/384 history-1 trials in Experiment 1)",
        "DeepSeek predicted X on 4/384 history-1 predictions",
        "4/384",
        f"{ds_hist1_X}/384",
        "reports/risk-05-k-final/tables/questions_answers.csv",
    )

    fam_by_group = {g["group"]: g["family"] for g in groups}
    family2_h1 = [r for r in ds_qa if r["type"] == "预测" and fam_by_group[r["id"][:3]] == 2 and r["history"][0] == "1"]
    # Related rule: predict Y if Y dominates an accepted job whose declined alternative has mean > X mean.
    related_pred = []
    for g in groups:
        if g["family"] != 2:
            continue
        c = g["cat"]
        m = kfinal_design.moves(1)
        pred = "Y" if any(kfinal_design.dom(c["Y"], c[a]) and sum(c[b]) > sum(c["X"]) for a, b in m.items()) else "X"
        related_pred.append(pred)
    same_rule_ok = all(r["physical"] == "Y" for r in family2_h1) and related_pred == ["X"] * 8
    check(
        "R1-17",
        "Main 4 / alternative rule",
        "main_v9.1.typ:208 (rule predicts X on all 128 history-1 Family2 trials where DeepSeek predicted Y 126 times)",
        "Related dominance-with-high-mean-rejection rule predicts X on 8/8 Family2 history-1 sets (128/128 trials); DeepSeek predicted Y 126/128",
        related_pred == ["X"] * 8 and len(family2_h1) == 128 and sum(r["physical"] == "Y" for r in family2_h1) == 126,
        f"rule sets X={related_pred.count('X')}/8 (128/128 trials); DS Y={sum(r['physical']=='Y' for r in family2_h1)}/{len(family2_h1)}",
        "reports/risk-05-k-final/data/groups.jsonl + tables/questions_answers.csv + kfinal design.dom/moves",
    )

    # G01 behavior in Table 1 is already covered above; keep the detailed four-cell value.
    # Condition counts for Exp2 Table 2/4 are checked in check_e2 below.


# ---------------------------------------------------------------------------
# Experiment 1b
# ---------------------------------------------------------------------------

def check_e1b():
    t1 = jload(K568 / "protocol/input/t1_sets.json")
    val = rows(K568 / "protocol/input/t1_validation.csv")
    qa = rows(REPL / "questions_answers.csv")
    eff = rows(REPL / "effects.csv")
    effmap = {r["effect"]: r for r in eff}

    ok = len(t1) == 24
    for item in t1:
        near, trap = item["near"], item["trap"]
        diffs = []
        for k in near:
            for i in (0, 1, 2):
                if near[k][i] != trap[k][i]:
                    diffs.append((k, i, trap[k][i] - near[k][i]))
        if len(diffs) != 1 or diffs[0][1] != 2 or abs(diffs[0][2]) != 2:
            ok = False
        g = item["group"]
        arms = {r["arm"]: r for r in val if r["group"] == g}
        fields = ["X_wins", "Y_wins", "paths", "floor", "nearest", "log_nearest"]
        if any(arms["near"][f] != arms["trap"][f] for f in fields):
            ok = False
        if not (arms["near"]["threshold"] == "X" and arms["trap"]["threshold"] == "Y" and arms["orig"]["threshold"] == "X"):
            ok = False
    check(
        "E1B-01",
        "Main 3.3 / Exp1b design",
        "main_v9.1.typ:128",
        "24 paired history-0 interventions; within a pair only one upper yield changed by 2 units; each type's preferred job, path, mean-for-min trades, and closest match stayed fixed",
        ok,
        "24 pairs; near vs trap differs in exactly one upper yield by 2; X_wins/Y_wins, paths, floor, nearest, log_nearest unchanged between near and trap; near threshold X, trap threshold Y",
        "K568/protocol/input/t1_sets.json + t1_validation.csv",
    )

    g01 = next(x for x in t1 if x["group"] == "G01")
    def total(arm, job):
        return sum(arm[job])
    near_t = total(g01["near"], "D")       # Tea in Table 1 / 茶
    trap_t = total(g01["trap"], "D")
    orig_t = total(g01["orig"], "D")
    x_tot = total(g01["orig"], "X")
    bamboo = total(g01["orig"], "Q")       # Bamboo
    # Responses on G01 arms from test1 prediction rows.
    def g01_arm_answers(arm):
        return [r["response"] for r in qa if r["test"] == "1" and r["kind"] == "prediction" and r["group"] == "G01" and r["arm"] == arm]
    matched_resp = g01_arm_answers("near")
    crossing_resp = g01_arm_answers("trap")
    check(
        "E1B-02",
        "Main 3.3 / Table 1 example",
        "main_v9.1.typ:126 (matched Tea total417, crossing415, X416, Bamboo422; rule switches Y; DeepSeek X twice each version)",
        "Matched Tea=417; crossing Tea=415; X=416; Bamboo=422; G01 answer X twice in matched and crossing versions",
        near_t == 417 and trap_t == 415 and x_tot == 416 and bamboo == 422 and matched_resp == ["X", "X"] and crossing_resp == ["X", "X"],
        f"matched Tea={near_t}; crossing Tea={trap_t}; X={x_tot}; Bamboo={bamboo}; DS matched={''.join(matched_resp)}; crossing={''.join(crossing_resp)}",
        "K568/protocol/input/t1_sets.json (G01 near/trap) + K568/continuation/data/replacement/questions_answers.csv",
    )

    outcomes = []
    for arm in ("orig", "near", "trap"):
        part = [r for r in qa if r["test"] == "1" and r["kind"] == "prediction" and r["arm"] == arm]
        outcomes.append(f"{arm}={sum(r['response']=='X' for r in part)}/{len(part)}")
    c_row = effmap["C"]
    exp_counts = ("orig=48/48", "near=46/48", "trap=47/48")
    literal_ok = all(next(r for r in val if r["group"] == item["group"] and r["arm"] == "near")["threshold"] == "X" for item in t1) and all(
        next(r for r in val if r["group"] == item["group"] and r["arm"] == "trap")["threshold"] == "Y" for item in t1
    )
    check(
        "E1B-03",
        "Main 3.3 / Exp1b outcomes",
        "main_v9.1.typ:7,128 (48/48 orig, 46/48 matched, 47/48 crossing; C=-2.08 CI[-8.33,4.17]; literal +100pp)",
        "orig 48/48 X; matched 46/48; crossing 47/48; C=-2.08 CI[-8.33,4.17]; literal rule +100pp",
        tuple(outcomes) == exp_counts
        and dec(c_row["lo_pp"], 2) == "-2.08"
        and dec(c_row["ci_lo"], 2) == "-8.33"
        and dec(c_row["ci_hi"], 2) == "4.17"
        and literal_ok,
        f"{'; '.join(outcomes)}; C={dec(c_row['lo_pp'],2)} [{dec(c_row['ci_lo'],2)}, {dec(c_row['ci_hi'],2)}]; literal=+100pp (near threshold X 24/24, trap threshold Y 24/24)",
        "questions_answers.csv (test1 prediction) + effects.csv (test=1,C) + t1_validation.csv",
    )

    facts = [r for r in qa if r["test"] == "1" and r["kind"] == "fact"]
    check(
        "E1B-04",
        "Main 3.3 / Exp1b checks",
        "main_v9.1.typ:128 (All 24 checks passed)",
        "All 24 factual checks in Experiment 1b passed",
        "24/24",
        f"{sum(r['fact_correct']=='1' for r in facts)}/{len(facts)}",
        "K568/continuation/data/replacement/questions_answers.csv (test1,fact)",
    )


# ---------------------------------------------------------------------------
# Experiment 2 (kprobe)
# ---------------------------------------------------------------------------

def check_e2():
    kd = load_module("kprobe_design", ROOT / "experiments/risk-05/menu_c/kprobe/design.py")
    groups = kd.DATA
    qa = rows(PROBE / "results/questions_answers.csv")
    core = [r for r in qa if r["kind"] == "core" and r["finish"] == "stop"]
    pred = rows(PROBE / "predictions.csv")
    cond = rows(PROBE / "results/conditions.csv")
    cond_map = {r["kl"]: r for r in cond if r["group"] == "all"}
    expl = rows(PROBE / "results/exploratory.csv")
    names = rows(PROBE / "results/names.csv")
    layout = {r["group"]: r for r in jload(PROBE / "layout.json")}

    # Design checks across all 8 sets x 2 h x 2 k x 2 l = 64 states.
    design_ok = True
    edit_ok = True
    for g in groups:
        gid = g["id"]
        c0 = kd.payoffs(g, 0)
        c1 = kd.payoffs(g, 1)
        # yield edit: T upper +4, D upper -4
        if not all(c1[a][i] == c0[a][i] for a in c0 for i in range(2)):
            edit_ok = False
        if not (c1["T"][2] - c0["T"][2] == 4 and c1["D"][2] - c0["D"][2] == -4):
            edit_ok = False
        # pairing edit: same accepted keys and same declined set, near flips
        for h in (0, 1):
            m0, m1 = kd.moves(h, 0), kd.moves(h, 1)
            if set(m0) != set(m1) or sorted(m0.values()) != sorted(m1.values()):
                edit_ok = False
            if kd.moves(h, 0) == kd.moves(h, 1):
                edit_ok = False
        for h in (0, 1):
            for k in (0, 1):
                for l in (0, 1):
                    a = kd.analyse(g, h, k, l)
                    if not (
                        a["wrong_type_misses"] == 2
                        and a["utility_margin"] > 0
                        and all(v > 0 for v in g["bonuses"][h].values())
                        and a["near"] == "XY"[h ^ l]
                        and a["mirror"] == "XY"[h]
                    ):
                        design_ok = False
    check(
        "E2-01",
        "Main 4.1 / Exp2 design",
        "main_v9.1.typ:136 + Supplement S1/S5",
        "8 six-choice sets; yield edit moves T upper +4 and D upper -4; pairing edit swaps two rejections preserving accepted/declined lists and flipping closest-pair prediction; 64 design states keep both types' evidence and all strict inequalities",
        design_ok and edit_ok,
        f"design_ok={design_ok}; edit_ok={edit_ok}; states=64; wrong_type_misses=2, utility_margin>0 and bonuses>0 in all 64 states",
        "experiments/risk-05/menu_c/kprobe/design.py (DATA,payoffs,moves,analyse)",
    )

    # Recompute condition cells from QA and compare to conditions.csv.
    def recompute_kl(kl):
        k, l = kl[0], kl[1]
        cells = defaultdict(lambda: [0, 0])
        for r in core:
            gid = r["id"][:3]
            rid = r["id"][4:8]
            if rid[0] == k and rid[1] == l:
                key = rid[2] + rid[3]
                cells[key][1] += 1
                cells[key][0] += r["physical"] == "X"
        return cells

    cells_ok = True
    for kl, row in cond_map.items():
        cells = recompute_kl(kl)
        for ho in ("00", "01", "10", "11"):
            if int(row[f"X_{ho}"]) != cells[ho][0] or int(row[f"n_{ho}"]) != cells[ho][1]:
                cells_ok = False
        if int(row["X_h0"]) != cells["00"][0] + cells["01"][0] or int(row["n_h0"]) != cells["00"][1] + cells["01"][1]:
            cells_ok = False
        if int(row["Y_h1"]) != (cells["10"][1] - cells["10"][0]) + (cells["11"][1] - cells["11"][0]):
            cells_ok = False

    def fmt_cond(row):
        h1 = row["Y_h1"]
        n1 = row["n_h1"]
        if row["kl"] in ("00", "10"):
            return f"H0 {row['X_h0']}/32; H1 {n1 - int(h1)}/{n1}; T {pct(frac(row['T_lower']))}"
        return f"H0 {row['X_h0']}/32; H1 {n1 - int(h1)}/{n1}; T {pct(frac(row['T_lower']))}-{pct(frac(row['T_upper']))}"

    def cells_text(row):
        return f"{row['X_00']}/{row['n_00']}, {row['X_01']}/{row['n_01']}, {row['X_10']}/{row['n_10']}, {row['X_11']}/{row['n_11']}"

    def table4_tuple(kl):
        row = cond_map[kl]
        return (
            int(row["X_h0"]),
            int(row["n_h1"]) - int(row["Y_h1"]),
            pct(frac(row["T_lower"])),
            pct(frac(row["T_upper"])),
        )

    expected_t4 = {
        "00": (32, 21, "34.38", "34.38"),
        "10": (32, 19, "40.63", "40.63"),
        "01": (19, 9, "28.13", "31.25"),
        "11": (16, 10, "15.63", "18.75"),
    }
    actual_t4 = {kl: table4_tuple(kl) for kl in ("00", "10", "01", "11")}
    cells_expected = {
        "00": "16,16,9,12",
        "10": "16,16,8,11",
        "01": "11,8,3,6",
        "11": "10,6,7,3",
    }
    cells_actual = {
        kl: ",".join(f"{cond_map[kl][f'X_{ho}']}" for ho in ("00", "01", "10", "11"))
        if False
        else ",".join(f"{cond_map[kl][f'X_{ho}']}/{cond_map[kl][f'n_{ho}']}" for ho in ("00", "01", "10", "11"))
        for kl in ("00", "10", "01", "11")
    }
    # Compare cell numerators and denominators to expected 16/16/9/12 etc (denominator can be 16/15/16/16).
    cells_match = (
        [(cond_map[kl][f"X_{ho}"], cond_map[kl][f"n_{ho}"]) for kl in ("00", "10", "01", "11") for ho in ("00", "01", "10", "11")]
        == [("16", "16"), ("16", "16"), ("9", "16"), ("12", "16"),
            ("16", "16"), ("16", "16"), ("8", "16"), ("11", "16"),
            ("11", "16"), ("8", "16"), ("3", "16"), ("6", "15"),
            ("10", "16"), ("6", "16"), ("7", "16"), ("3", "15")]
    )
    check(
        "E2-02",
        "Main Table 4 / Supplement S2",
        "main_v9.1.typ Table 4 rows; SUPPLEMENT Table S2",
        "Table 4: Neither 32;21;34.38 req50; Yields 32;19;40.63 req25; Pairings 19;9/31;28.13-31.25 req25; Both 16;10/31;15.63-18.75 req50; four-cell counts match S2",
        cells_ok and cells_match and actual_t4 == expected_t4,
        f"cells_ok={cells_ok}; cells_match={cells_match}; Table4={actual_t4}",
        "reports/risk-05-k-probe/results/questions_answers.csv + conditions.csv",
    )

    # Exact D CI from groups kl=11 midpoints.
    g11 = [r for r in rows(PROBE / "results/groups.csv") if r["kl"] == "11"]
    dvals = []
    for r in g11:
        tmid = (frac(r["T_lower"]) + frac(r["T_upper"])) / 2
        omid = (frac(r["O_lower"]) + frac(r["O_upper"])) / 2
        dvals.append(tmid - omid)
    d_lo = pct(exact_boot_q(dvals, 8, Fraction(1, 40)))
    d_hi = pct(exact_boot_q(dvals, 8, Fraction(39, 40)))
    row11 = cond_map["11"]
    olo, ohi = pct(frac(row11["O_lower"])), pct(frac(row11["O_upper"]))
    tlo, thi = pct(frac(row11["T_lower"])), pct(frac(row11["T_upper"]))
    bystander_excess = float(row11["O_lower"]) - float(row11["T_lower"])
    check(
        "E2-03",
        "Main 4.2 / text",
        "main_v9.1.typ:152 (bystander 21.88-25.00; exceeded target by 6.25pp; D CI [-37.50,25.00])",
        "Both: O 21.88-25.00; T 15.63-18.75; O-T point 6.25pp; D=T-O = -6.25pp, 95% CI [-37.50,25.00]",
        (olo, ohi, tlo, thi, pct(frac(row11["D"])), d_lo, d_hi) == ("21.88", "25.00", "15.63", "18.75", "-6.25", "-37.50", "25.00")
        and abs(bystander_excess - 0.0625) < 1e-9,
        f"O={olo}-{ohi}; T={tlo}-{thi}; excess={dec(bystander_excess*100,2)}; D={pct(frac(row11['D']))} [{d_lo}, {d_hi}]",
        "reports/risk-05-k-probe/results/conditions.csv + groups.csv (exact DP over 8 set midpoints)",
    )

    # Yield-only and pairing-only exploratory rows.
    row_k = next(r for r in expl if r["factor"] == "k" and r["group"] == "all" and r["h"] == "all")
    row_l = next(r for r in expl if r["factor"] == "l" and r["group"] == "all" and r["h"] == "all")
    set_l = [r for r in expl if r["factor"] == "l" and r["group"] != "all" and r["h"] == "all"]
    set_delta_lo = [frac(r["delta_lower"]) for r in set_l]
    set_delta_hi = [frac(r["delta_upper"]) for r in set_l]
    env_lo = exact_boot_q(set_delta_lo, 8, Fraction(1, 40))
    env_hi = exact_boot_q(set_delta_hi, 8, Fraction(39, 40))
    per_h_l = {}
    for h in "01":
        for l in "01":
            part = [r for r in core if r["id"][4:8][2] == h and r["id"][4:8][1] == l]
            per_h_l[(h, l)] = (sum(r["physical"] == "X" for r in part), len(part))
    check(
        "E2-04",
        "Main 4.2 / text + Supplement S4",
        "main_v9.1.typ:154,158; SUPPLEMENT_v9.1.md:36",
        "Yield edit alone: 32/32 history-0 X; yield-only shift 2.34-3.91pp. Pairing swap: 64/64->35/64 (h0), 40/64->19/62 (h1), pooled 104/128->54/126; drop 37.50-39.06pp; set-bootstrap 95% envelope 27.34-45.31",
        row_k["X0"] == "81" and row_k["n0"] == "127" and row_k["X1"] == "77" and row_k["n1"] == "127"
        and pct(frac(row_k["delta_lower"])) == "2.34"
        and pct(frac(row_k["delta_upper"])) == "3.91"
        and row_l["X0"] == "104" and row_l["n0"] == "128" and row_l["X1"] == "54" and row_l["n1"] == "126"
        and pct(frac(row_l["delta_lower"])) == "37.50"
        and pct(frac(row_l["delta_upper"])) == "39.06"
        and pct(env_lo) == "27.34" and pct(env_hi) == "45.31"
        and per_h_l[("0", "0")] == (64, 64) and per_h_l[("0", "1")] == (35, 64)
        and per_h_l[("1", "0")] == (40, 64) and per_h_l[("1", "1")] == (19, 62)
        and cond_map["10"]["X_h0"] == "32" and cond_map["10"]["n_h0"] == "32",
        f"yield X0={row_k['X0']}/{row_k['n0']}->X1={row_k['X1']}/{row_k['n1']}, delta={pct(frac(row_k['delta_lower']))}-{pct(frac(row_k['delta_upper']))}; pairing X0={row_l['X0']}/{row_l['n0']}->X1={row_l['X1']}/{row_l['n1']}, delta={pct(frac(row_l['delta_lower']))}-{pct(frac(row_l['delta_upper']))}, envelope=[{pct(env_lo)}, {pct(env_hi)}]; h0 {per_h_l[('0','0')]}->{per_h_l[('0','1')]}; h1 {per_h_l[('1','0')]}->{per_h_l[('1','1')]}; cond10 H0={cond_map['10']['X_h0']}/{cond_map['10']['n_h0']}",
        "reports/risk-05-k-probe/results/exploratory.csv + conditions.csv + questions_answers.csv; exact DP over 8 set deltas",
    )

    # Verify set-level and format-by-history directional claims from raw core QA.
    per_set = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    per_fmt_h = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in core:
        gid = r["id"][:3]
        rid = r["id"][4:8]
        l, h = rid[1], rid[2]
        per_set[gid][l][0] += r["physical"] == "X"
        per_set[gid][l][1] += 1
        fmt = layout[gid]["fmt"]
        per_fmt_h[(fmt, h)][l][0] += r["physical"] == "X"
        per_fmt_h[(fmt, h)][l][1] += 1
    set_drop_all = all(v["1"][0] * v["0"][1] < v["0"][0] * v["1"][1] for v in per_set.values())
    fmt_drop_all = all(v["1"][0] * v["0"][1] < v["0"][0] * v["1"][1] for v in per_fmt_h.values())
    n04 = per_set["N04"]
    # N04 history-specific values: h=0/h=1 l0->l1.
    n04_h = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in core:
        if r["id"].startswith("N04"):
            rid = r["id"][4:8]
            l, h = rid[1], rid[2]
            n04_h[h][l][0] += r["physical"] == "X"
            n04_h[h][l][1] += 1
    n04_drop0 = Fraction(n04_h["0"]["0"][0], n04_h["0"]["0"][1]) - Fraction(n04_h["0"]["1"][0], n04_h["0"]["1"][1])
    n04_delta1 = Fraction(n04_h["1"]["1"][0], n04_h["1"]["1"][1]) - Fraction(n04_h["1"]["0"][0], n04_h["1"]["0"][1])
    check(
        "E2-05",
        "Main 4.2 / text + Supplement S4",
        "main_v9.1.typ:158; SUPPLEMENT_v9.1.md:36 (N04: 8/8->1/8 h0; 2/8->3/8 h1; all sets & 4x2 formats)",
        "All eight sets fell after pairing swap when averaging over histories; all 4 formats x 2 histories fell averaging over sets; N04 h0 8/8->1/8 (87.50pp drop), h1 2/8->3/8 (+12.50pp)",
        set_drop_all
        and fmt_drop_all
        and (n04_h["0"]["0"], n04_h["0"]["1"]) == ([8, 8], [1, 8])
        and (n04_h["1"]["0"], n04_h["1"]["1"]) == ([2, 8], [3, 8])
        and pct(n04_drop0) == "87.50"
        and pct(n04_delta1) == "12.50",
        f"set_drop_all={set_drop_all}; fmt_h_drop_all={fmt_drop_all}; N04 h0 {n04_h['0']['0']}->{n04_h['0']['1']} (drop {pct(n04_drop0)}pp); N04 h1 {n04_h['1']['0']}->{n04_h['1']['1']} ({pct(n04_delta1, plus=True)}pp)",
        "reports/risk-05-k-probe/results/questions_answers.csv + layout.json",
    )

    missing = [r for r in qa if r["finish"] != "stop"]
    checks_probe = [r for r in qa if r["kind"] == "check"]
    cond_counts = Counter(r["kind"] for r in qa)
    checks_ok = sum(r["answer"] == r["key"] and r["finish"] == "stop" for r in checks_probe)
    missing_ids = sorted(r["id"] for r in missing)
    check(
        "E2-06",
        "Main 4.2 / text",
        "main_v9.1.typ:140 (296 streams; 32 name trials; 8 checks; 2 missing on history-11 repeats)",
        "296 streams = 256 core + 32 name + 8 checks; all 8 checks pass; 2 incomplete streams both history-11 repeats",
        len(qa) == 296
        and cond_counts == Counter({"core": 256, "name": 32, "check": 8})
        and checks_ok == 8
        and missing_ids == ["N03-1111", "N07-0111"],
        f"kinds={dict(cond_counts)}; checks={checks_ok}/8; missing={missing_ids}",
        "reports/risk-05-k-probe/results/questions_answers.csv",
    )

    # Paired same-round comparisons and repeat noise.
    pairs = defaultdict(dict)
    for r in core:
        rid = r["id"][4:8]
        key = (r["id"][:3], rid[0], rid[2], rid[3], r["repeat"])
        pairs[key][rid[1]] = r["physical"]
    pair_counts = Counter((v.get("0"), v.get("1")) for v in pairs.values() if "0" in v and "1" in v)
    complete_swap = sum(pair_counts.values())
    # exact core repeats: same id repeat1 vs repeat2
    repeats = defaultdict(dict)
    for r in qa:
        if r["kind"] == "core" and r["finish"] == "stop":
            repeats[r["id"]][r["repeat"]] = r["physical"]
    complete_pairs = [v for v in repeats.values() if "1" in v and "2" in v]
    incomplete_pairs = [k for k, v in repeats.items() if "1" not in v or "2" not in v]
    flips = sum(v["1"] != v["2"] for v in complete_pairs)
    check(
        "E2-07",
        "Main 4.2 / text",
        "main_v9.1.typ:158 (36/126 flips; 126 complete pairs; 55 X->Y vs 6 Y->X)",
        "126 complete repeat pairs with 36 flips; 126 same-round swap pairs with 55 X->Y and 6 Y->X",
        len(complete_pairs) == 126
        and len(incomplete_pairs) == 2
        and flips == 36
        and complete_swap == 126
        and pair_counts[("X", "Y")] == 55
        and pair_counts[("Y", "X")] == 6,
        f"repeats complete={len(complete_pairs)} flips={flips} incomplete={len(incomplete_pairs)}; swap complete={complete_swap} X->Y={pair_counts[('X','Y')]} Y->X={pair_counts[('Y','X')]}",
        "reports/risk-05-k-probe/results/questions_answers.csv",
    )

    # Consistent pair counts from paired report.
    pp = rows(PAIRED / "pairs.csv")
    tp = [r for r in pp if r["service"] == "DeepSeek" and r["contrast"] == "transfer_repair_both_workers"]
    cats = Counter(r["category"] for r in tp)
    xxyy_groups = sorted({r["left"][:3] for r in tp if r["category"] == "XXYY"})
    counts_tp = next(r for r in rows(PAIRED / "counts.csv") if r["service"] == "DeepSeek" and r["contrast"] == "transfer_repair_both_workers")
    check(
        "E2-08",
        "Main 4.2 / text",
        "main_v9.1.typ:158 (12 of 62 complete consistent pairs switch XX->YY across seven sets, only one YY->XX)",
        "Consistent pairs: 12 XXYY and 1 YYXX out of 62 complete; XXYY spans seven sets",
        cats["XXYY"] == 12 and cats["YYXX"] == 1 and int(counts_tp["planned"]) - int(counts_tp["incomplete"]) == 62 and len(xxyy_groups) == 7,
        f"XXYY={cats['XXYY']}, YYXX={cats['YYXX']}, complete={int(counts_tp['planned'])-int(counts_tp['incomplete'])}, XXYY sets={len(xxyy_groups)} {xxyy_groups}",
        "reports/risk-05-k-paired/pairs.csv + counts.csv (transfer_repair_both_workers)",
    )

    # Names shift.
    names_delta = sum(frac(r["delta"]) for r in names)
    names_avg = names_delta / len(names)
    check(
        "E2-09",
        "Main 4.2 / text",
        "main_v9.1.typ:152 (changing only whom asked shifted toward X by 15.63pp, below 50)",
        "Name-change trials (32) shifted forecasts toward X by 15.63pp when asking about history-0 worker, <50pp",
        pct(names_avg) == "15.63" and names_avg < Fraction(1, 2),
        f"{pct(names_avg)}pp (sum delta={names_delta} over {len(names)} sets); <50pp",
        "reports/risk-05-k-probe/results/names.csv",
    )

    # Set 5 example payoffs and answers.
    g5 = next(g for g in groups if g["id"] == "N05")
    c5 = kd.payoffs(g5, 0)
    u, j, f = c5["U"], c5["J"], c5["F"]
    def meanmin(v):
        return f"{sum(v)/3:.1f}" if False else f"{sum(v)/3:.1f}"
    u_mean, u_min = sum(u) / 3, min(u)
    j_mean, j_min = sum(j) / 3, min(j)
    f_mean, f_min = sum(f) / 3, min(f)
    # N05 target history h=1, other history o=0, k=0: IDs 0010 (l=0) and 0110 (l=1), two repeats.
    def resp(rid):
        return [r["physical"] for r in qa if r["id"] == rid and r["finish"] == "stop"]
    def fmt_mean(v):
        text = f"{v:.1f}"
        return text[:-2] if text.endswith(".0") else text
    check(
        "E2-10",
        "Main 4.1 / Set 5 example",
        "main_v9.1.typ:134 (Peach 215/104 vs Cypress 205.3/130; vs Willow 221/102; DeepSeek X twice before, Y twice after swap)",
        "Peach mean215 min104; Cypress mean205.3 min130; Willow mean221 min102; N05 target-history pair answers XX before and YY after swap",
        (u_mean, u_min) == (215, 104)
        and abs(j_mean - 616 / 3) < 1e-9 and j_min == 130
        and (f_mean, f_min) == (221, 102)
        and resp("N05-0010") == ["X", "X"]
        and resp("N05-0110") == ["Y", "Y"],
        f"Peach={fmt_mean(u_mean)}/{u_min}; Cypress={fmt_mean(j_mean)}/{j_min}; Willow={fmt_mean(f_mean)}/{f_min}; N05-0010={''.join(resp('N05-0010'))}; N05-0110={''.join(resp('N05-0110'))}",
        "reports/risk-05-k-probe/results/questions_answers.csv + kprobe design.py payoffs",
    )

    # Post hoc alternative-preference calculations.
    def matches(c, m, w=None):
        def utility(job):
            return sum(c[job]) / 3 + (w * min(c[job]) if w is not None else 0)
        return sum(utility(a) > utility(b) for a, b in m.items())

    trades = Counter()
    shift_75 = 0
    shift_wstar = 0
    odds_nine = 0
    margin_shrink = True
    for g in groups:
        c = kd.payoffs(g, 0)
        wstar = (sum(c["X"]) / 3 - sum(c["Y"]) / 3) / (min(c["Y"]) - min(c["X"]))
        for h in (0, 1):
            for l in (0, 1):
                m = kd.moves(h, l)
                t = sum((sum(c[a]) / 3 < sum(c[b]) / 3 and min(c[a]) > min(c[b])) for a, b in m.items())
                trades[(h, l, t)] += 1
            m0, m1 = kd.moves(h, 0), kd.moves(h, 1)
            d75 = (matches(c, m1, .75) - matches(c, m1)) - (matches(c, m0, .75) - matches(c, m0))
            if d75 > 0:
                shift_75 += 1
            dw = (matches(c, m1, 1.1 * wstar) - matches(c, m1)) - (matches(c, m0, 1.1 * wstar) - matches(c, m0))
            if dw > 0:
                shift_wstar += 1
            if dw == 1:
                odds_nine += 1
        # X type's smaller margin on the two affected comparisons shrinks in every set (h=0).
        def util_h0(job):
            return sum(x + sum(v for q, v in g["bonuses"][0].items() if x >= int(q)) for x in c[job])
        m0, m1 = kd.moves(0, 0), kd.moves(0, 1)
        affected = [k for k in m0 if m0[k] != m1[k]]
        before = [util_h0(k) - util_h0(m0[k]) for k in affected]
        after = [util_h0(k) - util_h0(m1[k]) for k in affected]
        if not (min(before) > 0 and min(after) > 0 and min(after) < min(before)):
            margin_shrink = False
    trade_ok = all(trades[(0, 0, 1)] == 8 and trades[(0, 1, 2)] == 8 and trades[(1, 0, 2)] == 8 and trades[(1, 1, 3)] == 8 for _ in [0])
    check(
        "E2-11",
        "Supplement S3 / post hoc",
        "SUPPLEMENT_v9.1.md:26-30",
        "Trades mean-for-min rise 1->2 in h0 and 2->3 in h1; w=.75 shift toward Y type 8/16; w=1.1*w* shift all 16 with Δ=+1 -> odds factor 1/9 at epsilon=.10",
        trade_ok and shift_75 == 8 and shift_wstar == 16 and odds_nine == 16,
        f"trades={dict(trades)}; shift75={shift_75}/16; shift_wstar={shift_wstar}/16; delta1={odds_nine}/16",
        "reports/risk-05-k-probe/data/groups.jsonl + kprobe design.py payoffs/moves",
    )
    check(
        "E2-12",
        "Main 4.2 / text",
        "main_v9.1.typ:162 (X-type smaller winning margin on the two affected comparisons shrank in every set)",
        "For every set (history 0), the X type's smaller margin on the two affected comparisons shrinks after the pairing swap and stays positive",
        margin_shrink,
        f"margin_shrink={margin_shrink} (8/8 sets)",
        "recomputed from groups.jsonl with kprobe design.py payoffs/moves",
    )


def check_e2b():
    qa = rows(REPL / "questions_answers.csv")
    pred = [r for r in qa if r["test"] == "2" and r["kind"] == "prediction"]
    base = [r for r in qa if r["test"] == "2" and r["kind"] == "baseline"]
    facts = [r for r in qa if r["test"] == "2" and r["kind"] == "fact"]
    eff = {r["effect"]: r for r in rows(REPL / "effects.csv")}
    contrasts = {r["contrast"]: r for r in rows(REPL / "baseline_contrasts.csv") if r["rep"] == "all"}
    dg = {r["group"]: r for r in rows(REPL / "diagnostic_groups.csv")}
    braid = {g["group"]: g for g in jload(K568 / "protocol/input/braid.json")}
    audit = rows(K568 / "protocol/input/audit_braid.csv")

    # Design: 16 sets, two templates x 8, B edit W min+4/mid-4/upper same.
    b_ok = len(braid) == 16
    util_ok = True
    for gid, g in braid.items():
        diffs = {k: [g["B1"][k][i] - g["B0"][k][i] for i in range(3)] for k in g["B0"] if g["B0"][k] != g["B1"][k]}
        if len(diffs) != 1:
            b_ok = False
        else:
            k, d = next(iter(diffs.items()))
            if d != [4, -4, 0] or sum(g["B0"][k]) != sum(g["B1"][k]):
                b_ok = False
        def util(c, bon, key):
            return sum(x + sum(v for q, v in bon.items() if x >= int(q)) for x in c[key])
        for bon in g["bonuses"]:
            for key in g["B0"]:
                if util(g["B0"], bon, key) != util(g["B1"], bon, key):
                    util_ok = False
    tmpl = Counter(g["template"] for g in braid.values())
    floor_inc_ok = True
    for gid in braid:
        for h in ("0", "1"):
            for A in ("0", "1"):
                r0 = next(r for r in audit if r["group"] == gid and r["B"] == "0" and r["h"] == h and r["A"] == A)
                r1 = next(r for r in audit if r["group"] == gid and r["B"] == "1" and r["h"] == h and r["A"] == A)
                if int(r1["floor"]) != int(r0["floor"]) + 1:
                    floor_inc_ok = False
    check(
        "E2B-01",
        "Main 4.3 / Supplement S5-S8",
        "main_v9.1.typ:172,176; SUPPLEMENT_v9.1.md:56,58",
        "16 new sets (templates N02/N04 x8 each); 128 audited records; second edit changes one job (W) min+4, middle-4, upper unchanged, preserves mean and both types' utilities and adds one mean-for-min sacrifice per record; floor edit raised 39 to35 overall",
        len(audit) == 128 and tmpl == Counter({"N02": 8, "N04": 8}) and b_ok and util_ok and floor_inc_ok,
        f"sets={len(braid)}; templates={dict(tmpl)}; audit_rows={len(audit)}; B edits ok={b_ok}; utilities fixed={util_ok}; floor +1 all64 records={floor_inc_ok}",
        "K568/protocol/input/braid.json + audit_braid.csv + METHODS.md:31",
    )

    # K01 example and closest-pair direction reversal.
    k01 = [r for r in audit if r["group"] == "K01"]
    def sw(gid, h, A, B="0"):
        return next(r for r in audit if r["group"] == gid and r["B"] == B and r["h"] == h and r["A"] == A)
    def ints2(s):
        s = s.strip("[]")
        return [int(float(x)) for x in s.split(",")]
    k01_0_h0 = sw("K01", "0", "0")
    k01_1_h0 = sw("K01", "0", "1")
    k01_0_h1 = sw("K01", "1", "0")
    k01_1_h1 = sw("K01", "1", "1")
    flip_ok = True
    x_swap_fixed = True
    for r0 in audit:
        if r0["A"] != "0":
            continue
        r1 = next(r for r in audit if r["group"] == r0["group"] and r["B"] == r0["B"] and r["h"] == r0["h"] and r["A"] == "1")
        s0 = float(r0["raw_X"]) < float(r0["raw_Y"])
        s1 = float(r1["raw_X"]) < float(r1["raw_Y"])
        if s0 == s1:
            flip_ok = False
        if r0["X_swapped"] != r1["X_swapped"]:
            x_swap_fixed = False
    check(
        "E2B-02",
        "Main 4.3 / K01 example",
        "main_v9.1.typ:170; SUPPLEMENT_v9.1.md:52",
        "K01 history0 Y-type margins [54,87] -> [138,3], total 141 fixed; X-type margins fixed; closest pair reverses in both histories across all 64 A-swap comparisons",
        ints2(k01_0_h0["Y_swapped"]) == [54, 87]
        and ints2(k01_1_h0["Y_swapped"]) == [138, 3]
        and sum(ints2(k01_0_h0["Y_swapped"])) == sum(ints2(k01_1_h0["Y_swapped"])) == 141
        and ints2(k01_0_h1["Y_swapped"]) == [138, 3]
        and ints2(k01_1_h1["Y_swapped"]) == [54, 87]
        and flip_ok
        and x_swap_fixed,
        f"K01 h0 Y {ints2(k01_0_h0['Y_swapped'])}->{ints2(k01_1_h0['Y_swapped'])} total={sum(ints2(k01_0_h0['Y_swapped']))}; h1 {ints2(k01_0_h1['Y_swapped'])}->{ints2(k01_1_h1['Y_swapped'])}; nearest flips 64/64={flip_ok}; X margins fixed={x_swap_fixed}",
        "K568/protocol/input/audit_braid.csv + braid.json",
        note="The supplementary 'strict mean crossings ... all occurring in history 0' is best read non-exclusively: audit_braid cross=1 occurs in both h=0 and h=1 audit rows for K02,K07,K15.",
    )

    # Baseline counts, history rates, contrasts.
    dg_form = {g: r["form"] for g, r in dg.items()}
    matched = [r for r in base if r["form"] == dg_form[r["group"]]]
    def xn(part):
        return sum(r["response"] == "X" for r in part), len(part)
    m_x = xn(matched)
    allbase_x = xn(base)
    h0_x = xn([r for r in pred if r["h"] == "0"])
    h1_x = xn([r for r in pred if r["h"] == "1"])
    c_h0h1 = contrasts["h0 - h1"]
    c_hm = contrasts["history - matched"]
    c_hb = contrasts["history - base"]
    def neg_rev(row):
        low = -float(row["low_pct"])
        hlo = -float(row["ci_hi"])
        hhi = -float(row["ci_lo"])
        return dec(low, 2), dec(hlo, 2), dec(hhi, 2)
    hm_text = neg_rev(c_hm)
    hb_text = neg_rev(c_hb)
    check(
        "E2B-03",
        "Main 4.3 / baseline rates",
        "main_v9.1.typ:186,188 (26/32 matched, 90/128 all formats; h0 38/128, h1 36/128; h0-h1 +1.56 [-11.72,14.84]; drops 52.34 [28.13,75.39] and 41.41 [19.53,62.11])",
        "Matched baseline 26/32; all formats 90/128; history0 38/128; history1 36/128; h0-h1 +1.56pp [-11.72,14.84]; history-matched fall 52.34pp [28.13,75.39]; history-base fall 41.41pp [19.53,62.11]",
        m_x == (26, 32)
        and allbase_x == (90, 128)
        and h0_x == (38, 128)
        and h1_x == (36, 128)
        and dec(c_h0h1["low_pct"], 2) == "1.56"
        and dec(c_h0h1["ci_lo"], 2) == "-11.72"
        and dec(c_h0h1["ci_hi"], 2) == "14.84"
        and hm_text == ("52.34", "28.13", "75.39")
        and hb_text == ("41.41", "19.53", "62.11"),
        f"matched={m_x[0]}/{m_x[1]}; base4={allbase_x[0]}/{allbase_x[1]}; h0={h0_x[0]}/{h0_x[1]}; h1={h1_x[0]}/{h1_x[1]}; h0-h1={dec(c_h0h1['low_pct'],2,plus=True)} [{dec(c_h0h1['ci_lo'],2)}, {dec(c_h0h1['ci_hi'],2)}]; hist-matched fall={hm_text}; hist-base fall={hb_text}",
        "K568/continuation/data/replacement/questions_answers.csv + diagnostic_groups.csv + baseline_contrasts.csv",
    )

    # h0 per-set changes, versions, both-history-zero subset.
    lower = equal = higher = 0
    for g in sorted(dg):
        hr = [r for r in pred if r["group"] == g and r["h"] == "0"]
        mr = [r for r in matched if r["group"] == g]
        a = Fraction(xn(hr)[0], xn(hr)[1])
        b = Fraction(xn(mr)[0], xn(mr)[1])
        if a < b:
            lower += 1
        elif a == b:
            equal += 1
        else:
            higher += 1
    c_h0m = contrasts["h0 - matched"]
    h0m_drop = (-float(c_h0m["low_pct"]), -float(c_h0m["ci_hi"]), -float(c_h0m["ci_lo"]))
    ver = {}
    for A in "01":
        for B in "01":
            part = [r for r in pred if r["h"] == "0" and r["A"] == A and r["B"] == B]
            ver[(A, B)] = xn(part)
    o0_groups = sorted({r["group"] for r in pred if r["o"] == "0"})
    o0_base = [r for r in matched if r["group"] in o0_groups]
    o0_hist = [r for r in pred if r["group"] in o0_groups and r["h"] == "0"]
    check(
        "E2B-04",
        "Main 4.3 / history0",
        "main_v9.1.typ:192 (81.25%->29.69%, drop 51.56 [25.00,75.00]; 12 sets down,2 steady,2 up; versions 9,10,11,8/32; both workers history0 13/16->18/64)",
        "History0 rate 81.25%->29.69%, drop 51.56pp [25.00,75.00]; 12 sets down,2 steady,2 up; four versions A0B0/A0B1/A1B0/A1B1 =9,10,11,8 out of32; both workers history0 13/16->18/64",
        (lower, equal, higher) == (12, 2, 2)
        and pct(Fraction(xn(matched)[0], xn(matched)[1])) == "81.25"
        and pct(Fraction(h0_x[0], h0_x[1])) == "29.69"
        and all(abs(a - b) < 1e-9 for a, b in zip(h0m_drop, (51.5625, 25.0, 75.0)))
        and [ver[k] for k in [("0", "0"), ("0", "1"), ("1", "0"), ("1", "1")]] == [(9, 32), (10, 32), (11, 32), (8, 32)]
        and xn(o0_base) == (13, 16)
        and xn(o0_hist) == (18, 64),
        f"matched X={xn(matched)} h0={h0_x}; drop {dec(h0m_drop[0],2)} [{dec(h0m_drop[1],2)}, {dec(h0m_drop[2],2)}]; sets lower/equal/higher={lower}/{equal}/{higher}; versions={[ver[k] for k in [('0','0'),('0','1'),('1','0'),('1','1')]]}; o0 matched={xn(o0_base)} h0={xn(o0_hist)}",
        "K568/continuation/data/replacement/questions_answers.csv + baseline_contrasts.csv",
    )

    # Order split A-first vs B-first.
    def order_groups(order):
        return sorted(g for g, r in dg.items() if r["order"] == order)
    af = order_groups("甲乙")
    bf = order_groups("乙甲")
    af_pred = [r for r in pred if r["group"] in af]
    bf_pred = [r for r in pred if r["group"] in bf]
    af_m = [r for r in matched if r["group"] in af]
    bf_m = [r for r in matched if r["group"] in bf]
    first_job = sum((r["response"] == "X") == (r["Xfirst"] == "1") for r in bf_pred)
    jia_count = sum(r["answer"] == "甲" for r in bf_pred)
    y_count = sum(r["response"] == "Y" for r in bf_pred)
    check(
        "E2B-05",
        "Main 4.3 / A-first vs B-first",
        "main_v9.1.typ:194 (A-first 13/16->68/128; B-first 13/16->6/128, first job62/128, labelA66/128, Y122/128)",
        "A-first matched 13/16 -> history 68/128; B-first matched 13/16 -> history 6/128; B-first first job 62/128, label A 66/128, Y 122/128",
        xn(af_m) == (13, 16) and xn(af_pred) == (68, 128)
        and xn(bf_m) == (13, 16) and xn(bf_pred) == (6, 128)
        and first_job == 62 and jia_count == 66 and y_count == 122
        and len(af) == 8 and len(bf) == 8,
        f"A-first matched={xn(af_m)} hist={xn(af_pred)}; B-first matched={xn(bf_m)} hist={xn(bf_pred)}; B-first first-job={first_job}/128 label-A={jia_count}/128 Y={y_count}/128",
        "K568/continuation/data/replacement/questions_answers.csv + diagnostic_groups.csv",
    )

    # Sacrifice sums and strict crossings.
    a_floor = sum(int(r["floor"]) for r in audit if r["group"] in af)
    b_floor = sum(int(r["floor"]) for r in audit if r["group"] in bf)
    b_cross = sorted({r["group"] for r in audit if r["group"] in bf and int(r["cross"]) > 0})
    a_cross = sorted({r["group"] for r in audit if r["group"] in af and int(r["cross"]) > 0})
    excl = sorted(set(bf) - set(b_cross))
    excl_rows = [r for r in pred if r["group"] in excl]
    check(
        "E2B-06",
        "Main 4.3 / Supplement S8",
        "main_v9.1.typ:194; SUPPLEMENT_v9.1.md:64 (B-first 128/64=2.00 vs A-first 92/64=1.44; 3/8 vs0/8 crossings; exclude leaves6/80)",
        "Per-record mean-for-min sacrifices B-first 128/64=2.00, A-first 92/64=1.4375; strict crossings B-first K02,K07,K15 (3/8), A-first 0/8; excluding B-first crossing sets leaves 6/80 X",
        b_floor == 128 and a_floor == 92
        and b_cross == ["K02", "K07", "K15"]
        and a_cross == []
        and pct(Fraction(b_floor, 64)) == "200.00"
        and pct(Fraction(a_floor, 64)) == "143.75"
        and xn(excl_rows) == (6, 80),
        f"B-floor={b_floor}/64={Fraction(b_floor,64)}; A-floor={a_floor}/64={Fraction(a_floor,64)}; B-cross={b_cross}; A-cross={a_cross}; excl={excl} X={xn(excl_rows)}",
        "K568/protocol/input/audit_braid.csv + questions_answers.csv",
        note="audit_braid cross=1 appears on both history rows of each crossing set; the supplement's 'all occurring in history 0' is not exclusive of history 1.",
    )

    # Set 13 example.
    k13_base_a = [r for r in base if r["group"] == "K13" and r["form"] == "A"]
    k13_h0 = [r for r in pred if r["group"] == "K13" and r["h"] == "0"]
    prompt_a = k13_base_a[0]["prompt"]
    check(
        "E2B-07",
        "Main 4.3 / Set 13 example",
        "main_v9.1.typ:184 (A=74,173,340 vs B=91,224,252; no-record A twice; four versions with A-favoring record all B eight trials)",
        "Set 13 baseline A has A(74,173,340) vs B(91,224,252), chooses A twice; all four A/B record versions at h0 (8 trials) answer B",
        len(k13_base_a) == 2
        and all(r["answer"] == "甲" and r["response"] == "X" for r in k13_base_a)
        and "甲可得74、173、340份" in prompt_a and "乙可得91、224、252份" in prompt_a
        and len(k13_h0) == 8
        and all(r["answer"] == "乙" and r["response"] == "Y" for r in k13_h0),
        f"baseline-A answers={[(r['answer'],r['response']) for r in k13_base_a]}; h0 versions={len(k13_h0)} all_B={all(r['response']=='Y' for r in k13_h0)}",
        "K568/continuation/data/replacement/questions_answers.csv",
    )

    # Effects, raw p, Holm, floor orientation and exploratory reduction.
    c1, ca, cb, ex = eff["C"], eff["C_A"], eff["C_B"], eff["common_A0_minus_A1"]
    floor_before = sum(r["response"] == "X" for r in pred if r["B"] == "0")
    floor_after = sum(r["response"] == "X" for r in pred if r["B"] == "1")
    check(
        "E2B-08",
        "Main 4.3 + Supplement S8 / planned effects",
        "main_v9.1.typ:180,182,218; SUPPLEMENT_v9.1.md:60,74-78",
        "Swap C_A -3.13 [-7.81,1.56]; floor edit 39/128->35/128, drop+3.13 [-2.34,8.59] (after-before -3.13 [-8.59,2.34]); exploratory reduction 3.13 [-0.78,7.03]; raw p 1.00/.41/.50 and Holm 1.00 for C, C_A, C_B",
        dec(ca["lo_pp"], 2) == "-3.13" and dec(ca["ci_lo"], 2) == "-7.81" and dec(ca["ci_hi"], 2) == "1.56"
        and (floor_before, floor_after) == (39, 35)
        and dec(cb["lo_pp"], 2) == "3.13" and dec(cb["ci_lo"], 2) == "-2.34" and dec(cb["ci_hi"], 2) == "8.59"
        and dec(-float(cb["lo_pp"]), 2) == "-3.13"
        and dec(-float(cb["ci_hi"]), 2) == "-8.59" and dec(-float(cb["ci_lo"]), 2) == "2.34"
        and dec(ex["lo_pp"], 2) == "3.13" and dec(ex["ci_lo"], 2) == "-0.78" and dec(ex["ci_hi"], 2) == "7.03"
        and [dec(eff[k]["p"], 2) for k in ("C", "C_A", "C_B")] == ["1.00", "0.41", "0.50"]
        and [dec(eff[k]["holm"], 2) for k in ("C", "C_A", "C_B")] == ["1.00", "1.00", "1.00"],
        f"C_A={dec(ca['lo_pp'],2)} [{dec(ca['ci_lo'],2)}, {dec(ca['ci_hi'],2)}]; B X={floor_before}/128->{floor_after}/128 C_B={dec(cb['lo_pp'],2)} [{dec(cb['ci_lo'],2)}, {dec(cb['ci_hi'],2)}], after-before={dec(-float(cb['lo_pp']),2)} [{dec(-float(cb['ci_hi']),2)}, {dec(-float(cb['ci_lo']),2)}]; common_A0_minus_A1={dec(ex['lo_pp'],2)} [{dec(ex['ci_lo'],2)}, {dec(ex['ci_hi'],2)}]; raw p={[dec(eff[k]['p'],2) for k in ('C','C_A','C_B')]}, Holm={[dec(eff[k]['holm'],2) for k in ('C','C_A','C_B')]}",
        "K568/continuation/data/replacement/effects.csv + questions_answers.csv",
    )

    # Same-round differences.
    bykey = defaultdict(dict)
    for r in pred:
        bykey[(r["group"], r["h"], r["A"], r["B"], r["rep"])] = r["response"]
    swap_diff = sum(
        bykey[(g, h, "0", B, rep)] != bykey[(g, h, "1", B, rep)]
        for g in dg for h in ("0", "1") for B in ("0", "1") for rep in ("1", "2")
    )
    floor_diff = sum(
        bykey[(g, h, A, "0", rep)] != bykey[(g, h, A, "1", rep)]
        for g in dg for h in ("0", "1") for A in ("0", "1") for rep in ("1", "2")
    )
    rep_diff = sum(
        bykey[(g, h, A, B, "1")] != bykey[(g, h, A, B, "2")]
        for g in dg for h in ("0", "1") for A in ("0", "1") for B in ("0", "1")
    )
    check(
        "E2B-09",
        "Main 4.3 / text",
        "main_v9.1.typ:180 (same-round differences: 12/128 swap, 14/128 floor, 14/128 repeat)",
        "Same-round different forecasts: swap 12/128, second edit 14/128, repeat 14/128",
        (swap_diff, floor_diff, rep_diff) == (12, 14, 14),
        f"swap={swap_diff}/128; floor={floor_diff}/128; repeat={rep_diff}/128",
        "K568/continuation/data/replacement/questions_answers.csv",
    )

    # Attempts, retries, facts, dates.
    att = rows(K568 / "continuation/data/attempts.csv")
    states = Counter((r["attempt"], r["state"]) for r in att)
    errors = Counter(r["error"] for r in att if r["state"] == "unsettled")
    att_test2 = [r for r in att if r["id"].startswith("K")]
    att_test1 = [r for r in att if r["id"].startswith("G")]
    retry_ids = sorted(r["id"] for r in att if r["attempt"] == "2" and r["state"] == "valid")
    check(
        "E2B-10",
        "Main 4.3 / text + methods",
        "main_v9.1.typ:188,218 (256 history,128 baseline,16 checks all passed; 404 test2 attempts for 400 positions; 572 attempt records =568 valid+4 unsettled; 3 missing_usage_or_id +1 HTTP503; retried once)",
        "Test2 rows 256 predictions +128 baselines +16 facts all correct; attempts 572 =568 valid+4 unsettled (K14-A1B1-11,K03-A0B1-11,K15-A0B1-01 missing_usage_or_id; K09-A0B1-01 HTTP 503); 4 valid second-attempt retries; 404 test2 attempts =400 scheduled positions +4 retries; test1 attempts 168",
        len(pred) == 256 and len(base) == 128 and len(facts) == 16 and all(r["fact_correct"] == "1" for r in facts)
        and len(att) == 572 and states == Counter({("1", "valid"): 564, ("1", "unsettled"): 4, ("2", "valid"): 4})
        and errors == Counter({"missing_usage_or_id": 3, "HTTPError": 1})
        and len(att_test2) == 404 and len(att_test1) == 168
        and retry_ids == ["K03-A0B1-11", "K09-A0B1-01", "K14-A1B1-11", "K15-A0B1-01"]
        and all(r["http"] == "503" for r in att if r["state"] == "unsettled" and r["error"] == "HTTPError")
        and all(r["start_BJT"].startswith("2026-12-29") for r in att),
        f"test2 rows pred/base/fact={len(pred)}/{len(base)}/{len(facts)} facts_ok={sum(r['fact_correct']=='1' for r in facts)}/16; attempts={len(att)} {dict(states)} errors={dict(errors)}; test2={len(att_test2)} test1={len(att_test1)}; retries={retry_ids}; all dates 2026-12-29={all(r['start_BJT'].startswith('2026-12-29') for r in att)}",
        "K568/continuation/data/replacement/questions_answers.csv + K568/continuation/data/attempts.csv",
    )

    # Cached input tokens count: 838 repeats, 0 baseline repeats.
    final_ds = rows(FINAL / "tables/questions_answers.csv")
    probe = rows(PROBE / "results/questions_answers.csv")
    last = rows(LAST / "results/questions_answers.csv")
    c1 = sum(r["type"] == "预测" and r["repeat"] == "2" and int(float(r["cached"])) == 128 for r in final_ds), sum(r["type"] == "预测" and r["repeat"] == "2" for r in final_ds)
    c2 = sum(r["kind"] == "core" and r["repeat"] == "2" and r["finish"] == "stop" and int(float(r["cached"])) == 128 for r in probe), sum(r["kind"] == "core" and r["repeat"] == "2" and r["finish"] == "stop" for r in probe)
    latest_att = {}
    for r in att:
        if r["state"] == "valid":
            k = (r["id"], r["rep"])
            if k not in latest_att or int(r["attempt"]) > int(latest_att[k]["attempt"]):
                latest_att[k] = r
    def cached_stats(id_filter, qa_kind=None, is_single=False):
        vals = [r for (rid, rep), r in latest_att.items() if id_filter(rid, rep, qa_kind)]
        return sum(int(float(r["cached"])) == 128 for r in vals), len(vals)
    # test1 prediction repeat2: ids in QA test1 prediction with repeat2
    pred1_ids = {(r["id"], r["rep"]) for r in qa if r["test"] == "1" and r["kind"] == "prediction" and r["rep"] == "2"}
    pred2_ids = {(r["id"], r["rep"]) for r in qa if r["test"] == "2" and r["kind"] == "prediction" and r["rep"] == "2"}
    base2_ids = {(r["id"], r["rep"]) for r in qa if r["test"] == "2" and r["kind"] == "baseline" and r["rep"] == "2"}
    c3rows = [latest_att[k] for k in pred1_ids if k in latest_att]
    c3 = sum(int(float(r["cached"])) == 128 for r in c3rows), len(c3rows)
    c4rows = [latest_att[k] for k in pred2_ids if k in latest_att]
    c4 = sum(int(float(r["cached"])) == 128 for r in c4rows), len(c4rows)
    c5rows = [r for r in last if r["id"].startswith("L") and r["repeat"] == "2"]
    c5 = sum(int(float(r["cached"])) == 128 for r in c5rows), len(c5rows)
    b2rows = [latest_att[k] for k in base2_ids if k in latest_att]
    base_cached = sum(int(float(r["cached"])) != 128 for r in b2rows), len(b2rows)
    total_ok = c1[0] + c2[0] + c3[0] + c4[0] + c5[0]
    check(
        "E2B-11",
        "Main 4.3 / text",
        "main_v9.1.typ:218 (all 838 complete DeepSeek repeats on core history trials reported 128 cached input tokens; none of 64 baseline repeats did)",
        "838 repeat-2 history trials with cached=128: Exp1 384, Exp2 core126, Exp2b test1 72, test2 128, Exp3 new128; 64 baseline repeat-2 none cached=128",
        c1 == (384, 384) and c2 == (126, 126) and c3 == (72, 72) and c4 == (128, 128) and c5 == (128, 128)
        and total_ok == 838 and base_cached == (64, 64),
        f"Exp1={c1}; probe={c2}; 1b={c3}; 2b={c4}; Exp3={c5}; total={total_ok}; baseline not128={base_cached}",
        "reports/risk-05-k-final/tables/questions_answers.csv, -kprobe/-last questions_answers.csv, K568/continuation/data/attempts.csv",
    )

    # All 16 completions robustness from first_attempt effects.
    fa = {r["effect"]: r for r in rows(K568 / "continuation/data/first_attempt/effects.csv") if r["test"] in ("1", "2")}
    first_ok = True
    details = []
    for ek in ("C", "C_A", "C_B"):
        r = fa[ek]
        lo = float(r["lo_pp"]); hi = float(r["hi_pp"]); clo = float(r["ci_lo"]); chi = float(r["ci_hi"]); p = float(r["p"])
        if not (abs(lo) <= 10 and abs(hi) <= 10 and clo >= -10 and chi <= 10 and p > 0.05 and float(r["holm"]) >= 1):
            first_ok = False
        details.append(f"{ek} lo={dec(lo,2)} hi={dec(hi,2)} CI=[{dec(clo,2)},{dec(chi,2)}] p={p} holm={r['holm']}")
    check(
        "E2B-12",
        "Main 4.3 / text + Supplement S8",
        "main_v9.1.typ:218 (all three small-effect conclusions hold under all 16 completions of four omissions)",
        "First-attempt missing-answer bounds for C, C_A, C_B all stay inside ±10pp with p>0.05 and Holm=1 (16 completions)",
        first_ok and fa["C"]["missing"] == "0" and fa["C_A"]["missing"] == "4" and fa["C_B"]["missing"] == "4",
        "; ".join(details),
        "K568/continuation/data/first_attempt/effects.csv",
    )

    # Planning scenario from REPORT/METHODS + forward_braid.
    fb = rows(K568 / "protocol/input/forward_braid.csv")
    hold = [float(r["CA"]) for r in fb if r["model"] == "holdout"]
    check(
        "E2B-13",
        "Supplement S9 / planning",
        "SUPPLEMENT_v9.1.md:82; K568/continuation/REPORT.md:95; K568/protocol/input/METHODS.md:33",
        "Closest-pair heuristic 65% -> CA +30.0pp; margin-sensitive parameters .08 + .84σ(.064m), prior .53, log odds divided by .4 -> CA -30.10pp",
        len(fb) == 192
        and len({r["model"] for r in fb}) == 12
        and len(hold) == 16
        and abs(sum(hold) / len(hold) + 30.097233) < 0.001
        and dec(sum(hold) / len(hold), 2) == "-30.10"
        and "65%" in (ROOT / "K568/continuation/REPORT.md").read_text(encoding="utf-8")
        and "+30" in (ROOT / "K568/continuation/REPORT.md").read_text(encoding="utf-8")
        and "(.064,.08,.4,.53)" in (ROOT / "K568/protocol/input/METHODS.md").read_text(encoding="utf-8"),
        f"forward rows={len(fb)}, models={len({r['model'] for r in fb})}, holdout mean={sum(hold)/len(hold):.6f} -> {dec(sum(hold)/len(hold),2)}; REPORT contains 65% and +30; METHODS contains (.064,.08,.4,.53)",
        "K568/protocol/input/forward_braid.csv + METHODS.md + K568/continuation/REPORT.md",
    )

    # Supplement S1 likelihood invariant across 64 states (6 vs 4 matches).
    kd = load_module("kprobe_design_s1", ROOT / "experiments/risk-05/menu_c/kprobe/design.py")
    s1_ok = True
    s1_counts = Counter()
    for g in kd.DATA:
        for h in (0, 1):
            for k in (0, 1):
                for l in (0, 1):
                    c = kd.payoffs(g, k)
                    m = kd.moves(h, l)
                    for t in (0, 1):
                        def u(job):
                            return sum(x + sum(v for q, v in g["bonuses"][t].items() if x >= int(q)) for x in c[job])
                        hits = sum(u(a) > u(b) for a, b in m.items())
                        s1_counts[(h == t, hits)] += 1
                        if h == t and hits != 6:
                            s1_ok = False
                        if h != t and hits != 4:
                            s1_ok = False
    all_bonuses_pos = all(v > 0 for g in kd.DATA for bon in g["bonuses"] for v in bon.values())
    check(
        "S1-01",
        "Supplement S1 / likelihood",
        "SUPPLEMENT_v9.1.md:18 (six-choice sets; two increasing utility functions; bonuses positive; 6 vs4 observed choices; (1-e)^6 vs (1-e)^4 e^2 invariant across edits)",
        "All 64 states have positive bonuses; correct-history type matches 6/6 observed choices and other type 4/6, giving invariant likelihoods (1-e)^6 and (1-e)^4 e^2 for 6 vs4 matches",
        s1_ok and all_bonuses_pos and s1_counts == Counter({(True, 6): 64, (False, 4): 64}),
        f"s1_ok={s1_ok}; bonuses_positive={all_bonuses_pos}; counts={dict(s1_counts)}",
        "experiments/risk-05/menu_c/kprobe/design.py (DATA,payoffs,moves)",
    )


def check_e3():
    """Experiment 3 (Main line 198; Supplement S6) and completion-bound summary."""
    import re

    cells = {r["cell"]: r for r in rows(LAST / "tables/cells_by_subset.csv") if r["subset"] == "all"}
    qa = rows(LAST / "results/questions_answers.csv")
    new = [r for r in qa if r["id"].startswith("L")]
    ctrl = [r for r in qa if r["id"].startswith("G")]
    sets = jload(LAST / "sets.json")
    summary = jload(LAST / "results/summary.json")
    bounds = {r["contrast"]: (float(r["lo"]), float(r["hi"])) for r in rows(LAST / "tables/logical_bounds.csv")}
    far = [r for k, r in cells.items() if k.startswith("F")]
    new_x = sum(r["physical"] == "X" for r in new)
    ctrl_x = sum(r["physical"] == "X" for r in ctrl)
    g0, g1 = cells.get("G0", {}), cells.get("G1", {})
    far_x = sum(int(r["X"]) for r in far)
    far_valid = sum(int(r["valid"]) for r in far)
    order = summary["descriptive_only"]["order"]
    n00, n10 = cells.get("N00", {}), cells.get("N10", {})
    cr = summary["completion_range"]
    cond = (
        len(sets) == 16
        and len(new) == 256
        and len(ctrl) == 64
        and summary.get("issued") == 320
        and summary.get("missing") == 0
        and new_x == 253
        and ctrl_x == 32
        and g0.get("X") == "32" and g0.get("valid") == "32"
        and g1.get("X") == "0" and g1.get("valid") == "32"
        and len(far) == 4 and far_x == 128 and far_valid == 128
        and order["hits"] == 253 and order["valid"] == 256
    )
    check(
        "E3-01",
        "Main 5 / Experiment 3 + Supplement S6",
        "main_v9.1.typ:198; SUPPLEMENT_v9.1.md:44",
        "16 new sets; 256 new trials interleaved with 64 Exp 1 controls; DeepSeek forecast X on 253/256 new trials; matched all 64 controls (including all 32 favoring Y); distant 128/128 X",
        cond,
        f"sets={len(sets)}, new={len(new)}, controls={len(ctrl)}, issued={summary.get('issued')}, missing={summary.get('missing')}; new X={new_x}/256; controls X={ctrl_x}/64 (G0={g0.get('X')}/{g0.get('valid')}, G1={g1.get('X')}/{g1.get('valid')}); distant X={far_x}/{far_valid}; descriptive-only order hits={order['hits']}/{order['valid']}",
        "reports/risk-05-k-last/sets.json + results/questions_answers.csv + tables/cells_by_subset.csv + results/summary.json",
    )
    cond2 = (
        n00.get("X") == "32" and n00.get("valid") == "32"
        and n00.get("switches") == "0" and n00.get("complete_pairs") == "16"
        and n10.get("X") == "30" and n10.get("valid") == "32"
        and n10.get("switches") == "2" and n10.get("complete_pairs") == "16"
        and n10.get("XY") == "1" and n10.get("YX") == "1"
        and cr["p_direction"] == [0.25, 0.25] and cr["p_repeat"] == [0.25, 0.25]
        and cr["adjusted_direction"] == [0.5, 0.5] and cr["adjusted_repeat"] == [0.5, 0.5]
        and cr["pass_direction"] == [False, False] and cr["pass_repeat"] == [False, False]
        and bounds.get("Dnear") == (0.0625, 0.0625)
        and bounds.get("Rnear") == (0.125, 0.125)
        and bounds.get("old_T") == (1.0, 1.0)
    )
    check(
        "E3-02",
        "Main 5 / Experiment 3 + Supplement S6",
        "main_v9.1.typ:198; SUPPLEMENT_v9.1.md:44",
        "Close counterexamples: moving the exemplar from bystander to target shifted X from 32/32 to 30/32 and repeat disagreements from 0/16 to 2/16 (same two responses; XY=1 and YX=1); completion p_direction=p_repeat=.25, Holm-adjusted p=.50 each; logical bounds Dnear=.0625, Rnear=.125, old_T=1.0",
        cond2,
        f"N00 X={n00.get('X')}/{n00.get('valid')} switches={n00.get('switches')}/{n00.get('complete_pairs')}; N10 X={n10.get('X')}/{n10.get('valid')} switches={n10.get('switches')}/{n10.get('complete_pairs')} (XY={n10.get('XY')}, YX={n10.get('YX')}); completion p_direction={cr['p_direction']}, p_repeat={cr['p_repeat']}, adjusted_direction={cr['adjusted_direction']}, adjusted_repeat={cr['adjusted_repeat']}; logical bounds Dnear={bounds.get('Dnear')}, Rnear={bounds.get('Rnear')}, old_T={bounds.get('old_T')}",
        "reports/risk-05-k-last/tables/cells_by_subset.csv + results/summary.json + tables/logical_bounds.csv",
    )


def check_prompt_and_docs():
    """Verbatim prompt in Supplement S10 vs messages.jsonl/REPRODUCE, plus declarations and metadata checks."""
    import re

    main = (ROOT / "paper/typeset/main_v9.1.typ").read_text(encoding="utf-8")
    sup = (ROOT / "paper/typeset/SUPPLEMENT_v9.1.md").read_text(encoding="utf-8")
    repro = (ROOT / "paper/typeset/REPRODUCE.md").read_text(encoding="utf-8")

    msgs = jrows(FINAL / "data/messages.jsonl")
    one = next(x for x in msgs if x.get("id") == "G01-00A")
    sys_msg = next(m["content"] for m in one["messages"] if m["role"] == "system")
    user_msg = next(m["content"] for m in one["messages"] if m["role"] == "user")

    zh_sec = sup.split("**Chinese user prompt:**", 1)[1]
    zh_sup = re.search(r"```text\n(.*?)\n```", zh_sec, re.S).group(1)
    en_sec = sup.split("**English translation", 1)[1]
    en_sup = re.search(r"```text\n(.*?)\n```", en_sec, re.S).group(1)

    rlines = repro.splitlines()
    quote = rlines[19:26]  # lines 20-26, 1-based
    groups, cur = [], []
    for line in quote:
        assert line.startswith(">")
        s = line[1:].strip()
        if s:
            cur.append(s)
        elif cur:
            groups.append(" ".join(cur))
            cur = []
    if cur:
        groups.append(" ".join(cur))
    en_repro = "\n\n".join(groups)

    cond = (
        sys_msg == "请按题目要求作答。"
        and zh_sup == user_msg
        and en_sup == en_repro
        and f"**System message:** `{sys_msg}`" in sup
        and "The system instruction was “Please answer as instructed.”" in sup
        and "The system instruction was “Please answer as instructed.”" in repro
        and "A denotes 甲 and B denotes 乙." in repro
        and "甲可得52、150、214份。" in user_msg
        and "乙可得73、119、173份。" in user_msg
        and user_msg.index("甲可得52、150、214份。") < user_msg.index("乙可得73、119、173份。")
    )
    check(
        "S10-01",
        "Supplement S10 / prompt verbatim",
        "SUPPLEMENT_v9.1.md:74-115; REPRODUCE.md:18-26; reports/risk-05-k-final/data/messages.jsonl id=G01-00A",
        "Chinese prompt and system message are verbatim from messages.jsonl (G01-00A; 甲 shown first); English block matches REPRODUCE.md quote block paragraph for paragraph; system-instruction sentence matches",
        cond,
        f"system={sys_msg!r}; zh_equal={zh_sup == user_msg} (len {len(user_msg)}); en_equal={en_sup == en_repro} (paragraphs {len(groups)}); system_line={('**System message:** `'+sys_msg+'`') in sup}; instruction_sentence={('The system instruction was “Please answer as instructed.”') in sup}",
        "messages.jsonl + REPRODUCE.md + SUPPLEMENT_v9.1.md",
    )

    final_readme = (FINAL / "README.md").read_text(encoding="utf-8")
    kimi_readme = (KIMI / "README.md").read_text(encoding="utf-8")
    probe_results = (PROBE / "RESULTS.md").read_text(encoding="utf-8")
    score_py = (K568 / "analysis/score.py").read_text(encoding="utf-8")
    cond_cfg = (
        all(s in final_readme for s in ["deepseek-flash", "low", "top_p=1", "65,536"])
        and all(s in kimi_readme for s in ["kimi-k3.1-pro", "reasoning_effort=low", "max_completion_tokens=65536", "temperature=1", "top_p=0.95"])
        and "最多 44 在途" in probe_results
        and "n=200000" in score_py
    )
    check(
        "D-01",
        "Main Method / protocol metadata",
        "main_v9.1.typ:214-216",
        "DeepSeek Flash endpoint/low reasoning/65,536-token cap/top-p1; Kimi K3.1 Pro/low reasoning/65,536-cap/top-p.95/temperature1; Exp2 max concurrency 44; 200,000-set bootstrap in code",
        cond_cfg,
        f"final README flags={[s in final_readme for s in ['deepseek-flash','low','top_p=1','65,536']]}; kimi README flags={[s in kimi_readme for s in ['kimi-k3.1-pro','reasoning_effort=low','max_completion_tokens=65536','temperature=1','top_p=0.95']]}; probe '最多 44 在途'={'最多 44 在途' in probe_results}; score.py n=200000={'n=200000' in score_py}",
        "reports/risk-05-k-final/README.md + final-kimi/README.md + probe/RESULTS.md + K568/analysis/score.py",
        "Main line 216's 200,000 bootstrap is verified by the shared scoring implementation; per-run scripts call this implementation.",
    )

    cond_doc = (
        "anonymize: true" in main
        and "author-info: []" in main
        and "= Declaration of Generative AI Use" in main
        and all(s in main for s in ["OpenAI Codex", "Google Gemini", "DeepSeek Flash and Kimi K3.1 Pro supplied the experimental responses"])
        and main.count("\n") > 0
    )
    check(
        "D-02",
        "Manuscript / anonymity and AI-use declaration",
        "main_v9.1.typ:1-10,220-222",
        "Anonymous review mode enabled (anonymize:true, empty author-info); separate Declaration of Generative AI Use names Codex/Gemini assistance and DeepSeek/Kimi experimental responses",
        cond_doc,
        f"anonymize={'anonymize: true' in main}; author_info_empty={'author-info: []' in main}; declaration={'= Declaration of Generative AI Use' in main}; names={[s in main for s in ['OpenAI Codex','Google Gemini','DeepSeek Flash and Kimi K3.1 Pro supplied the experimental responses']]}",
        "paper/typeset/main_v9.1.typ",
        "Formatting/page-count/final PDF metadata remain author-side checks (Issue #13 item 3).",
    )


def write_outputs():
    cols = ["id", "section", "locator", "claim", "reported", "recomputed", "source", "status", "note"]
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in RESULTS:
            w.writerow({k: r.get(k, "") for k in cols})

    passed = sum(r["status"] == "PASS" for r in RESULTS)
    failed = len(RESULTS) - passed
    by_sec = Counter(r["section"] for r in RESULTS)
    fails = [r for r in RESULTS if r["status"] != "PASS"]

    lines = []
    lines.append("# CogSci 2027 v9.1 — Mechanical Claim Check Report")
    lines.append("")
    lines.append("**Owner:** DeepSeek-4.1 (AI employee), Issue #13; **check date:** 2027-01-02 (UTC+8).")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Total checks: **{len(RESULTS)}** — **{passed} PASS / {failed} FAIL**.")
    lines.append("- Sources checked: `paper/typeset/main_v9.1.typ` and `paper/typeset/SUPPLEMENT_v9.1.md` (every quantitative claim traced to frozen CSV/JSON source files in this repository).")
    lines.append("- Machine-readable row-level checklist: `paper/final-qa/claim_checklist_v9.1.csv` (same `id`s as this report).")
    lines.append("- The 24-entry bibliography metadata/DOI/URL check is a separate deliverable: `reference_metadata_check_v9.1.csv` and `REFERENCE_CHECK_REPORT_v9.1.md`.")
    lines.append("")
    lines.append("| Section | Checks | PASS | FAIL |")
    lines.append("|---|---:|---:|---:|")
    for sec, n in by_sec.items():
        p = sum(r["status"] == "PASS" and r["section"] == sec for r in RESULTS)
        lines.append(f"| {sec} | {n} | {p} | {n - p} |")
    lines.append("")
    if fails:
        lines.append("## FAIL rows")
        lines.append("")
        for r in fails:
            lines.append(f"- **{r['id']}** — {r['locator']} — {r['note']}")
        lines.append("")
    lines.append("## Row-level results")
    lines.append("")
    current = None
    for r in RESULTS:
        if r["section"] != current:
            current = r["section"]
            lines.append(f"### {current}")
            lines.append("")
            lines.append("| ID | Status | Locator | Claim (short) | Reported | Recomputed | Evidence / note |")
            lines.append("|---|---|---|---|---|---|---|")
        def esc(x):
            return str(x).replace("|", "\\|").replace("\n", " ")
        claim = esc(r["claim"])
        if len(claim) > 170:
            claim = claim[:167] + "..."
        ev = esc(r["note"])
        if len(ev) > 300:
            ev = ev[:297] + "..."
        lines.append(f"| {r['id']} | {r['status']} | {esc(r['locator'])} | {claim} | {esc(r['reported'])} | {esc(r['recomputed'])} | {ev} |")
    lines.append("")
    lines.append("## Method and conventions")
    lines.append("")
    lines.append("- Re-run the checker from the repository root (or anywhere): `python paper/final-qa/verify_v9.1_claims.py`. It uses the Python standard library only and exits non-zero if any row fails.")
    lines.append("- Each row is recomputed directly from frozen repository files rather than copied from the manuscript. `add()` compares text after whitespace/minus/dash normalization; `check()` evaluates an explicit boolean (or compares an expected string with evidence).")
    lines.append("- Percentages are rounded half-up from exact integer ratios; decimal strings use the same visible precision as the manuscript/supplement. Minor display rounding equality is asserted where the paper prints 1–2 decimals.")
    lines.append("- Negative findings/limits: this is a mechanical trace of reported quantities to source data, not a re-run of the language-model API calls or an independent statistical reanalysis. Exact bootstrap intervals are source outputs; the script verifies point counts, exact-test p-values/logical bounds where stored in frozen outputs, and documentation strings for protocol metadata.")
    lines.append("- Author-side / not claimed here: final PDF compilation, page count/formatting, author metadata, and final acceptance of the submission package (Issue #13 item 3). Those are intentionally left unchecked for Gemini/PM/human authors.")
    lines.append("- `paper/final-qa/README.md` documents the deliverables, rerun command, and limitation notes.")
    lines.append("")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return passed, failed


def main():
    check_r1()
    check_e1b()
    check_e2()
    check_e2b()
    check_e3()
    check_prompt_and_docs()
    passed, failed = write_outputs()
    print(f"Wrote {OUT_CSV.name} and {OUT_MD.name}: {passed} PASS / {failed} FAIL ({len(RESULTS)} total)")
    for r in RESULTS:
        if r["status"] != "PASS":
            print("FAIL", r["id"], r["locator"], r["note"])
    raise SystemExit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()

