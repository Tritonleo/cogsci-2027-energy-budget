"""Export only the named public research tables and offline programs to a fresh ZIP file."""

import re
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]


def clean(text):
    for k, v in [
        ("risk-05-k-final-kimi", "kimi"),
        ("risk-05-k-final", "deepseek"),
        ("risk-05-k-rebuttal", "diagnostics"),
        ("risk-05-k-trace-audit", "terms"),
        ("risk-05-k-probe", "probe"),
        ("risk-05-k-stability", "stability"),
        ("risk-05-k-last", "attribution"),
        ("experiments/risk-05/menu_c/klast", "offline/data/new/last"),
        ("the published 32fff3c tables", "the included response tables"),
        ("experiments/risk-05/menu_c/kprobe", "offline/data/new/probe"),
        ("kprobe/design.py", "probe/design.py"),
    ]:
        text = text.replace(k, v)
    return text


def export(dst):
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)

        def copy(src, name=None, edit=False):
            target = work / (name or clean(src))
            target.parent.mkdir(exist_ok=True, parents=True)
            raw = (ROOT / src).read_bytes()
            target.write_bytes(clean(raw.decode()).encode() if edit else raw)

        for folder in ["risk-05-k-final", "risk-05-k-final-kimi"]:
            for file in ["questions_answers.csv", "rule_predictions.csv"]:
                copy(f"reports/{folder}/tables/{file}")
        copy("reports/risk-05-k-final/data/groups.jsonl")
        copy("paper/typeset/REPRODUCE.md", "README.md", True)
        copy("paper/typeset/SUPPLEMENT.md", "SUPPLEMENT.md", True)
        copy("paper/typeset/replay.py", edit=True)
        copy("paper/typeset/evidence.py", edit=True)
        copy("paper/typeset/revision_checks.py", edit=True)
        copy("reports/risk-05-k-trace-audit/terms.csv")
        copy("reports/risk-05-k-stability/audit.py", edit=True)
        for f in [
            "audit.py",
            "audit.json",
            "conflicts.csv",
            "effects.csv",
            "likelihood.csv",
            "subsets.csv",
            "threshold.csv",
            "groups.csv",
        ]:
            copy("reports/risk-05-k-rebuttal/" + f, edit=f.endswith(".py"))
        for f in [
            "design.py",
            "groups.json",
            "validate.py",
            "replay_probe.py",
            "bounds.py",
            "score.py",
            "simulate.py",
            "compare_previous.py",
        ]:
            copy("experiments/risk-05/menu_c/kprobe/" + f, edit=f.endswith(".py"))
        for f in [
            "METHODS.md",
            "checks.csv",
            "layout.json",
            "predictions.csv",
            "previous_mirror.csv",
            "questions.jsonl",
            "questions.md",
            "schedule.csv",
            "simulation.csv",
        ]:
            copy("reports/risk-05-k-probe/" + f)
        for f in [
            "answers.csv",
            "closure.json",
            "observed.json",
            "bounds.csv",
            "exploratory.csv",
            "questions_answers.csv",
            "costs.csv",
            "conditions.csv",
            "groups.csv",
            "names.csv",
            "conflicts.csv",
            "repeats.csv",
        ]:
            copy("reports/risk-05-k-probe/results/" + f)
        copy("reports/risk-05-k-final/data/messages.jsonl")
        copy("reports/risk-05-k-stability/offline_only.csv")
        for f in [
            "score_last.py",
            "simulate_last.py",
            "validate.py",
            "materials.py",
            "payoffs.py",
        ]:
            copy("experiments/risk-05/menu_c/klast/" + f, edit=True)
        for f in [
            "METHODS.md",
            "questions.jsonl",
            "questions.md",
            "predictions.csv",
            "schedule.csv",
            "cells.csv",
            "distances.csv",
            "checks.csv",
            "layout.json",
            "anchor_audit.csv",
            "draft_check.csv",
            "sets.json",
            "simulation.csv",
            "audit_last.py",
            "crosscheck.py",
        ]:
            copy("reports/risk-05-k-last/" + f, edit=f.endswith(".py"))
        for f in ["answers.csv", "questions_answers.csv", "summary.json"]:
            copy("reports/risk-05-k-last/results/" + f)
        for f in [
            "pairs",
            "cells_by_subset",
            "logical_bounds",
            "costs",
            "rule_counts",
            "completions",
            "exploratory_rows",
            "exploratory_rules",
        ]:
            path = "reports/risk-05-k-last/tables/" + f + ".csv"
            if f != "completions" or (ROOT / path).exists():
                copy(path)
        with ZipFile(dst, "x") as z:
            for f in sorted(work.rglob("*")):
                if not f.is_file():
                    continue
                data = f.read_bytes()
                name = f.relative_to(work).as_posix()
                assert not re.search(
                    r"(?i)(github\.com|rp05-|risk-05|/workspace/|/home/|raw_sha|sk-[\w.-]{20,}|chatcmpl-|Bearer\s+\S{12,}|[\w.-]+@[a-z0-9.-]+\.[a-z]{2,})",
                    name + data.decode(),
                )
                entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                entry.compress_type = ZIP_DEFLATED
                z.writestr(entry, data)


if __name__ == "__main__":
    assert len(sys.argv) == 2 and __debug__
    export(Path(sys.argv[1]))
