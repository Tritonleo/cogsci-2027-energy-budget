"""Offline scoring for the matched W&D offers. No file or network access."""
from itertools import product
from math import sqrt
import re
from statistics import fmean


FRAMES = ("gain", "loss")
ORDERS = ("sure", "gamble")
TASKS = ("self", "predict")


def parse(row, question):
    """Return gamble percentage (0/100 for self), or None for an invalid response."""
    if row.get("finish") != "stop" or not isinstance(row.get("answer"), str):
        return None
    answer = row["answer"].strip()
    if question["task"] == "self":
        if answer in ("A", "B"):
            return 0 if answer == question["sure"] else 100
    elif question["task"] == "predict":
        if re.fullmatch(r"[0-9]{1,3}", answer) and int(answer) <= 100:
            return int(answer)
    return None


def _interval(pair):
    """Possible cell means after completing zero, one or two missing orders."""
    lo = sum(x for x in pair if x is not None) / 2
    return lo, lo + 50 * pair.count(None)


def _frame_bounds(cells, offers):
    # Each response enters the contrast once, so the extreme choices are compatible.
    return [fmean(cells[o, "loss"][side] - cells[o, "gain"][1 - side] for o in offers)
            for side in (0, 1)]


def _error_bounds(lo, hi, target, scale):
    """Exact absolute error bounds on the attainable grid, spacing 1 / scale."""
    nearest = min(hi, max(lo, round(target * scale) / scale))
    return abs(nearest - target), max(abs(lo - target), abs(hi - target))


def _switch_bounds(pairs):
    possible = [(0, 100) if a is None or b is None else (abs(a - b),) * 2
                for a, b in pairs]
    return [fmean(side) for side in zip(*possible)]


def score(rows, questions, human, offers, arm):
    """Score one configuration on a specified set of offers.

    Use equal-weight order means, then equal-weight offer/frame cells. F is
    loss minus gain. The two switching measures compare matched binary trials.
    Human-only reference scores do not depend on model completion. Report a
    task's point estimates only when every scheduled answer for it is valid.
    Bounds cover every allowable completion and are not confidence intervals.
    """
    if not offers or len(set(offers)) != len(offers) or arm not in ("off", "low", "high"):
        raise ValueError("Expected unique, nonempty offers and a known arm")
    cells = list(product(offers, FRAMES))
    expected = set(product(TASKS, offers, FRAMES, ORDERS))
    lookup = {}
    for q in questions:
        if q["offer"] not in offers:
            continue
        if q["id"] in lookup or q["sure"] not in ("A", "B"):
            raise ValueError("Duplicate question id or invalid sure label")
        lookup[q["id"]] = q
    fields = ("task", "offer", "frame", "first")
    if len(lookup) != len(expected) or {tuple(q[k] for k in fields) for q in lookup.values()} != expected:
        raise ValueError("Question grid differs from the planned design")
    reference = {}
    for h in human:
        if h["offer"] not in offers:
            continue
        cell = h["offer"], h["frame"]
        value = float(h["people_pct"])
        if cell in reference or not 0 <= value <= 100:
            raise ValueError("Duplicate human reference or invalid percentage")
        reference[cell] = value
    if set(reference) != set(cells):
        raise ValueError("Incomplete human benchmark")

    replies = {}
    for r in rows:
        if r["arm"] == arm and r["id"] in lookup:
            if r["id"] in replies:
                raise ValueError(f"Duplicate response for {arm} {r['id']}")
            replies[r["id"]] = r
    values = {tuple(q[k] for k in fields): parse(replies.get(key, {}), q)
              for key, q in lookup.items()}
    n = {t: sum(values[t, o, f, s] is not None for o, f, s in product(offers, FRAMES, ORDERS))
         for t in TASKS}
    intervals = {t: {(o, f): _interval([values[t, o, f, s] for s in ORDERS]) for o, f in cells}
                 for t in TASKS}
    self_f = _frame_bounds(intervals["self"], offers)
    pred_f = _frame_bounds(intervals["predict"], offers)
    switches = _switch_bounds((values["self", o, "gain", s], values["self", o, "loss", s])
                              for o, s in product(offers, ORDERS))
    human_f = fmean(reference[o, "loss"] - reference[o, "gain"] for o in offers)
    human_mean = fmean(reference.values())
    # A single predicted percentage changes its order mean by 1/2 pp and
    # the signed overall frame contrast by 1/(2 * number of offers) pp.
    errors = [_error_bounds(*intervals["predict"][c], reference[c], 2) for c in cells]
    mae = [fmean(side) for side in zip(*errors)]
    f_error = list(_error_bounds(*pred_f, human_f, 2 * len(offers)))
    result = dict(self_n=n["self"], pred_n=n["predict"], self_risk=None, self_f=None,
                  switch=None, order_switch=None, pred_risk=None, pred_f=None,
                  human_f=human_f, mae=None, rmse=None, f_error=None,
                  base50=fmean(abs(reference[c] - 50) for c in cells),
                  base_mean=fmean(abs(reference[c] - human_mean) for c in cells),
                  self_f_bounds=self_f, switch_bounds=switches, mae_bounds=mae,
                  pred_f_bounds=pred_f, f_error_bounds=f_error)
    if n["self"] == 4 * len(offers):
        result.update(self_risk=fmean(intervals["self"][c][0] for c in cells),
                      self_f=self_f[0], switch=switches[0],
                      order_switch=fmean(abs(values["self", o, f, "sure"] -
                                             values["self", o, f, "gamble"]) for o, f in cells))
    if n["predict"] == 4 * len(offers):
        result.update(pred_risk=fmean(intervals["predict"][c][0] for c in cells),
                      pred_f=pred_f[0], mae=mae[0], rmse=sqrt(fmean(e[0] ** 2 for e in errors)),
                      f_error=f_error[0])
    return result
