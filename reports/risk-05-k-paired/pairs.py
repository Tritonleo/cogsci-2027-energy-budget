"""Exploratory paired summaries. Only reads public responses. No API access."""
from pathlib import Path
from itertools import product
from collections import Counter
import csv

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parent
contrasts = {"target": [("00", "10"), ("01", "11")],
             "other": [("00", "01"), ("10", "11")],
             "exchange": [("01", "10")], "both": [("00", "11")]}
summary, details = [], []


def save(name, rows):
    with (HERE / name).open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read(path, include):
    with path.open(encoding="utf-8-sig") as f:
        rr = [r for r in csv.DictReader(f) if include(r)]
    d = {(r["id"], r["repeat"]): r for r in rr}
    assert len(rr) == len(d)
    return d


def compare(data, service, kind, keys):
    counts = Counter()
    for left, right in keys:
        a, b, c, d = [data[k, i] for k in (left, right) for i in ("1", "2")]
        for t, u in [(a, b), (c, d)]:
            assert (t["system"], t["question"]) == (u["system"], u["question"])
        assert a["question"].split("今天有两项工作可选。")[-1] == c["question"].split("今天有两项工作可选。")[-1]
        code = "".join(t["physical"] or "?" for t in [a, b, c, d])
        if "?" in code:
            cls = "incomplete"
        elif code[0] != code[1] or code[2] != code[3]:
            cls = "within_change"
        elif code[0] == code[2]:
            cls = "same"
        else:
            cls = code
        counts[cls] += 1
        details.append(dict(service=service,contrast=kind,left=left,right=right,
                            left_first=a["answer"],left_repeat=b["answer"],
                            right_first=c["answer"],right_repeat=d["answer"],
                            jobs=code,category=cls))
    row = dict(service=service, contrast=kind, planned=sum(counts.values()),
               repeated_reversal=counts["XXYY"] + counts["YYXX"])
    row.update({k: counts[k] for k in ["XXYY","YYXX","same","within_change","incomplete"]})
    summary.append(row)
    print(service, kind, counts)


for folder, service in [("final","DeepSeek"), ("final-kimi","Kimi")]:
    data = read(REPORTS / ("risk-05-k-" + folder) / "tables/questions_answers.csv",
                lambda r: r["repeat"] in ("1","2"))
    assert len(data) == 768
    for key, changes in contrasts.items():
        compare(data, service, key, [(f"G{g:02d}-{a}{f}",f"G{g:02d}-{b}{f}")
                                     for g, f, (a,b) in product(range(1,25), "ABCD", changes)])

probe = read(REPORTS / "risk-05-k-probe/results/questions_answers.csv",
             lambda r: r["kind"] == "core")
assert len(probe) == 256
for cue in ["00","10","01","11"]:
    compare(probe, "DeepSeek", "transfer_exchange_" + cue,
            [(f"N{g:02d}-{cue}01",f"N{g:02d}-{cue}10") for g in range(1,9)])
compare(probe, "DeepSeek", "transfer_repair_both_workers",
        [(f"N{g:02d}-{k}0{h}{o}",f"N{g:02d}-{k}1{h}{o}")
         for g,k,h,o in product(range(1,9), "01","01","01")])
save("counts.csv", summary)
save("pairs.csv", details)
