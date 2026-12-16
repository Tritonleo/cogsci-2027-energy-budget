"""Offline checks only. Fixtures stay in temporary directories."""
import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

import collect
from score import parse, score


class PilotChecks(unittest.TestCase):
    def test_settings(self):
        plan = collect.schedule()
        self.assertEqual(list(map(len, plan.values())), [64, 64, 32])
        for i, (_, data) in enumerate(plan["off"]):
            body = json.loads(data)
            self.assertNotIn("reasoning_effort", body)
            self.assertEqual(body["thinking"]["type"], "disabled")
            self.assertEqual(body["max_tokens"], 393216)
            for arm in ("low", "high"):
                if i < len(plan[arm]):
                    peer = json.loads(plan[arm][i][1])
                    self.assertEqual(peer["messages"], body["messages"])
                    self.assertEqual(peer["reasoning_effort"], arm)
                    self.assertEqual(peer["thinking"]["type"], "enabled")

    def test_stream(self):
        packets = [
            {"id": "xyz", "model": collect.MODEL, "choices": [{"delta": {"reasoning_content": "discard"}}]},
            {"choices": [{"delta": {"content": "6"}}]},
            {"choices": [{"delta": {"content": "0"}, "finish_reason": "stop"}]},
            {"usage": {"prompt_tokens": 173, "completion_tokens": 302, "prompt_cache_hit_tokens": 10,
                       "completion_tokens_details": {"reasoning_tokens": 300}}},
        ]
        lines = [b"data: " + collect.encode(p) for p in packets]
        record = {}
        collect.consume(lines + [b"data: [DONE]"], record)
        self.assertEqual(record["answer"], "60")
        self.assertEqual(record["reasoning_tokens"], 300)
        self.assertEqual(record["peak_micro_cny"], 2762)
        self.assertNotIn(b"discard", collect.encode(record))
        with self.assertRaises(ValueError):
            collect.consume(lines, {})

    def test_budget(self):
        def full(*args):
            return {"peak_micro_cny": collect.HOLD}

        def error(*args):
            return {"error": "TimeoutError"}

        def tiny(*args):
            return {"peak_micro_cny": 700}

        for method, stop, count in [(full, "budget", 9), (error, "stop_after_error", 8),
                                    (tiny, "complete", 160)]:
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "run"
                with contextlib.redirect_stdout(io.StringIO()):
                    collect.run(collect.schedule(), None, path, send=method)
                with self.assertRaises(FileExistsError):
                    collect.run(collect.schedule(), None, path, send=method)
                end = json.loads((path / "end.json").read_bytes())
                self.assertEqual(end["stop"], stop)
                self.assertEqual(end["count"], count)
                self.assertLessEqual(end["upper_micro_cny"], 30_000_000)
                for name in ("reservations", "answers"):
                    self.assertEqual(len((path / (name + ".jsonl")).read_bytes().splitlines()), count)

    def test_scoring(self):
        questions = [json.loads(s) for s in (collect.HERE / "questions.jsonl").read_bytes().splitlines()]
        with (collect.HERE / "human.csv").open(encoding="utf-8") as f:
            human = list(csv.DictReader(f))
        rows = []
        for q in questions:
            value = "50" if q["task"] == "predict" else q["sure"]
            rows.append(dict(arm="low", id=q["id"], finish="stop", answer=value))
        def check():
            return score(rows, questions, human, collect.CORE, "low")
        result = check()
        self.assertAlmostEqual(result["human_f"], 100 / 36)
        self.assertAlmostEqual(result["mae"], result["base50"])
        self.assertEqual(result["self_risk"], 0)
        self.assertEqual(result["switch"], 0)
        self.assertEqual(result["pred_n"], 16)
        rows[0]["finish"] = "length"
        self.assertIsNone(parse(rows[0], questions[0]))
        self.assertIsNone(check()["self_f"])
        self.assertEqual(check()["self_f_bounds"], [0, 12.5])
        for value in ["-1", "101", "80%", "A", "75\n50"]:
            self.assertIsNone(parse(dict(answer=value, finish="stop"), dict(task="predict")))


if __name__ == "__main__":
    unittest.main()
