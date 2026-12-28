"""Derive binary term indicators locally from existing Experiment 2 records.

Usage: python3 -B term_flags.py PRIVATE_DIRECTORY NEW_CSV
The destination must be new. No original text, call identifiers or timestamps
are exported. Only stimulus codes from the public task schedule are retained.
"""
import csv
from pathlib import Path
import re
import sys

from audit import EXP, flags, read


def export(folder, target):
    output = []
    trials = read(EXP / "results/questions_answers.csv")
    for r in trials:
        if r["kind"] != "core" or r["finish"] != "stop":
            continue
        assert re.fullmatch(r"N0[1-8]-[01]{4}", r["id"])
        assert r["repeat"] in ("1", "2")
        matched = flags(folder / f"{int(r['index']):04d}.sse.gz", r["answer"])
        output.append((r["id"], r["repeat"], *map(int, matched)))
    assert len(output) == len({r[:2] for r in output}) == 254
    with target.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("id", "repeat", "mean", "dominance", "transitivity"))
        writer.writerows(sorted(output))


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 3
    export(Path(sys.argv[1]), Path(sys.argv[2]))
