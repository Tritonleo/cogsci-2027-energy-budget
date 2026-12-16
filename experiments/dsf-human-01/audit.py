"""Verify the complete or explicitly stopped ledger before scoring any behavior."""
import json
import re
from collections import Counter
from datetime import datetime
from hashlib import sha256

from collect import RAW, BUDGET, HOLD, MODEL, MAXIMUM, QUESTIONS_SHA, schedule


def lines(file):
    data = (RAW / file).read_bytes()
    if re.search(rb"sk-[a-zA-Z0-9_-]{12,}|reasoning_content|authorization|api_key", data, re.I):
        raise ValueError("Unexpected sensitive field")
    return [json.loads(line) for line in data.splitlines()]


def audit():
    start, = lines("start.json")
    end, = lines("end.json")
    locked = lines("reservations.jsonl")
    rows = lines("answers.jsonl")
    assert start["questions_sha256"] == QUESTIONS_SHA
    assert (start["model"], start["budget_micro_cny"], start["max_tokens"]) == (MODEL, BUDGET, MAXIMUM)
    tasks = [(arm, item, sha256(data).hexdigest()) for arm, seq in schedule().items()
             for item, data in seq]
    key = lambda r: (r["arm"], r["id"], r["payload_sha256"])
    assert len(rows) == len(locked) == end["count"]
    assert list(map(key, locked)) == tasks[:len(locked)]
    assert Counter(map(key, rows)) == Counter(map(key, locked))
    if end["stop"] == "complete":
        assert len(rows) == len(tasks)
    starts = {key(r): datetime.fromisoformat(r["utc"]) for r in locked}
    assert all(r["hold_micro_cny"] == HOLD for r in locked)
    events = []
    ids = set()
    by_arm = {}
    for row in rows:
        frozen = starts[key(row)]
        finished = datetime.fromisoformat(row["end_utc"])
        assert datetime.fromisoformat(start["start_utc"]) <= frozen <= finished <= datetime.fromisoformat(end["end_utc"])
        if "error" in row:
            cost = HOLD
        else:
            assert row["model"] == MODEL and row["done"] and row["http"] == 200
            assert row["response_hash"] not in ids
            ids.add(row["response_hash"])
            assert 0 <= (row.get("reasoning_tokens") or 0) <= row["completion_tokens"] <= MAXIMUM
            assert 0 <= (row.get("cache_hit_tokens") or 0) <= row["prompt_tokens"] <= 1536
            cost = row["prompt_tokens"] * 2 + row["completion_tokens"] * 8
            assert cost == row["peak_micro_cny"] <= HOLD
        block = by_arm.setdefault(row["arm"], [frozen, finished])
        block[0] = min(block[0], frozen)
        block[1] = max(block[1], finished)
        events += [(frozen, 1, HOLD), (finished, -1, cost - HOLD)]
    stages = [by_arm[a] for a in schedule() if a in by_arm]
    assert all(s1[1] <= s2[0] for s1, s2 in zip(stages, stages[1:]))
    exposure = maximum = concurrent = 0
    for _, count, delta in sorted(events):
        concurrent += count
        exposure += delta
        maximum = max(maximum, exposure)
        assert 0 <= concurrent <= 8 and 0 <= exposure <= BUDGET
    assert concurrent == 0 and exposure == end["upper_micro_cny"]
    print(len(rows), "records,", len(ids), "unique response hashes. Peak exposure incl. holds",
          maximum / 1e6, "CNY. Final conservative cost", exposure / 1e6, "CNY.")
    return rows


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Validation required")
    audit()
