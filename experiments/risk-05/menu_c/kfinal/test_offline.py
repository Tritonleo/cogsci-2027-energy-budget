"""Synthetic transport, budget and decision checks. No API required."""

from pathlib import Path
import gzip, tempfile
import design as p
from collect import collect, verify, pilot, HOLD, rate
from score import evaluate, sign_tail


def main():
    batch = verify()
    data = p.build()
    assert sign_tail([1] * 24) == 2**-24 and sign_tail([0] * 24) == 1
    assert rate("2026-12-27T10:30+08:00", "2026-12-27T12:00+08:00") == 1
    assert rate("2026-12-28T08:59+08:00", "2026-12-28T09:00+08:00") == 2
    assert rate("2026-12-28T12:00+08:00", "2026-12-28T13:59+08:00") == 1

    def synth(fn):
        rows = {}
        for j in data[-1]:
            k = j["id"]
            a = data[2].get(k) or fn(k)
            rows[j["index"]] = dict(answer=a, finish="stop")
        return rows

    def target(k):
        return p.FORM[k[-1]][0] if k[4] == "0" else p.other(p.FORM[k[-1]][0])

    rows = synth(target)
    assert evaluate(data, rows)["robust"] == "pass"
    for fn in [
        lambda k: "甲",
        lambda k: p.FORM[k[-1]][0],
        lambda k: p.FORM[k[-1]][0] if k[5] == "1" else p.other(p.FORM[k[-1]][0]),
    ]:
        assert evaluate(data, synth(fn))["pooled"] == "not_met"
    for i in range(1, 17):
        rows[i]["finish"] = "length"
    assert not evaluate(data, rows)["quality"]
    assert evaluate(data, {})["status"] == "incomplete"

    def fake(b, d):
        u = dict(
            prompt_tokens=500,
            completion_tokens=15000,
            total_tokens=15500,
            prompt_cache_hit_tokens=128,
            completion_tokens_details=dict(reasoning_tokens=14998),
        )
        rec = dict(
            model="deepseek-flash",
            id=d.stem,
            usage=u,
            choices=[dict(index=0, delta=dict(content="甲"), finish_reason="stop")],
        )
        raw = b"data: " + p.encode(rec) + b"\n\ndata: [DONE]\n\n"
        d.write_bytes(gzip.compress(raw))
        return pilot.parse("DS", raw)

    def broken(b, d):
        raise TimeoutError

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def run(name, fn, n=8, budget=100000000):
            return collect(tmp / name, batch[:n], fn, delay=0, budget=budget, report=False)

        r = run("full", fake, 800)
        assert r["stop"] == "complete" and r["settled"] == 800 and r["peak_micro"] <= 100000000
        try:
            run("full", fake)
        except FileExistsError:
            pass
        else:
            raise AssertionError("second launch")
        r = run("tight", fake, budget=4 * HOLD)
        assert r["stop"] == "budget" and r["issued"] == 4 and 0 < r["peak_micro"] <= 4 * HOLD
        r = run("unresolved", broken)
        assert r["stop"] == "unknown" and 0 < r["issued"] <= 4 and r["upper_micro"] == r["issued"] * HOLD
    print("Passed synthetic transport, scoring, budget, duplicate and outage tests.")


if __name__ == "__main__":
    main()
