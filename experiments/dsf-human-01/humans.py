"""Rebuild the aggregate no-minimum W&D benchmark from an external OSF CSV.

Usage: python -B humans.py path/to/Wyszynski_Diederich_2021_DATA.csv
Only aggregate counts, rates and participant bootstrap intervals are written.
"""
import argparse
import csv
import hashlib
import io
import itertools
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import fmean, quantiles

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "proposal-v2" / "wd_cells.csv"
SHA256 = "c954eb04021afd6bf5ea83f831ae8f9036b0470addc1531938582f577a86f016"
AMOUNTS = (19, 20, 21, 39, 40, 41, 59, 60, 61, 79, 80, 81)
OFFERS = {f"{i:02}": x for i, x in enumerate(itertools.product(AMOUNTS, (30, 40, 60, 70)), 1)}
SETS = {
    "full48": tuple(OFFERS),
    "pilot8": ("05", "06", "07", "08", "17", "18", "19", "20"),
    "pilot4": ("05", "08", "18", "19"),
}
FRAMES = ("gain", "loss")
FIELDS = ("offer", "amount", "percent", "frame", "risk", "valid", "n_people",
          "people_pct", "one_risk", "one_valid", "three_risk", "three_valid")
SEED, REPS = 20261216, 10000


def read_and_check(source):
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("OSF DATA file SHA-256 mismatch")
    cells = defaultdict(dict)
    people = set()
    for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig")), delimiter=";"):
        if row["Catchtrial?"] != "0" or row["Response"] == "9999":
            continue
        if row["Response"] not in ("0", "1"):
            raise ValueError("Unexpected response")
        key = (abs(int(row["Amount"])), int(row["Probability"]),
               {"1": 0, "2": 2800, "3": 3600}[row["Need"]],
               {"1": "gain", "0": "loss"}[row["Frame"]], int(row["TP"]))
        subject = row["Subject"]
        if subject in cells[key]:
            raise ValueError("Duplicate participant within a time-specific cell")
        cells[key][subject] = int(row["Response"])
        if key[2] == 0:
            people.add(subject)
    reference = {}
    with REFERENCE.open(encoding="utf-8-sig", newline="") as stream:
        for r in csv.DictReader(stream):
            key = (int(r["amount"]), int(r["percent"]), int(r["threshold"]),
                   r["frame"], int(r["seconds"]))
            if key in reference:
                raise ValueError("Duplicate reference cell")
            reference[key] = (int(r["risk_count"]), int(r["valid_count"]))
    observed = {k: (sum(v.values()), len(v)) for k, v in cells.items()}
    if len(reference) != 576 or observed != reference:
        raise ValueError("OSF counts disagree with proposal-v2/wd_cells.csv")
    if len(people) != 27 or sum(len(v) for k, v in cells.items() if k[2] == 0) != 5098:
        raise ValueError("Unexpected participant or valid trial count")
    return cells, sorted(people)


def aggregate(cells, people):
    rows, scores = {}, {}
    for offer, (amount, percent) in OFFERS.items():
        for frame in FRAMES:
            one, three = (cells[amount, percent, 0, frame, s] for s in (1, 3))
            # Each participant contributes once per offer and frame, even if one
            # time limit is missing. No valid response means exclusion here only.
            values = []
            for person in people:
                choices = [d[person] for d in (one, three) if person in d]
                values.append(100 * fmean(choices) if choices else None)
            present = [v for v in values if v is not None]
            scores[offer, frame] = values
            rows[offer, frame] = dict(
                offer=offer, amount=amount, percent=percent, frame=frame,
                risk=sum(one.values()) + sum(three.values()), valid=len(one) + len(three),
                n_people=len(present), people_pct=fmean(present),
                one_risk=sum(one.values()), one_valid=len(one),
                three_risk=sum(three.values()), three_valid=len(three),
            )
    return rows, scores


def bootstrap(scores, n):
    """Resample people jointly across all offers, frames and time limits."""
    rng = random.Random(SEED)
    draws = {name: [] for name in SETS}
    for _ in range(REPS):
        sample = [rng.randrange(n) for _ in range(n)]
        rates = {key: fmean(values[i] for i in sample if values[i] is not None)
                 for key, values in scores.items()}
        diffs = {o: rates[o, "loss"] - rates[o, "gain"] for o in OFFERS}
        for name, offers in SETS.items():
            draws[name].append(fmean(diffs[o] for o in offers))
    intervals = {}
    for name, values in draws.items():
        q = quantiles(values, n=40, method="inclusive")
        intervals[name] = [round(q[0], 8), round(q[-1], 8)]
    return intervals


def summarize(rows, offers, ci):
    result = dict(offers=offers, n_offers=len(offers), ci95_pp=ci)
    for frame in FRAMES:
        part = [rows[o, frame] for o in offers]
        result[frame] = dict(
            risk=sum(r["risk"] for r in part), valid=sum(r["valid"] for r in part),
            n_people_min=min(r["n_people"] for r in part),
            n_people_max=max(r["n_people"] for r in part),
            people_pct=round(fmean(r["people_pct"] for r in part), 8),
        )
    for field, metric in (("loss_minus_gain_pp", lambda r: r["people_pct"]),
                          ("pooled_within_offer_pp", lambda r: 100 * r["risk"] / r["valid"])):
        result[field] = round(fmean(metric(rows[o, "loss"]) - metric(rows[o, "gain"])
                                   for o in offers), 8)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="External Wyszynski_Diederich_2021_DATA.csv")
    cells, people = read_and_check(parser.parse_args().source)
    rows, scores = aggregate(cells, people)
    intervals = bootstrap(scores, len(people))
    meta = dict(
        source="https://osf.io/37myc/", sha256=SHA256, participants=len(people),
        matched_reference_cells=len(cells), threshold=0, valid=5098,
        offer_numbering="1-based by increasing amount, then increasing no-loss probability",
        denominators={
            "risk": "Valid gamble choices (Response=1).",
            "valid": "Valid trials, excluding catch trials and Response=9999. Each person has up to two trials per offer and frame (1 s, 3 s).",
            "n_people": "Participants with at least one valid trial for the offer and frame.",
            "people_pct": "Mean of per-person gamble percentages over available time limits within each offer and frame. Offers are weighted equally in summaries.",
            "loss_minus_gain_pp": "Equal-offer mean of loss minus gain people_pct, in percentage points.",
            "pooled_within_offer_pp": "Equal-offer mean of loss minus gain after pooling trials within each offer and frame, in percentage points.",
        },
        bootstrap=dict(seed=SEED, draws=REPS, unit="participant",
                       method="95% percentile interval for loss_minus_gain_pp. Resample 27 whole participants with replacement, keeping offers fixed."),
    )
    for name, offers in SETS.items():
        meta[name] = summarize(rows, offers, intervals[name])
    if round(meta["full48"]["loss_minus_gain_pp"], 4) != 10.8025:
        raise ValueError("Participant-weighted benchmark differs from pilot-v2-02")
    with (HERE / "human.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for offer in SETS["pilot8"]:
            for frame in FRAMES:
                row = rows[offer, frame]
                writer.writerow({**row, "people_pct": f"{row['people_pct']:.8f}"})
    (HERE / "human_meta.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
    print({name: meta[name]["loss_minus_gain_pp"] for name in SETS})


if __name__ == "__main__":
    main()
