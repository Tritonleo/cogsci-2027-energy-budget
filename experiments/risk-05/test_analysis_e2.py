"""Synthetic E2 report tests. No live archive, model calls or output files."""
import gzip
import io
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import analyze_e2 as report
import collect_e2 as collector
import experiment2 as e


class SyntheticE2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = e.schedule(2)
        cls.menus = {m["id"]: m for m in e.read("menus.jsonl") if m["study"] == 2}

    def answers(self):
        replies = {}
        for ticket, q in self.plan.items():
            if q["module"] == "check":
                answer = q["correct"]
            else:
                s, ev, v = e.keys(self.menus[q["menu"]], q)
                other = "甲" if v == "乙" else "乙"
                answer = v if q["history"] == "H" else other
                if q["source"] == "random" or (q["role"] == "D" and s == ev):
                    answer = s
            replies[ticket] = dict(sent=True, answer=answer, finish="stop")
        return replies

    def test_signed_cells_and_families(self):
        result, tables = report.extended(self.plan, self.answers(), fit_models=False)
        self.assertEqual({k: len(v) for k, v in tables.items()},
                         dict(items=3008, groups=128, cells=48, pairs=1536))
        self.assertEqual(result["complete_group_stats"]["mean"], 1)
        self.assertEqual(result["complete_group_stats"]["sd"], 0)
        self.assertTrue(all(r["free_T2"] == 1 for r in tables["groups"]))
        self.assertEqual(sum(r.get("random_T2") == 0 for r in tables["groups"]), 32)
        self.assertEqual(sum(r["planned"] for r in tables["cells"] if r["scope"] == "matched_free"), 512)
        for pair in tables["pairs"]:
            expected = pair["scope"] != "random" and (
                pair["role"] == "P" or pair["signs"] in ("+-", "-+"))
            self.assertEqual(pair["W"], int(expected))
        self.assertTrue(report.sequence({"DS": result, "Q": result})["Q_T2"]["role_pattern"])
        json.dumps(result, allow_nan=False)

    def test_missing_and_fixed_order(self):
        answers = self.answers()
        complete, _ = report.extended(self.plan, answers, fit_models=False)
        eligible = [t for t, q in self.plan.items() if q["module"] == "core" and q["source"] == "free"]
        answers[eligible[0]]["finish"] = "length"
        answers[eligible[1]]["answer"] = "两个字"
        answers[eligible[2]]["finish"] = None
        del answers[eligible[3]]
        result, tables = report.extended(self.plan, answers, fit_models=False)
        self.assertEqual(result["frozen"]["quality"]["free"],
                         {"length": 1, "format": 1, "error": 1, "unsent": 1, "valid": 2044})
        self.assertEqual(sum(c["valid"] for c in tables["cells"] if c["scope"] == "free"), 2044)
        self.assertFalse(report.sequence({"Q": complete, "DS": result})["Q_T2"]["tested"])
        self.assertFalse(report.sequence({"DS": complete, "Q": result})["Q_T2"]["tested"])
        first = complete["frozen"]
        first["free"]["T2"]["sensitivity_interval"][0] = 0
        chain = report.sequence({"DS": complete, "Q": complete})
        self.assertTrue(chain["DS_T2"]["tested"])
        self.assertFalse(chain["DS_T2"]["passed"])
        self.assertFalse(chain["Q_T2"]["tested"])

    def test_manifests_required_before_archive_access(self):
        with patch.object(Path, "read_bytes", side_effect=[b"not a hash", FileNotFoundError]), \
                patch.object(Path, "open", side_effect=AssertionError("Opened a ledger too soon")):
            with self.assertRaises(FileNotFoundError):
                report.archive_inventory(Path("synthetic"))
        with patch.object(Path, "read_bytes", return_value=b"0" * 64 + b"  ../evil\n"):
            with self.assertRaises(ValueError):
                report.archive_inventory(Path("synthetic"))

    def test_manifests_full_and_corrupt(self):
        blank = collector.sha(b"")
        files = {k: "".join(f"{blank}  e2-data/{k}-{name}.jsonl\n"
                           for name in ("holds", "answers")).encode() for k in report.MODELS}
        base = Path("/synthetic").absolute()
        with patch.object(Path, "resolve", lambda p: p), \
                patch.object(Path, "is_symlink", return_value=False), \
                patch.object(Path, "glob", return_value=[]), \
                patch.object(Path, "read_bytes", side_effect=[*files.values(), *files.values()]), \
                patch.object(Path, "open", side_effect=lambda *args: io.BytesIO(b"")) as stream:
            self.assertEqual(set(report.archive_inventory(base)), {"DS", "Q"})
            stream.side_effect = lambda *args: io.BytesIO(b"changed")
            with self.assertRaisesRegex(ValueError, "Hash mismatch"):
                report.archive_inventory(base)

    def test_audit_projection_and_duplicate_id(self):
        t = "E2-0001"
        for k in report.MODELS:
            with self.subTest(k=k):
                stream = dict(id="synthetic", model=collector.MODEL[k], provider="Alibaba",
                              usage=dict(prompt_tokens=100, prompt_cache_hit_tokens=10,
                                         completion_tokens=5, cost=0.000003),
                              choices=[dict(delta={"content": "甲"}, finish_reason="stop")])
                raw = b"data: " + collector.encode(stream) + b"\ndata: [DONE]\n"
                data = gzip.compress(raw)
                frame = f"{k}-frames-00.gz"
                hold = dict(micro_cny=collector.HOLD[k])
                ts = "2026-12-22T19:00:00+08:00"
                reply = dict(sha256="fixture", raw_sha256=collector.sha(raw), sent=True,
                             http=200, frame=frame, offset=0, size=len(data), begin=ts, end=ts)
                collector.parse(k, reply, raw)
                ids = set()
                args = (k, [t], {(k, t): hold}, {(k, t): reply}, ids, collector)
                fake = SimpleNamespace(name=frame, stat=lambda: SimpleNamespace(st_size=len(data)))
                with patch.object(collector, "RAW", Path("synthetic")), \
                        patch.object(Path, "glob", return_value=[fake]), \
                        patch.object(Path, "open", side_effect=lambda *args: io.BytesIO(data)):
                    output, bill = report.audit(*args)
                    self.assertEqual(output[t]["answer"], "甲")
                    self.assertNotIn("reasoning", output[t])
                    self.assertEqual(bill["reserved_micro"], collector.settle(k, reply))
                    self.assertEqual(bill["n_responses"], 1)
                    if k == "DS":
                        self.assertAlmostEqual(bill["cny_estimate"], 110.2e-6)
                    with self.assertRaisesRegex(ValueError, "Duplicate response ID"):
                        report.audit(*args)
                    reply["answer"] = "乙"
                    with self.assertRaisesRegex(ValueError, "disagrees"):
                        report.audit(*args)


if __name__ == "__main__":
    unittest.main()
