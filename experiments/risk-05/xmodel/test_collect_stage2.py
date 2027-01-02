"""Offline tests for the Issue #20 three-arm Stage 2 collector.

All transports and clocks are in-memory fakes; no socket, API key, or paid
request is used by this test module.
"""

from __future__ import annotations

import contextlib
import csv
import io
import json
import tempfile
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path

from collect_stage2 import (
    ARM_ORDER,
    ARM_SPECS,
    BLOCK_COUNT,
    BLOCK_SIZE,
    CST,
    MAX_CONCURRENCY_GLOBAL,
    MAX_CONCURRENCY_PER_ARM,
    MIN_START_INTERVAL_S,
    TOTAL_CAP_MICRO,
    CollectorError,
    MockTransport,
    MultiBudget,
    _mock_stream,
    _privacy_ok,
    build_jobs,
    is_off_peak,
    main,
    mock_run,
    parse_sse,
    run_collection,
    send_one,
)


class FrozenDesignTests(unittest.TestCase):
    def test_frozen_design_blocks_and_caps(self):
        jobs = build_jobs()
        self.assertEqual(len(jobs), 336)
        self.assertEqual(len(jobs) // BLOCK_SIZE, BLOCK_COUNT)
        self.assertEqual([job["index"] for job in jobs], list(range(1, 337)))
        self.assertEqual(sum(job["arm"] == "flash-low" for job in jobs), 112)
        self.assertEqual(sum(job["arm"] == "flash-high" for job in jobs), 112)
        self.assertEqual(sum(job["arm"] == "kimi-low" for job in jobs), 112)
        for start in range(0, len(jobs), 3):
            block = jobs[start : start + 3]
            self.assertEqual({job["arm"] for job in block}, set(ARM_ORDER))
            self.assertEqual(len({job["prompt_id"] for job in block}), 1)
            self.assertEqual({job["block"] for job in block}, {start // 3 + 1})
        self.assertEqual(
            {arm: spec["cap_micro"] for arm, spec in ARM_SPECS.items()},
            {"flash-low": 8_000_000, "flash-high": 15_000_000, "kimi-low": 45_000_000},
        )
        self.assertEqual(
            {arm: spec["reserve_micro"] for arm, spec in ARM_SPECS.items()},
            {"flash-low": 266_240, "flash-high": 266_240, "kimi-low": 4_509_696},
        )
        self.assertEqual(TOTAL_CAP_MICRO, 68_000_000)
        self.assertEqual(MAX_CONCURRENCY_GLOBAL, 3)
        self.assertEqual(MAX_CONCURRENCY_PER_ARM, 1)
        self.assertEqual(MIN_START_INTERVAL_S, 3.2)


class OffPeakTests(unittest.TestCase):
    def test_windows(self):
        def at(day, hour, minute=0):
            return datetime(2027, 1, day, hour, minute, tzinfo=CST)

        self.assertTrue(is_off_peak(at(2, 10)))       # Saturday
        self.assertFalse(is_off_peak(at(4, 9, 0)))    # Monday peak
        self.assertFalse(is_off_peak(at(4, 17, 59)))
        self.assertTrue(is_off_peak(at(4, 18, 0)))
        self.assertTrue(is_off_peak(at(4, 10), holidays=["2027-01-04"]))
        with self.assertRaises(ValueError):
            is_off_peak(datetime(2027, 1, 2, 10, 0))


class MultiBudgetTests(unittest.TestCase):
    def test_per_arm_reservation_boundaries(self):
        expected_counts = {"flash-low": 30, "flash-high": 56, "kimi-low": 9}
        for arm, count in expected_counts.items():
            budget = MultiBudget()
            for _ in range(count):
                self.assertIsNone(budget.blocking_reason(arm))
                budget.reserve(arm)
            self.assertEqual(budget.blocking_reason(arm), f"budget_arm:{arm}")
            with self.assertRaises(CollectorError):
                budget.reserve(arm)

    def test_global_cap_blocks_before_arm_caps(self):
        huge_caps = {arm: 10**12 for arm in ARM_ORDER}
        budget = MultiBudget(caps_micro=huge_caps, total_cap_micro=TOTAL_CAP_MICRO)
        for _ in range(15):
            self.assertIsNone(budget.blocking_reason("kimi-low"))
            budget.reserve("kimi-low")
        self.assertEqual(budget.committed_micro, 67_645_440)
        self.assertEqual(budget.blocking_reason("kimi-low"), "budget")

    def test_unknown_hold_stays_in_arm_and_global(self):
        before = MultiBudget()
        before.reserve("kimi-low")
        committed = before.committed_micro
        before.mark_unknown("kimi-low")
        self.assertEqual(before.committed_micro, committed)
        self.assertEqual(before.committed_by_arm["kimi-low"], committed)
        self.assertEqual(before.unknown_by_arm["kimi-low"], 4_509_696)
        self.assertEqual(before.unknown_count_by_arm["kimi-low"], 1)
        with self.assertRaises(CollectorError):
            before.settle("kimi-low", 4_509_697)


class ParserTests(unittest.TestCase):
    def test_deepseek_cost_and_cache_note(self):
        result = parse_sse(
            _mock_stream(
                "flash-high",
                prompt_tokens=100,
                completion_tokens=200,
                cached=40,
            ),
            "flash-high",
        )
        self.assertEqual(result["issue"], "")
        self.assertEqual(result["upper_micro"], 900)
        self.assertEqual(result["estimate_nano"], 900_000 - 980 * 40)

    def test_kimi_cost_and_optional_detailed_usage(self):
        full = parse_sse(_mock_stream("kimi-low"), "kimi-low")
        self.assertEqual(full["issue"], "")
        self.assertEqual(full["upper_micro"], 13 * 100 + 68 * 200)
        self.assertEqual(full["estimate_nano"], full["upper_micro"] * 1000)
        minimal = parse_sse(
            _mock_stream("kimi-low", include_detailed_usage=False), "kimi-low"
        )
        self.assertEqual(minimal["issue"], "")
        self.assertEqual((minimal["cached"], minimal["thinking"]), (0, 0))
        with self.assertRaises(CollectorError) as ctx:
            parse_sse(
                _mock_stream("flash-high", include_detailed_usage=False),
                "flash-high",
            )
        self.assertEqual(ctx.exception.kind, "usage")

    def test_wrong_model_and_invalid_finish(self):
        with self.assertRaises(CollectorError) as ctx:
            parse_sse(_mock_stream("kimi-low"), "flash-high")
        self.assertEqual(ctx.exception.kind, "model")
        self.assertEqual(parse_sse(_mock_stream("kimi-low", finish="length"), "kimi-low")["issue"], "length")
        self.assertEqual(parse_sse(_mock_stream("kimi-low", answer="乙。"), "kimi-low")["issue"], "invalid")
        no_done = _mock_stream("flash-low").removesuffix(b"data: [DONE]\n\n")
        self.assertEqual(parse_sse(no_done, "flash-low")["issue"], "stream")

    def test_privacy_rejects_secret_before_archiving(self):
        self.assertTrue(_privacy_ok(_mock_stream("flash-low"), "sk-test-secret-key-000000000000"))
        self.assertFalse(_privacy_ok(b"data: sk-abcdefghijklmnopqrstuvwx\n", "other"))
        job = build_jobs()[0]
        leaked = _mock_stream(job["arm"]).replace(
            b"mock-request", b"sk-abcdefghijklmnopqrstuvwx"
        )
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run"
            run_dir.mkdir()
            (run_dir / "raw").mkdir()

            def transport(url, key, body):
                return 200, leaked.splitlines(keepends=True)

            with self.assertRaises(CollectorError) as ctx:
                send_one(job, transport, "test-key", run_dir)
            self.assertEqual(ctx.exception.kind, "privacy")
            self.assertEqual(list((run_dir / "raw").iterdir()), [])


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.jobs = build_jobs()
        self.keys = {arm: f"mock-key-{arm}" for arm in ARM_ORDER}

    def test_full_336_call_offline_mock_and_block_invariants(self):
        events = []
        active_by_arm = {arm: 0 for arm in ARM_ORDER}
        max_by_arm = {arm: 0 for arm in ARM_ORDER}
        max_global = {"value": 0, "active": 0}
        lock = threading.Lock()

        def on_start(call_number, arm, payload):
            with lock:
                events.append(("start", call_number, arm))
                active_by_arm[arm] += 1
                max_by_arm[arm] = max(max_by_arm[arm], active_by_arm[arm])
                max_global["active"] += 1
                max_global["value"] = max(max_global["value"], max_global["active"])

        def on_end(call_number, arm, payload):
            with lock:
                events.append(("end", call_number, arm))
                active_by_arm[arm] -= 1
                max_global["active"] -= 1

        transport = MockTransport(delay_s=0.01, on_start=on_start, on_end=on_end)
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run"
            summary = run_collection(
                self.jobs,
                transport,
                self.keys,
                run_dir,
                run_id="unit-xmodel-full",
                min_interval=0.0,
            )
            self.assertTrue(summary["complete"])
            self.assertEqual(summary["issued"], 336)
            self.assertEqual(summary["settled"], 336)
            self.assertEqual(summary["unknown"], 0)
            self.assertEqual(summary["stop"], "complete")
            self.assertEqual(summary["committed_micro_cny"], 1_870_400)
            self.assertEqual(
                summary["committed_by_arm_micro_cny"],
                {"flash-low": 100_800, "flash-high": 100_800, "kimi-low": 1_668_800},
            )
            self.assertLessEqual(max_global["value"], MAX_CONCURRENCY_GLOBAL)
            self.assertGreater(max_global["value"], 1)
            for arm in ARM_ORDER:
                self.assertLessEqual(max_by_arm[arm], MAX_CONCURRENCY_PER_ARM)
            self.assertEqual(len(list((run_dir / "raw").glob("*.sse.gz"))), 336)

            with (run_dir / "responses.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 336)
            self.assertEqual([int(row["index"]) for row in rows], list(range(1, 337)))
            self.assertTrue(all(row["error"] == "" for row in rows))
            self.assertTrue(all(row["content"] in ("甲", "乙") for row in rows))
            for arm in ARM_ORDER:
                self.assertEqual(sum(row["arm"] == arm for row in rows), 112)

            # First block (calls 1-3) is strictly one-at-a-time.
            for call_number in (1, 2, 3):
                start_pos = next(
                    i for i, e in enumerate(events)
                    if e[0] == "start" and e[1] == call_number
                )
                end_pos = next(
                    i for i, e in enumerate(events)
                    if e[0] == "end" and e[1] == call_number
                )
                if call_number > 1:
                    previous_end = next(
                        i for i, e in enumerate(events)
                        if e[0] == "end" and e[1] == call_number - 1
                    )
                    self.assertLess(previous_end, start_pos)
                self.assertLess(start_pos, end_pos)

            # Every later 3-call block fully settles before the next starts.
            for block in (2, 3, 10, 55, 111):
                low = (block - 1) * 3 + 1
                high = block * 3
                last_end = max(
                    i for i, e in enumerate(events)
                    if e[0] == "end" and low <= e[1] <= high
                )
                next_start = min(
                    i for i, e in enumerate(events)
                    if e[0] == "start" and e[1] > high
                )
                self.assertLess(last_end, next_start)

            ledger = [
                json.loads(line)
                for line in (run_dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(ledger[0]["event"], "start")
            self.assertEqual(ledger[-1]["event"], "end")
            self.assertEqual(ledger[-1]["issued"], 336)

    def test_invalid_answer_halts_after_first(self):
        def bad_transport(url, key, body):
            # Identify arm from model/params; only used after first dispatch.
            return 200, _mock_stream("flash-low", "甲。", request_id="bad-1").splitlines(keepends=True)

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs,
                bad_transport,
                self.keys,
                Path(tmp) / "run",
                run_id="unit-xmodel-invalid",
                min_interval=0.0,
            )
            self.assertEqual(summary["issued"], 1)
            self.assertEqual(summary["settled"], 1)
            self.assertEqual(summary["stop"], "invalid")
            self.assertFalse(summary["complete"])
            self.assertEqual(summary["committed_micro_cny"], 900)
            with (Path(tmp) / "run" / "responses.csv").open(encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle))
            self.assertEqual(row["error"], "invalid")

    def test_network_failure_keeps_arm_hold(self):
        def failing_transport(url, key, body):
            raise TimeoutError("offline fake timeout")

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs,
                failing_transport,
                self.keys,
                Path(tmp) / "run",
                run_id="unit-xmodel-timeout",
                min_interval=0.0,
            )
            self.assertEqual(summary["issued"], 1)
            self.assertEqual(summary["settled"], 0)
            self.assertEqual(summary["unknown"], 1)
            self.assertEqual(summary["stop"], "TimeoutError")
            self.assertEqual(summary["committed_micro_cny"], 266_240)
            self.assertEqual(
                summary["unknown_by_arm_micro_cny"]["flash-low"], 266_240
            )
            self.assertEqual(summary["unknown_by_arm_micro_cny"]["kimi-low"], 0)
            self.assertFalse(summary["complete"])

    def test_any_arm_cap_stops_whole_batch(self):
        one_call_caps = {arm: ARM_SPECS[arm]["reserve_micro"] for arm in ARM_ORDER}
        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs,
                MockTransport(delay_s=0),
                self.keys,
                Path(tmp) / "run",
                run_id="unit-xmodel-arm-cap",
                caps_micro=one_call_caps,
                min_interval=0.0,
            )
            self.assertEqual(summary["issued"], 3)
            self.assertEqual(summary["settled"], 3)
            self.assertEqual(summary["stop"], "budget_arm:flash-high")
            self.assertFalse(summary["complete"])
            self.assertEqual(
                summary["committed_by_arm_micro_cny"],
                {"flash-low": 900, "flash-high": 900, "kimi-low": 14_900},
            )

    def test_offpeak_gate_stops_after_first(self):
        times = iter(
            [
                datetime(2027, 1, 2, 10, 0, tzinfo=CST),
                datetime(2027, 1, 4, 10, 0, tzinfo=CST),
            ]
        )

        def next_time():
            return next(times, datetime(2027, 1, 4, 10, 0, tzinfo=CST))

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs,
                MockTransport(delay_s=0),
                self.keys,
                Path(tmp) / "run",
                run_id="unit-xmodel-offpeak",
                min_interval=0.0,
                now_fn=next_time,
            )
            self.assertEqual(summary["issued"], 1)
            self.assertEqual(summary["settled"], 1)
            self.assertEqual(summary["stop"], "offpeak_end")

    def test_duplicate_receipt_across_arms_keeps_unknown_hold(self):
        def transport(url, key, body):
            arm = "flash-low" if json.loads(body)["model"] == "deepseek-flash" else "kimi-low"
            raw = _mock_stream(arm, request_id="same-receipt")
            return 200, raw.splitlines(keepends=True)

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs,
                transport,
                self.keys,
                Path(tmp) / "run",
                run_id="unit-xmodel-duplicate",
                min_interval=0.0,
            )
            self.assertEqual(summary["stop"], "duplicate")
            self.assertEqual(summary["issued"], 2)
            self.assertEqual(summary["settled"], 1)
            self.assertEqual(summary["unknown"], 1)
            # First flash-low settles at 900; duplicate flash-high keeps its hold.
            self.assertEqual(summary["committed_micro_cny"], 900 + 266_240)
            self.assertEqual(
                summary["unknown_by_arm_micro_cny"]["flash-high"], 266_240
            )

    def test_start_interval_is_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            started = time.monotonic()
            summary = run_collection(
                self.jobs[:2],
                MockTransport(delay_s=0),
                self.keys,
                Path(tmp) / "run",
                run_id="unit-xmodel-spacing",
                min_interval=0.08,
            )
            elapsed = time.monotonic() - started
            self.assertTrue(summary["complete"])
            self.assertEqual(summary["issued"], 2)
            self.assertGreaterEqual(elapsed, 0.07)

    def test_mock_run_outside_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "mock-out"
            summary = mock_run(out, full=False)
            self.assertTrue(summary["complete"])
            self.assertEqual(summary["issued"], 6)
            self.assertTrue((out / "responses.csv").is_file())
            with self.assertRaises(FileExistsError):
                mock_run(out, full=False)

    def test_live_guard_refuses_without_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "live-run"
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = main(
                    [
                        "live",
                        "--run-dir",
                        str(run_dir),
                        "--run-id",
                        "unit-xmodel-guard",
                        "--confirm-live-run",
                        "NO",
                    ]
                )
            self.assertEqual(code, 2)
            self.assertIn("refused", stderr.getvalue())
            self.assertFalse(run_dir.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
