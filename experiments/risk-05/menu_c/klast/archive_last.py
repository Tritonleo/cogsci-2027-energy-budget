"""Sanitize one finished ledger, preserving unissued, unknown and invalid slots."""

import csv, json, os
from run_last import (
    WORK,
    OUT,
    CAP,
    LIMIT,
    HOLD,
    RUN,
    verify,
    pilot,
    recover,
    costs,
    sha,
)
from score_last import analyze, QS


def export(folder, output):
    batch = verify()
    ledger = pilot.read(folder / "ledger.jsonl")
    opening = ledger[0]
    assert (
        opening["run"] == RUN
        and opening["budget"] == CAP
        and opening["workers"] == LIMIT
        and opening["hold"] == HOLD
    )
    end = ledger[-1]
    assert opening["event"] == "start" and end["event"] == "end"
    pending = {}
    received = {}
    ids = set()
    count = total = guard = estimate = peak = 0
    for event in ledger[1:-1]:
        kind = event["event"]
        if kind == "half":
            assert (
                count == len(received) == 160
                and not pending
                and total == event["upper_micro"]
                and guard == event["peak_rate_holds_micro"]
            )
            continue
        i = event["index"]
        j, b = batch[i - 1]
        if kind == "reserve":
            assert (
                i == count + 1
                and all(event[k] == j[k] for k in j)
                and event["hold"] == HOLD
                and sha(b) == j["sha256"]
            )
            pending[i] = event["utc"]
            count += 1
            total += HOLD
            guard += HOLD
            peak = max(guard, peak)
            assert peak <= CAP and len(pending) <= LIMIT
            continue
        start = pending.pop(i)
        if kind == "unknown":
            received[i] = dict(finish="unknown", answer="", upper_micro=HOLD)
            continue
        assert kind == "settle"
        a = recover(folder / f"{i:04d}.sse.gz", dict(cap=65536, hold=HOLD))
        assert all(event[t] == a[t] for t in a) and a["receipt"] not in ids
        ids.add(a["receipt"])
        cost = costs(a, start, event["utc"])
        assert all(cost[k] == event[k] for k in cost)
        estimate += cost["estimate_e8"]
        total += cost["upper_micro"] - HOLD
        guard += a["micro_cny"] - HOLD
        assert 0 <= total <= guard <= CAP
        code = a["answer"].strip()
        state = (
            "length"
            if a["finish"] == "length"
            else "stop"
            if code in ("甲", "乙")
            else "invalid"
        )
        received[i] = dict(
            finish=state,
            answer=code if state == "stop" else "",
            input=a["input"],
            output=a["output"],
            cached=a["cached"],
            **cost,
        )
    assert (
        not pending
        and count == len(received) == end["issued"]
        and total == end["upper_micro"]
        and guard == end["peak_rate_holds_micro"]
        and estimate == end["estimate_e8"]
        and peak == end["peak_micro"]
    )
    assert len(ids) == end["settled"] and len(received) - len(ids) == end["unknown"]
    rows = []
    for j, b in batch:
        uid = j["id"]
        q = QS[uid]
        raw = received.get(j["index"], dict(finish="unsent", answer="", upper_micro=0))
        phys = ("X" if raw["answer"] == q["x_label"] else "Y") if raw["answer"] else ""
        rows.append(
            dict(
                index=j["index"],
                id=uid,
                repeat=j["repeat"],
                **raw,
                physical=phys,
                system=q["system"],
                question=q["question"],
            )
        )
    summary = analyze(rows)
    summary["costs"] = dict(
        estimated_cny=estimate / 1e8,
        including_reserves_cny=total / 1e6,
        peak_cny=peak / 1e6,
        peak_rate_including_reserves_cny=guard / 1e6,
    )
    summary["stop"] = end["stop"]
    summary["issued"] = count
    output.mkdir(exist_ok=False)
    fields = [
        "index",
        "id",
        "repeat",
        "finish",
        "answer",
        "physical",
        "input",
        "cached",
        "output",
        "factor",
        "estimate_e8",
        "upper_micro",
    ]
    for name, columns in [
        ("answers", fields),
        ("questions_answers", fields + ["system", "question"]),
    ]:
        with (output / (name + ".csv")).open(
            "x", encoding="utf-8-sig", newline=""
        ) as f:
            w = csv.DictWriter(f, columns, lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    )
    print(
        "Issued",
        count,
        "missing or unsent",
        summary["missing"],
        "upper CNY",
        total / 1e6,
    )


if __name__ == "__main__":
    os.umask(0o077)
    export(WORK, OUT / "results")
