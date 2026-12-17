"""Read existing records and enumerate hypothetical thresholds. No model requests."""
from collections import Counter
from pathlib import Path
import csv
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def load(path):
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf8").splitlines()]


def cost(label, rows):
    micro = sum(r["peak_micro_cny"] for r in rows)
    print(label, len(rows), f"{micro / 1e6:.6f} CNY", f"{micro / len(rows) / 1e6:.8f} per call")


def records():
    hashes = set()
    for stage, n in enumerate((32, 32, 48), 1):
        base = f"experiments/forecast-v3-pilot{stage:02d}"
        rows = load(base + "/raw/answers.jsonl")
        assert len(rows) == n and all(r["finish"] == "stop" and r["done"] for r in rows)
        assert all("reasoning_content" not in r and r["answer"].isdigit() for r in rows)
        hashes.update(r["response_hash"] for r in rows)
        print(stage, "tokens", sum(r["reasoning_tokens"] for r in rows),
              "longest saved answer", max(len(r["answer"]) for r in rows))
    assert len(hashes) == 112
    assert Counter(Counter(r["payload_sha256"] for r in rows).values()) == {3: 16}
    cost("V3-03", rows)
    qs = {r["id"]: r for r in load(base + "/questions.jsonl")}
    assert all(r["peak_micro_cny"] == r["prompt_tokens"] * 2 + r["completion_tokens"] * 8 for r in rows)
    for name in sorted(qs):
        if name.startswith("B-") and name.endswith("-risk"):
            print(name, [r["answer"] for r in sorted(rows, key=lambda r: r["repeat"]) if r["id"] == name])
    for wording in ("same", "opposite"):
        group = [r for r in rows if qs[r["id"]]["domain"] == "risk" and qs[r["id"]]["wording"] == wording]
        # Original source mean = 50. Reflected answers are 58 - (y - 50).
        print(wording, len(group), "reflected", sum(int(r["answer"]) in
              (62, 48 if qs[r["id"]]["table"] == "A" else 40) for r in group))

    past = load("experiments/dsf-human-01/raw/answers.jsonl")
    cost("Earlier self-choice", [r for r in past if r["arm"] == "low" and "-self-" in r["id"]])
    questions = load("experiments/proposal-v2/pilot_preview.jsonl")
    paid = {r["id"]: r for r in load("results/pilot-v2-01/journal.jsonl") if r["event"] == "reply"}
    ids = [i for i, q in enumerate(questions, 1) if q["mode"] in ("open", "target", "ev")]
    assert len(ids) == 42
    cost("V2 energy", [paid[f"{i:02d}-low"] for i in ids])
    for i in ids:
        q = questions[i-1]
        if q["item"].startswith("draft-103-") and q["mode"] == "open":
            ans = [paid[f"{i:02d}-{arm}"]["raw"] for arm in ("low","high")]
            print(i, q["item"], "reversed", q["reverse"], "low/high", ans)


def measures(values, weights, gap):
    """Return p(short) in percentage points and 100 times the mean unmet amount."""
    assert sum(weights) == 100 and len(weights) == len(values)
    return (sum(p for x, p in zip(values, weights) if x < gap),
            sum(p * max(gap - x, 0) for x, p in zip(values, weights)))


def candidates():
    # For each pair, consider only thresholds strictly inside the SAME two payoff levels.
    # Probability of failure then stays fixed. For the mean gap look for a strict crossing.
    rows = load("experiments/strategy-192/items.jsonl")
    assert len({r["id"] for r in rows}) == len(rows) == 192
    counts = Counter()
    output = []
    for r in rows:
        xs, a, b = r["values"], r["percent_A"], r["percent_B"]
        assert xs == sorted(set(xs))
        for k in ([1, 2] if len(xs) == 5 else [1]):
            assert sum((p-q)*x**k for p,q,x in zip(a,b,xs)) == 0
        for lo, hi in zip(xs, xs[1:]):
            low, high = lo+1, hi-1
            if low >= high:
                continue
            (pa, la), (pb, lb) = [measures(xs, w, low) for w in (a, b)]
            (qa, ha), (qb, hb) = [measures(xs, w, high) for w in (a, b)]
            assert (pa, pb) == (qa, qb)
            if pa != pb and (la-lb)*(ha-hb) < 0:
                counts[len(xs)] += 1
                output.append([r["id"], r["reserve"], r["reserve"]+low, r["reserve"]+high,
                               pa, pb, la/100, lb/100, ha/100, hb/100])
                break
    print("Eligible pairs by number of outcomes", counts)
    print("At least one unit on both sides", sum(min(abs(round(100*la)-round(100*lb)),
          abs(round(100*ha)-round(100*hb))) >= 100 for *_, la, lb, ha, hb in output))
    assert counts == {5:96}
    with (HERE / "hypothetical.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id","reserve","lower_need","higher_need","fail_A_pct","fail_B_pct",
                         "gap_A_lower","gap_B_lower","gap_A_higher","gap_B_higher"])
        writer.writerows(output)


if __name__ == "__main__":
    records()
    candidates()
