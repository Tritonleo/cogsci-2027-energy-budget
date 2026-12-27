"""Synthetic dry run. No official calls or model answers."""

import gzip, tempfile
from pathlib import Path
import collect as c
from review import audit, allow


def main():
    batch = c.verify()

    def one(root, short=0, broken=0, budget=c.CAP, heavy=False):
        def fake(b, path):
            i = int(path.name[:4])
            if i == broken:
                raise TimeoutError()
            output = 65536 if heavy else 3200
            usage = dict(
                prompt_tokens=450,
                completion_tokens=output,
                total_tokens=450+output,
                prompt_tokens_details=dict(cached_tokens=128, cache_write_tokens=64),
                completion_tokens_details=dict(reasoning_tokens=3198),
            )
            rec = dict(
                model=c.MODEL,
                id=str(i),
                usage=usage,
                choices=[
                    dict(index=0, delta=dict(content="甲"), finish_reason="length" if i == short else "stop")
                ],
            )
            raw = b"data: " + c.p.encode(rec) + b"\n\ndata: [DONE]\n\n"
            path.write_bytes(gzip.compress(raw))
            return c.pilot.parse("K", raw)

        def pause(folder, n):
            m, rs, _, digest = audit(folder, batch)
            assert m["issued"] == m["settled"] == n and not m["truncated"] and len(rs) == n
            allow(folder, n, m, digest)
            c.gate(folder, n)

        end = c.collect(root, batch, fake, budget, delay=0, pause=pause, report=False)
        meta, _, _, digest = audit(root, batch)
        assert meta["closed"] and end["peak_micro"] <= budget
        if short:
            assert meta["status"] == "truncation" and meta["issued"] == 200 and meta["truncated"] == 1
            try:
                allow(root, 200, meta, digest)
            except ValueError:
                pass
            else:
                raise AssertionError("truncation not blocked")
        elif broken:
            assert meta["status"] == "unknown" and meta["unsettled"] == 1 and meta["issued"] <= 8
        elif budget < c.CAP:
            assert meta["status"] == "funds" and meta["issued"] == 4
        elif heavy:
            assert meta["status"] == "budget" and meta["issued"] == 64
        else:
            assert meta["settled"] == 800 and meta["status"] == "complete"

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        one(t / "normal")
        try:
            one(t / "normal")
        except FileExistsError:
            pass
        else:
            raise AssertionError("duplicate")
        one(t / "truncated", short=200)
        one(t / "error", broken=6)
        one(t / "limited", budget=4 * c.HOLD)
        one(t / "heavy", heavy=True)
    print("Synthetic: 800/800 normal, 200 truncation stop, duplicate, unknown and cost stop passed.")


if __name__ == "__main__":
    main()
