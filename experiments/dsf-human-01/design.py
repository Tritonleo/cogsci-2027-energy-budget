"""Build the fixed no-minimum English offer blocks without reading human responses."""
import hashlib
import json
import random
import runpy
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = runpy.run_path(str(HERE.parent / "proposal-v2" / "prompts.py"))
OFFERS = ("05", "08", "18", "19", "06", "07", "17", "20")
SEED = 20261216


def design():
    grid = list(product((19, 20, 21, 39, 40, 41, 59, 60, 61, 79, 80, 81), (30, 40, 60, 70)))
    rng = random.Random(SEED)
    rows = []
    for offer in OFFERS:
        index = int(offer) - 1
        amount, percent = grid[index]
        sure = "AB"[(index + index // 4) % 2]
        block = []
        for task in ("self", "predict"):
            texts = []
            TEMPLATE["frame"](texts, "wd" if task == "self" else task, offer,
                              amount, percent, sure, need=0, predict=task == "predict")
            for text in texts:
                first, code = ("gamble", "G") if text["reverse"] else ("sure", "S")
                frame = text["mode"]
                block.append(dict(id=f"W{offer}-{task}-{frame}-{code}", offer=offer,
                                  amount=amount, percent=percent, task=task, frame=frame,
                                  first=first, sure=sure, system=text["system"], prompt=text["prompt"]))
        rng.shuffle(block)
        rows.extend(block)
    return rows


def verify(rows):
    # Check against the original main task, including its letter and order assignment.
    original = {(r["item"], r["mode"], r["reverse"]): (r["system"], r["prompt"])
                for r in TEMPLATE["make"]("main") if r["group"] in ("wd", "predict")}
    assert len(rows) == len({r["id"] for r in rows}) == len({r["prompt"] for r in rows}) == 64
    assert [r["offer"] for r in rows] == [o for o in OFFERS for _ in range(8)]
    expected = set(product(("self", "predict"), ("gain", "loss"), ("sure", "gamble")))
    for offer, (amount, pct), sure in zip(("05", "06", "07", "08", "17", "18", "19", "20"),
                                         product((20, 40), (30, 40, 60, 70)), "BABAABAB", strict=True):
        block = [r for r in rows if r["offer"] == offer]
        assert {(r["task"], r["frame"], r["first"]) for r in block} == expected
        for r in block:
            assert (r["amount"], r["percent"], r["sure"]) == (amount, pct, sure)
            item = f"wd-{amount}-{pct}-0" if r["task"] == "self" else f"predict-{amount}-{pct}"
            opposite = r["first"] == "gamble"
            assert (r["system"], r["prompt"]) == original[item, r["frame"], opposite]
            prefix, one, two, _ = r["prompt"].splitlines()
            assert "There is no minimum." in prefix
            fixed, gamble = (two, one) if opposite else (one, two)
            keep = amount * pct // 100
            value = f"Keep {keep}" if r["frame"] == "gain" else f"Lose only {amount - keep}"
            assert fixed == f"{sure}) {value} of the {amount} points."
            assert gamble[0] in "AB" and gamble[0] != sure and f"{pct}% chance of losing nothing" in gamble


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Validation must be enabled")
    questions = design()
    verify(questions)
    payload = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in questions).encode("utf-8")
    target = HERE / "questions.jsonl"
    if not target.exists():
        with target.open("xb") as output:
            output.write(payload)
    if target.read_bytes() != payload:
        raise SystemExit("Existing questions.jsonl differs from the frozen design")
    print(len(questions), "verified questions, SHA-256", hashlib.sha256(payload).hexdigest())
