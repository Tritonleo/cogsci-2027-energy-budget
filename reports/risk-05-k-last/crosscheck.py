"""Retrospective comparison across studies. Never used to decide either test."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from audit_last import read, save

BASE = Path(__file__).resolve().parent
REPORTS = BASE.parent
spec = spec_from_file_location("parse", REPORTS / "risk-05-k-stability/audit.py")
parser = module_from_spec(spec)
spec.loader.exec_module(parser)


def compare():
    old = {
        (r["id"], r["repeat"]): r
        for r in read(REPORTS / "risk-05-k-final/tables/questions_answers.csv")
    }
    last = read(BASE / "results/questions_answers.csv")
    probe = [
        r
        for r in read(REPORTS / "risk-05-k-probe/results/questions_answers.csv")
        if r["kind"] == "core"
    ]
    assert sum(int(r["output"]) > 16384 for r in last) == 1
    assert len(probe) == 256
    out = []
    for version, rows in [
        ("original", [r for r in old.values() if r["repeat"] in ("1", "2")]),
        ("transfer", probe),
        ("final", last),
    ]:
        for row in rows:
            c, x, y, worker, m, _ = parser.question(row["question"])
            uid = row["id"]

            def dom(a, b):
                return c[a] != c[b] and all(
                    u >= v for u, v in zip(c[a], c[b], strict=True)
                )

            def mean(a):
                return sum(c[a])  # Tripled mean.

            def pred(condition):
                return "Y" if condition else "X"

            h = parser.cues(c, x, y, m)["h"]
            ref = "XY"[h]
            cross = pred(any(mean(i) < mean(x) < mean(j) for i, j in m.items()))
            local = pred(any(mean(i) < mean(x) and dom(j, x) for i, j in m.items()))
            mirror = pred(any(dom(y, i) and mean(x) < mean(j) for i, j in m.items()))
            answer = row["physical"]
            assert answer == {x: "X", y: "Y", "": ""}[row["answer"]]
            if version == "final" and uid.startswith("G"):
                prev = old[uid, row["repeat"]]
                assert all(
                    row[k] == prev[k]
                    for k in ["system", "question", "answer", "physical"]
                )
            out.append(
                dict(
                    study=version,
                    subset="controls"
                    if version == "final" and uid.startswith("G")
                    else "main",
                    id=uid,
                    repeat=row["repeat"],
                    reference=ref,
                    crossing=cross,
                    local=local,
                    mirror=mirror,
                    always_X="X",
                    observed=answer,
                )
            )
    counts = []
    for study, subset in [
        ("original", "main"),
        ("transfer", "main"),
        ("final", "main"),
        ("final", "controls"),
        ("final", "both"),
    ]:
        z = [
            r
            for r in out
            if r["study"] == study and (r["subset"] == subset or subset == "both")
        ]
        seen = [r for r in z if r["observed"]]
        for rule in ["reference", "crossing", "local", "mirror", "always_X"]:
            conflict = [r for r in seen if r[rule] != r["reference"]]
            counts.append(
                dict(
                    study=study,
                    subset=subset,
                    rule=rule,
                    planned=len(z),
                    valid=len(seen),
                    matches=sum(r[rule] == r["observed"] for r in seen),
                    distinct_predictions=sum(r[rule] != r["reference"] for r in z),
                    valid_conflicts=len(conflict),
                    reference_on_conflict=sum(
                        r["reference"] == r["observed"] for r in conflict
                    ),
                )
            )
    by = {(r["study"], r["subset"], r["rule"]): r for r in counts}
    assert all(
        by["final", "both", k]["distinct_predictions"] == 0
        for k in ["crossing", "local"]
    )
    assert by["final", "both", "crossing"]["matches"] == 317
    assert by["transfer", "main", "crossing"]["valid_conflicts"] == 64
    assert by["transfer", "main", "crossing"]["reference_on_conflict"] == 48
    pairs = read(BASE / "tables/pairs.csv")
    assert Counter(r["pair"] for r in pairs if r["id"].startswith("L")) == {
        "XX": 125,
        "XY": 2,
        "YX": 1,
    }
    contrast = [r for r in pairs if r["cell"] in ("N10", "N11")]
    assert len(contrast) == 32 and sum(q["pair"].count("X") for q in contrast) == 61
    for r in pairs:
        if r["cell"] in ("N10", "N01"):
            assert r["pair"].count("Y") == int(r["pair"][0] != r["pair"][1])
    save(BASE / "tables", "exploratory_rows.csv", out)
    save(BASE / "tables", "exploratory_rules.csv", counts)
    print(
        "Rechecked",
        len(out),
        "positions. All final predictions of both crossing rules coincide with the conditional benchmark.",
    )


if __name__ == "__main__":
    compare()
