"""Offline unit tests for the Issue #11 Stage 1 scheduler, hash checker and parser."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from parse import classify_response, parse_final_answer
from schedule import (
    build_schedule,
    canonical_bytes,
    load_jsonl,
    sha256_hex,
    validate_design,
    verify_schedule,
    write_outputs,
)


class ParseTests(unittest.TestCase):
    def test_accepts_exact_codes_with_whitespace(self):
        for raw, expected in [("甲", "甲"), ("乙", "乙"), (" 甲\n", "甲"), ("\t乙 ", "乙")]:
            self.assertEqual(parse_final_answer(raw), expected)

    def test_rejects_everything_else(self):
        for raw in ["", "   ", "甲。", "甲 乙", "甲\n乙", "A", "B", "甲或乙", None, 1]:
            with self.assertRaises(ValueError):
                parse_final_answer(raw)

    def test_classify_response(self):
        self.assertEqual(
            classify_response({"http_status": 200, "finish_reason": "stop", "content": " 乙 "}),
            {"state": "valid", "answer": "乙", "reason": "ok"},
        )
        cases = [
            ({"http_status": 503, "finish_reason": "stop", "content": "甲"}, "http_status:503"),
            ({"http_status": 200, "error": "rate_limit", "finish_reason": None, "content": None}, "error_field"),
            ({"http_status": 200, "finish_reason": "length", "content": "甲"}, "finish_reason:'length'"),
            ({"http_status": 200, "finish_reason": None, "content": "甲"}, "finish_reason:None"),
            ({"http_status": 200, "finish_reason": "stop", "content": None}, "missing_content"),
            ({"http_status": 200, "finish_reason": "stop", "content": "甲。"}, "unexpected_answer"),
        ]
        for record, reason in cases:
            result = classify_response(record)
            self.assertEqual(result["state"], "missing")
            self.assertEqual(result["answer"], "")
            self.assertEqual(result["reason"], reason)


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.prompts = self.dir / "prompts.jsonl"
        messages_a = [
            {"role": "system", "content": "请按题目要求作答。"},
            {"role": "user", "content": "问题 A：请只回答甲或乙。"},
        ]
        messages_b = [
            {"role": "system", "content": "请按题目要求作答。"},
            {"role": "user", "content": "问题 B：请只回答甲或乙。"},
        ]
        rows = [
            {
                "id": "pA",
                "messages": messages_a,
                "sha256_messages": sha256_hex(canonical_bytes(messages_a)),
            },
            {"id": "pB", "messages": messages_b},
        ]
        self.prompts.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
            encoding="utf-8",
        )
        self.design = self.dir / "design.json"
        self.design_obj = {
            "run_id": "unit-test-run",
            "stage": "stage1_offline",
            "repeats": 2,
            "arms": [
                {
                    "name": "arm-low",
                    "model": "deepseek-flash",
                    "params": {"temperature": 0.0, "top_p": 1.0, "max_tokens": 1024, "reasoning_effort": "low"},
                },
                {
                    "name": "arm-high",
                    "model": "deepseek-flash",
                    "params": {"temperature": 0.0, "top_p": 1.0, "max_tokens": 2048, "reasoning_effort": "high"},
                },
            ],
        }
        self.design.write_text(json.dumps(self.design_obj, ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_canonical_bytes(self):
        self.assertEqual(canonical_bytes({"b": 1, "a": "甲"}), '{"b":1,"a":"甲"}'.encode("utf-8"))

    def test_build_and_verify_cross_product(self):
        schedule, manifest = build_schedule(self.prompts, self.design)
        self.assertEqual(len(schedule), 2 * 2 * 2)
        self.assertEqual(manifest["planned_calls"], 8)
        self.assertEqual(manifest["max_output_tokens_reserved"], (1024 + 2048) * 2 * 2)
        self.assertEqual(manifest["body_sha256_unique"], 4)
        self.assertEqual([row["index"] for row in schedule], list(range(1, 9)))
        self.assertEqual([row["arm"] for row in schedule[:4]], ["arm-low"] * 4)
        self.assertEqual([row["prompt_id"] for row in schedule[:4]], ["pA", "pA", "pB", "pB"])
        out = self.dir / "out"
        write_outputs(schedule, manifest, out)
        manifest2 = verify_schedule(out / "schedule.jsonl", self.prompts, self.design)
        self.assertEqual(manifest2, manifest)

    def test_tamper_detected(self):
        schedule, manifest = build_schedule(self.prompts, self.design)
        out = self.dir / "out"
        write_outputs(schedule, manifest, out)
        rows = load_jsonl(out / "schedule.jsonl")
        rows[0]["body"]["messages"][1]["content"] += " "
        (out / "schedule.jsonl").write_text(
            "\n".join(canonical_bytes(r).decode("utf-8") for r in rows) + "\n",
            encoding="utf-8",
        )
        with self.assertRaises(ValueError):
            verify_schedule(out / "schedule.jsonl", self.prompts, self.design)

    def test_prompt_selection_subset(self):
        design = dict(self.design_obj)
        design["prompt_ids"] = ["pB"]
        self.design.write_text(json.dumps(design, ensure_ascii=False), encoding="utf-8")
        schedule, manifest = build_schedule(self.prompts, self.design)
        self.assertEqual(len(schedule), 2 * 1 * 2)
        self.assertEqual(manifest["prompt_ids"], ["pB"])
        self.assertTrue(all(row["prompt_id"] == "pB" for row in schedule))

    def test_bad_prompt_hash_rejected(self):
        row = load_jsonl(self.prompts)[0]
        row["sha256_messages"] = "0" * 64
        self.prompts.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            build_schedule(self.prompts, self.design)

    def test_design_validation(self):
        bad = dict(self.design_obj)
        bad["stage"] = "stage2_api"
        with self.assertRaises(ValueError):
            validate_design(bad)
        bad = json.loads(json.dumps(self.design_obj))
        del bad["arms"][0]["params"]["temperature"]
        with self.assertRaises(ValueError):
            validate_design(bad)
        bad = json.loads(json.dumps(self.design_obj))
        bad["arms"][0]["params"]["messages"] = []
        with self.assertRaises(ValueError):
            validate_design(bad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
