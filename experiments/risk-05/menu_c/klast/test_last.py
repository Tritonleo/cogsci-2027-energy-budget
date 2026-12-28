"""No network. Exercise budget, half-run barrier and failure handling."""

from pathlib import Path
from tempfile import TemporaryDirectory
import run_last as r


def test():
    batch = r.verify()
    with TemporaryDirectory() as td:
        for mode, n in [
            ("complete", 320),
            ("unknown", 1),
            ("length", 1),
            ("invalid", 5),
            ("budget", 1),
            ("duplicate", 2),
        ]:
            folder = Path(td) / mode

            def send(body, path):
                i = int(path.name[:4])
                if i > 160:
                    assert any(
                        row["event"] == "half" and row["settled"] == 160
                        for row in r.pilot.read(folder / "ledger.jsonl")
                    )
                if mode == "unknown":
                    raise ValueError
                return dict(
                    input=400,
                    cached=0,
                    output=1000,
                    micro_cny=8800,
                    answer="甲" if mode != "invalid" else "",
                    model="deepseek-flash",
                    receipt=i if mode != "duplicate" else 1,
                    finish="length" if mode == "length" else "stop",
                )

            result = r.collect(
                folder,
                batch,
                send,
                cap=(r.HOLD if mode == "budget" else r.CAP),
                limit=1,
                delay=0,
            )
            assert result["issued"] == (n if mode != "complete" else 320)
            assert result["stop"] == ("unknown" if mode == "duplicate" else mode)
            assert result["peak_micro"] <= r.CAP
            if mode == "unknown":
                assert result["upper_micro"] == r.HOLD
    print("Transport tests passed.")


def check_stats():
    from score_last import QS, PLAN, PRED, analyze, flip_p
    from itertools import product

    for a, b, c in [(1, 3, 0), (2, 2, 3), (-2, 3, 2), (0, 0, 0), (0, 2, 1), (10, 0, 5)]:
        vals = [
            sum(x * y for x, y in zip(signs, [1] * b + [2] * c, strict=True))
            for signs in product((1, -1), repeat=b + c)
        ]
        assert flip_p(a, b, c) == sum(v >= a for v in vals) / len(vals)
    for rule in ("order", "target", "anyone", "nearest", "other", "noisy"):
        rows = []
        for s in PLAN:
            uid = s["id"]
            q = QS[uid]
            if uid.startswith("G"):
                x = q["cell"][0] == "0"
            elif rule == "noisy":
                x = not (q["cell"][0] == "1" and int(s["repeat"]) == 2)
            else:
                x = PRED[uid][rule] == "X"
            code = q["x_label"] if x else ("甲" if q["x_label"] == "乙" else "乙")
            rows.append(dict(**s, finish="stop", answer=code))
        result = analyze(rows)
        assert result["pass_direction"] == (rule in ("target", "nearest", "noisy"))
        assert result["pass_repeat"] == (rule == "noisy")
        if rule != "noisy":
            assert result["descriptive_only"][rule]["hits"] == 256
        for i in range(5):
            rows[i].update(finish="unknown", answer="")
            z = analyze(rows)
            assert z["eligible"] == (i < 4)
            assert z["missing"] == i + 1
    print(
        "All deterministic signatures, switching pattern, exact tests and missing-value gates verified."
    )


def test_archive():
    """Round-trip simulated service events, including a stopped run, offline only."""
    import gzip
    import json
    from archive_last import export
    from score_last import analyze, read

    batch = r.verify()
    with TemporaryDirectory() as td:
        for stop in (True, False):
            folder = Path(td) / ("stopped" if stop else "all")
            out = Path(td) / (folder.name + "_public")

            def simulate(body, path):
                i = int(path.name[:4])
                if stop and i == 10:
                    raise TimeoutError
                record = dict(
                    id=f"simulation-only-{i}",
                    model="deepseek-flash",
                    usage=dict(
                        completion_tokens=1000,
                        prompt_tokens=400,
                        total_tokens=1400,
                        prompt_cache_hit_tokens=100,
                        completion_tokens_details=dict(reasoning_tokens=999),
                    ),
                    choices=[
                        dict(
                            index=0,
                            delta=dict(content=("甲" if i % 2 else "乙")),
                            finish_reason="stop",
                        )
                    ],
                )
                data = "data: " + json.dumps(record) + "\n\ndata: [DONE]\n"
                path.write_bytes(gzip.compress(data.encode()))
                return r.recover(path, dict(cap=65536, hold=r.HOLD))

            end = r.collect(folder, batch, simulate, delay=0)
            export(folder, out)
            z = json.loads((out / "summary.json").read_text())
            rows = read(out / "answers.csv")
            assert len(rows) == 320
            assert z["cells"] == analyze(rows)["cells"]
            assert z["missing"] == 320 - end["settled"]
            assert not {"receipt", "raw_sha", "thinking"} & set(rows[0])
            assert z["eligible"] != stop
            assert end["peak_rate_holds_micro"] == (
                end["settled"] * 8800 + end["unknown"] * r.HOLD
            )
    print("Offline archive and cost reconstruction passed.")


if __name__ == "__main__":
    from contextlib import redirect_stdout
    from io import StringIO

    print("Offline only. Using simulated responses and local files.")
    with redirect_stdout(StringIO()):
        test()
        check_stats()
        test_archive()
    print("Simulation passed: transport, budget, missingness, scoring, archive.")
