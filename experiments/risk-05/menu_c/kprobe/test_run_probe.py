"""No network. Exercise budget, half-run barrier and failure handling."""

from pathlib import Path
from tempfile import TemporaryDirectory
import run_probe as r


def test():
    batch = r.verify()
    with TemporaryDirectory() as td:
        for mode, n in [
            ("complete", 296),
            ("unknown", 1),
            ("length", 1),
            ("invalid", 1),
            ("budget", 1),
            ("duplicate", 2),
        ]:
            folder = Path(td) / mode

            def send(body, path):
                i = int(path.name[:4])
                if i > 148:
                    assert any(
                        row["event"] == "half" and row["settled"] == 148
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
            assert result["issued"] == (n if mode != "complete" else 296)
            assert result["stop"] == ("unknown" if mode == "duplicate" else mode)
            assert result["peak_micro"] <= r.CAP
            if mode == "unknown":
                assert result["upper_micro"] == r.HOLD
    print("Transport tests passed.")


if __name__ == "__main__":
    test()
