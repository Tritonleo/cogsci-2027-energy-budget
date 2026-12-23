"""Synthetic offline integration test in a temporary directory, without model calls."""
import contextlib
import gzip
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import analyze_e2 as a
import check_ds_only as check
import collect_e2 as c
import crosscheck_e2 as cross
import present_e2
import report_ds_only as report
import role_pairs_ds
import seal_e2
import view_e2


class TestDescriptiveStage(unittest.TestCase):
    def test_isolated_run(self):
        packets = c.verify()
        with tempfile.TemporaryDirectory() as d, contextlib.ExitStack() as stack:
            root = Path(d)
            raw = root / "e2-data"
            raw.mkdir()
            out = root / "tables"
            for name in ("e2-frozen.jsonl", "draft.jsonl", "menus.jsonl"):
                shutil.copyfile(c.BASE / name, root / name)
            for module in (a, c, cross):
                stack.enter_context(patch.object(module, "BASE", root))
            for module in (a, check):
                stack.enter_context(patch.object(module, "OUT", out))
            stack.enter_context(patch.object(c, "RAW", raw))
            stack.enter_context(patch.object(c, "verify", return_value=packets))
            stamp = "2026-12-22T13:00:00+00:00"
            # Deterministic dummy data for all slots, including missing and truncated replies.
            (raw / "events.jsonl").write_bytes(b"")
            with (raw / "DS-holds.jsonl").open("wb") as h, (raw / "DS-answers.jsonl").open("wb") as rs:
                for i, p in enumerate(packets):
                    z = dict(configuration="DS", sha256=p["sha256"], ticket=p["ticket"], run_id=c.RUN,
                             body_sha256=c.sha(c.payload("DS", p)), micro_cny=140000)
                    # Unique, non-overlapping times to keep the budget invariant.
                    from datetime import datetime, timedelta
                    start = datetime.fromisoformat(stamp) + timedelta(seconds=2 * i)
                    h.write(c.encode(dict(z, utc=start.isoformat())) + b"\n")
                    z.update(sent=True, http=200, answer="", begin=start.isoformat(),
                             end=(start + timedelta(seconds=1)).isoformat())
                    if i % 17 == 0:
                        body = b""
                        z.update(error="ValueError", finish=None)
                    else:
                        letter = "甲" if i % 2 else "乙"
                        reason = "length" if i % 401 == 0 else "stop"
                        data = dict(id=str(i), model=c.MODEL["DS"],
                                    usage=dict(prompt_tokens=100, prompt_cache_hit_tokens=1, completion_tokens=4),
                                    choices=[dict(delta=dict(content=letter), finish_reason=reason)])
                        body = b"data: " + c.encode(data) + b"\n\ndata: [DONE]\n"
                        c.parse("DS", z, body)
                    frame = raw / f"DS-frames-{i // 32:02d}.gz"
                    gz = gzip.compress(body, mtime=0)
                    with frame.open("ab") as f:
                        z.update(frame=frame.name, offset=f.tell(), size=len(gz), raw_sha256=c.sha(body))
                        f.write(gz)
                    rs.write(c.encode(z) + b"\n")
            with self.assertRaises(ValueError):
                report.run()
            seal_e2.freeze("DS")
            with contextlib.redirect_stdout(io.StringIO()):
                report.run()
                check.run()
            present_e2.run(out, ds_only=True)
            role_pairs_ds.run(out, root)
            self.assertEqual(view_e2.build(root, out, ds_only=True), 3008)
            self.assertFalse(json.loads((out / "sequence.json").read_bytes())["DS_T2"]["tested"])
            self.assertFalse(any(out.glob("Q-*")))
            self.assertNotIn("Qwen", (out / "questions.html").read_text(encoding="utf-8"))
            self.assertTrue((out / "choices.svg").is_file())
            (raw / "DS-answers.jsonl").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                report.inventory(root)


if __name__ == "__main__":
    unittest.main()
