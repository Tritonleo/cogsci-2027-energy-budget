"""Prospective scoring on final responses only. No collection code."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[4] / "reports/risk-05-k-probe"


def read(p):
    with Path(p).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def criteria(x, reverse):
    # x: samples, group, k, l, h, o, repetition. reverse: samples, group, h (original), repetition.
    # 1 denotes physical X and 0 denotes Y. Reuse opposite histories only for the paired final-name contrast.
    delta = x[:, :, :, :, 0].sum(axis=(4, 5)) - x[:, :, :, :, 1].sum(axis=(4, 5))
    T = delta.sum(axis=1) / 32
    z = x[:, :, 1, 1]
    S = z[:, :, 0, 0].mean(axis=(1, 2)) - z[:, :, 1, 1].mean(axis=(1, 2))
    D = z[:, :, 0, 1].mean(axis=(1, 2)) - z[:, :, 1, 0].mean(axis=(1, 2))
    assert np.all((S + D) / 2 == T[:, 1, 1])
    hits0 = z[:, :, 0].sum(axis=(1, 2, 3))
    hits1 = 32 - z[:, :, 1].sum(axis=(1, 2, 3))
    repeats = (z[..., 0] == z[..., 1]).sum(axis=(1, 2, 3))
    positive = (delta[:, :, 1, 1] > 0).sum(axis=1)
    switch = (
        z[:, :, 0, 1].sum(axis=2)
        + reverse[:, :, 1].sum(axis=2)
        - z[:, :, 1, 0].sum(axis=2)
        - reverse[:, :, 0].sum(axis=2)
    )
    names = switch.sum(axis=1) / 32
    positive_names = (switch > 0).sum(axis=1)
    control = T[:, 0, 0] >= 0.50
    critical = (
        (T[:, 1, 1] >= 0.50)
        & (positive >= 7)
        & (hits0 >= 22)
        & (hits1 >= 22)
        & (repeats >= 24)
        & (S >= 0.25)
        & (D >= 0.25)
    )
    transfer = control & critical & (T[:, 0, 1] >= 0.25) & (T[:, 1, 0] >= 0.25)
    location = (names >= 0.50) & (positive_names >= 7)
    return {
        "T": T,
        "S": S,
        "D": D,
        "target0_X": hits0,
        "target1_Y": hits1,
        "agree11": repeats,
        "positive11": positive,
        "control": control,
        "critical": critical,
        "transfer": transfer,
        "name_delta": names,
        "positive_name": positive_names,
        "name_gate": location,
        "joint": transfer & location,
    }


def templates():
    p = [r for r in read(OUT / "predictions.csv") if not int(r["reverse"])]
    roles = [
        "reference",
        "threshold",
        "local",
        "near",
        "bystander",
        "mean",
        "floor",
        "geometric",
    ]
    assert len(p) == 128
    t = {}
    for role in roles:
        arr = np.full((8, 2, 2, 2, 2), -1)
        for r in p:
            arr[(int(r["group"][1:]) - 1, *map(int, r["id"][4:]))] = int(r[role] == "X")
        assert arr.min() >= 0
        t[role] = arr
    t["invert"] = 1 - t["bystander"]
    return t


def best(x, t):
    names = list(t)
    scores = np.column_stack(
        [(x == a[None, ..., None]).sum(axis=(1, 2, 3, 4, 5, 6)) for a in t.values()]
    )
    unique = (scores == scores.max(axis=1)[:, None]).sum(axis=1) == 1
    labels = np.where(unique, np.array(names)[scores.argmax(axis=1)], "tie")
    return names, scores, labels


def score_file(p):
    sched = read(OUT / "schedule.csv")
    answers = read(p)
    assert len(answers) == len(sched) == 296, (
        "Incomplete batch: report response disposition, no positive verdict"
    )
    checks = {r["id"]: r["answer"] for r in read(OUT / "checks.csv")}
    pred = {r["id"]: r for r in read(OUT / "predictions.csv")}
    x = np.full((1, 8, 2, 2, 2, 2, 2), -1)
    reverse = np.full((1, 8, 2, 2), -1)
    nc = 0
    for r, s in zip(answers, sched):
        assert all(r[col] == s[col] for col in ["index", "id", "repeat"])
        ans = r["answer"].strip()
        assert r["finish"] == "stop" and ans in ("甲", "乙"), (
            "Invalid answer: no positive verdict"
        )
        uid = r["id"]
        if uid in checks:
            nc += int(ans == checks[uid])
            continue
        g = int(uid[1:3]) - 1
        rep = int(r["repeat"]) - 1
        a = int(ans == pred[uid]["X_label"])
        if uid.endswith("R"):
            reverse[0, g, int(uid[6]), rep] = a
        else:
            x[(0, g, *map(int, uid[4:]), rep)] = a
    assert x.min() >= 0 and reverse.min() >= 0
    stats = {k: v[0].tolist() for k, v in criteria(x, reverse).items()}
    names, scores, top = best(x, templates())
    stats.update(
        checks=nc,
        quality=nc >= 7,
        pass_all=bool(nc >= 7 and stats["joint"]),
        agreements=dict(zip(names, scores[0].tolist())),
        best=str(top[0]),
        T_by_group=(
            x[0, :, :, :, 0].mean(axis=(3, 4)) - x[0, :, :, :, 1].mean(axis=(3, 4))
        ).tolist(),
        X_by_cell=x[0].mean(axis=(0, 5)).tolist(),
        repeat_disagreements=(x[0, ..., 0] != x[0, ..., 1])
        .sum(axis=(0, 3, 4))
        .tolist(),
        repeat_name_disagreements=int((reverse[..., 0] != reverse[..., 1]).sum()),
    )
    return stats


if __name__ == "__main__":
    print(json.dumps(score_file(sys.argv[1]), indent=2, ensure_ascii=False))
