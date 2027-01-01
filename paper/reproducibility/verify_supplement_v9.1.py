"""Offline verification of SUPPLEMENT_v9.1.md section 8 against K568 inputs/tables.

Standard library only. Works both in the repository root layout
(paper/typeset/SUPPLEMENT_v9.1.md + K568/...) and in the anonymous
reproduction ZIP layout (SUPPLEMENT_v9.1.md + K568/... at the package root).
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


ACCEPTED = "USTDHW"
ORDERS = ("甲乙", "乙甲")


def find_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit).resolve()
        if not root.is_dir():
            raise SystemExit(f"root is not a directory: {root}")
        return root
    starts = [Path(__file__).resolve().parent, Path.cwd().resolve()]
    for start in starts:
        for candidate in (start, *start.parents):
            if not (candidate / "K568/protocol/input/braid.json").is_file():
                continue
            if (candidate / "SUPPLEMENT_v9.1.md").is_file() or (
                candidate / "paper/typeset/SUPPLEMENT_v9.1.md"
            ).is_file():
                return candidate
    raise SystemExit("cannot locate package/repository root; pass --root")


def fmt(value: str | float, places: int, plus: bool = False) -> str:
    quantum = Decimal(10) ** -places
    number = Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)
    text = f"{number:.{places}f}"
    if plus and number > 0:
        text = "+" + text
    return text


def norm_minus(text: str) -> str:
    return text.replace("−", "-").replace("–", "-").strip()


def parse_effect_row(lines: list[str], prefix: str) -> dict[str, str]:
    for line in lines:
        if line.startswith(prefix):
            parts = [part.strip() for part in line.strip().strip("|").split("|")]
            if len(parts) != 5:
                raise AssertionError(f"unexpected table row: {line!r}")
            ci = parts[2].strip("[]").split(",")
            if len(ci) != 2:
                raise AssertionError(f"unexpected CI cell: {parts[2]!r}")
            return {
                "label": parts[0],
                "estimate": parts[1],
                "ci_low": ci[0].strip(),
                "ci_high": ci[1].strip(),
                "p": parts[3],
                "holm": parts[4],
            }
    raise AssertionError(f"missing SUPPLEMENT table row starting with {prefix!r}")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def mean3(values: list[int]) -> float:
    return sum(values) / 3.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=None, help="package or repository root")
    args = parser.parse_args()
    root = find_root(args.root)

    supplement = root / "SUPPLEMENT_v9.1.md"
    if not supplement.is_file():
        supplement = root / "paper/typeset/SUPPLEMENT_v9.1.md"
    supplement_text = supplement.read_text(encoding="utf-8")
    supplement_lines = supplement_text.splitlines()

    # 1. Effects table in SUPPLEMENT section 8 vs replacement/effects.csv.
    effects_path = root / "K568/continuation/data/replacement/effects.csv"
    effects = read_csv(effects_path)
    specs = [
        ("1", "C", "| Exp. 1b: Crossing", "Exp. 1b Crossing (C)"),
        ("2", "C_A", "| Exp. 2b: Swap", "Exp. 2b Swap (C_A)"),
        ("2", "C_B", "| Exp. 2b: Floor", "Exp. 2b Floor (C_B)"),
    ]
    print("SUPPLEMENT section 8 effects table vs effects.csv:")
    for test, effect, prefix, label in specs:
        matches = [row for row in effects if row["test"] == test and row["effect"] == effect]
        assert len(matches) == 1, (test, effect, len(matches))
        row = matches[0]
        assert row["missing"] == "0", (label, "missing", row["missing"])
        assert Decimal(row["lo_pp"]) == Decimal(row["hi_pp"]), (
            label,
            "lo_pp != hi_pp",
            row["lo_pp"],
            row["hi_pp"],
        )
        expected = {
            "estimate": fmt(row["lo_pp"], 2, plus=True),
            "ci_low": fmt(row["ci_lo"], 2),
            "ci_high": fmt(row["ci_hi"], 2),
            "p": fmt(row["p"], 4),
            "holm": fmt(row["holm"], 2),
        }
        actual = parse_effect_row(supplement_lines, prefix)
        for key in ("estimate", "ci_low", "ci_high", "p", "holm"):
            if norm_minus(actual[key]) != norm_minus(expected[key]):
                raise AssertionError(
                    f"{label} {key}: SUPPLEMENT {actual[key]!r} != effects.csv {expected[key]!r}"
                )
        print(
            f"  {label}: {expected['estimate']} pp "
            f"[{expected['ci_low']}, {expected['ci_high']}] "
            f"raw p={expected['p']} Holm p={expected['holm']}  -> MATCH"
        )

    # 2. Display-order diagnostics from braid.json + diagnostic_groups.csv.
    braid = json.loads(
        (root / "K568/protocol/input/braid.json").read_text(encoding="utf-8")
    )
    by_group = {entry["group"]: entry for entry in braid}
    assert len(by_group) == 16, len(by_group)
    diagnostic_rows = read_csv(
        root / "K568/continuation/data/replacement/diagnostic_groups.csv"
    )
    order_by_group = {row["group"]: row["order"] for row in diagnostic_rows}
    assert len(diagnostic_rows) == 16
    assert set(order_by_group) == set(by_group)
    for order in ORDERS:
        groups = [g for g in order_by_group if order_by_group[g] == order]
        assert len(groups) == 8, (order, len(groups))

    floor_totals: dict[str, int] = defaultdict(int)
    record_counts: dict[str, int] = defaultdict(int)
    crossing_sets: set[str] = set()
    crossing_sets_history0: set[str] = set()
    crossing_sets_history1: set[str] = set()

    for group, entry in by_group.items():
        order = order_by_group[group]
        for b in ("0", "1"):
            yields = entry[f"B{b}"]
            for h in (0, 1):
                for a in (0, 1):
                    declines = entry["menus"][2 * h + a]
                    assert len(declines) == 6
                    record_counts[order] += 1
                    count = 0
                    for accepted_job, declined_job in zip(ACCEPTED, declines):
                        chosen = yields[accepted_job]
                        rejected = yields[declined_job]
                        if mean3(chosen) < mean3(rejected) and min(chosen) > min(rejected):
                            count += 1
                        mean_x = mean3(yields["X"])
                        if mean3(chosen) < mean_x < mean3(rejected):
                            crossing_sets.add(group)
                            if h == 0:
                                crossing_sets_history0.add(group)
                            else:
                                crossing_sets_history1.add(group)
                    floor_totals[order] += count

    core_x = {row["group"]: int(row["core_x"]) for row in diagnostic_rows}

    # Expected rounding from SUPPLEMENT section 8.
    assert record_counts == {"甲乙": 64, "乙甲": 64}, dict(record_counts)
    assert floor_totals == {"甲乙": 92, "乙甲": 128}, dict(floor_totals)
    assert fmt(Decimal(floor_totals["乙甲"]) / 64, 2) == "2.00"
    assert fmt(Decimal(floor_totals["甲乙"]) / 64, 4) == "1.4375"
    assert fmt(Decimal(floor_totals["甲乙"]) / 64, 2) == "1.44"

    assert crossing_sets == {"K02", "K07", "K15"}, sorted(crossing_sets)
    assert crossing_sets_history0 == crossing_sets
    assert crossing_sets_history1 == crossing_sets
    assert all(order_by_group[g] == "乙甲" for g in crossing_sets)
    assert not any(order_by_group[g] == "甲乙" for g in crossing_sets)

    groups_a = [g for g in order_by_group if order_by_group[g] == "甲乙"]
    groups_b = [g for g in order_by_group if order_by_group[g] == "乙甲"]
    a_x = sum(core_x[g] for g in groups_a)
    b_x = sum(core_x[g] for g in groups_b)
    remaining_b = [g for g in groups_b if g not in crossing_sets]
    remaining_x = sum(core_x[g] for g in remaining_b)
    assert (a_x, len(groups_a) * 16) == (68, 128), (a_x, len(groups_a) * 16)
    assert (remaining_x, len(remaining_b) * 16) == (6, 80), (
        remaining_x,
        len(remaining_b) * 16,
    )
    assert (b_x, len(groups_b) * 16) == (6, 128), (b_x, len(groups_b) * 16)

    print("SUPPLEMENT section 8 display-order diagnostics vs braid.json + diagnostic_groups.csv:")
    print(
        f"  B-first (乙甲): {floor_totals['乙甲']}/{record_counts['乙甲']} = "
        f"{fmt(Decimal(floor_totals['乙甲']) / 64, 2)} sacrifices/record; "
        f"{len(crossing_sets)}/{len(groups_b)} crossing sets "
        f"{sorted(crossing_sets)} (each present in history 0); "
        f"excluding them: {remaining_x}/{len(remaining_b) * 16} X forecasts -> MATCH"
    )
    print(
        f"  A-first (甲乙): {floor_totals['甲乙']}/{record_counts['甲乙']} = "
        f"{fmt(Decimal(floor_totals['甲乙']) / 64, 4)} "
        f"({fmt(Decimal(floor_totals['甲乙']) / 64, 2)}) sacrifices/record; "
        f"0/{len(groups_a)} crossing sets; "
        f"{a_x}/{len(groups_a) * 16} X forecasts -> MATCH"
    )

    # 3. Make sure the expected strings are actually written in SUPPLEMENT section 8.
    normalized = " ".join(supplement_text.split())
    for required in (
        "128/64 = **2.00**",
        "**3/8**",
        "`K02`, `K07`, `K15`",
        "**6/80**",
        "92/64 = **1.4375** (1.44)",
        "**0/8**",
        "**68/128**",
    ):
        assert required in normalized, f"missing SUPPLEMENT text: {required!r}"

    print("OK: SUPPLEMENT_v9.1.md section 8 matches K568 tables and braid inputs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
