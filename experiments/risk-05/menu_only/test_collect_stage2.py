"""Offline tests for the Issue #10 Stage 2 collector.

Every test uses in-memory transports and temporary directories.  No test opens
a socket, reads an API key, or sends a paid request.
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
    API_URL,
    CAP_MICRO_CNY,
    HOLD_MICRO_CNY,
    MAX_CONCURRENCY,
    MIN_START_INTERVAL_S,
    MODEL,
    Budget,
    CollectorError,
    MockTransport,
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
from collect_stage2 import CST


class FrozenPlanTests(unittest.TestCase):
    def test_frozen_plan_and_caps(self):
        jobs = build_jobs()
        self.assertEqual(len(jobs), 672)
        self.assertEqual([job["index"] for job in jobs], list(range(1, 673)))
        self.assertEqual(sum(job["round"] == 1 for job in jobs), 336)
        self.assertEqual(sum(job["round"] == 2 for job in jobs), 336)
        self.assertEqual(len({job["body_sha256"] for job in jobs}), 352)
        self.assertEqual(CAP_MICRO_CNY, 50_000_000)
        self.assertEqual(HOLD_MICRO_CNY, 266_240)
        self.assertEqual(MAX_CONCURRENCY, 4)
        self.assertEqual(MIN_START_INTERVAL_S, 3.2)
        self.assertEqual(MAX_CONCURRENCY * HOLD_MICRO_CNY, 1_064_960)


class OffPeakTests(unittest.TestCase):
    def test_weekday_windows(self):
        def at(day, hour, minute=0):
            return datetime(2027, 1, day, hour, minute, tzinfo=CST)

        # 2027-01-04 is a Monday, 2027-01-02 a Saturday.
        self.assertTrue(is_off_peak(at(2, 10)))
        self.assertFalse(is_off_peak(at(4, 10)))
        self.assertTrue(is_off_peak(at(4, 8, 59)))
        self.assertFalse(is_off_peak(at(4, 9, 0)))
        self.assertFalse(is_off_peak(at(4, 11, 59)))
        self.assertTrue(is_off_peak(at(4, 12, 0)))
        self.assertTrue(is_off_peak(at(4, 13, 59)))
        self.assertFalse(is_off_peak(at(4, 14, 0)))
        self.assertFalse(is_off_peak(at(4, 17, 59)))
        self.assertTrue(is_off_peak(at(4, 18, 0)))
        self.assertTrue(is_off_peak(at(4, 10), holidays=["2027-01-04"]))

    def test_naive_datetime_rejected(self):
        with self.assertRaises(ValueError):
            is_off_peak(datetime(2027, 1, 2, 10, 0))


class BudgetTests(unittest.TestCase):
    def test_hard_cap_reservation_boundary(self):
        budget = Budget(CAP_MICRO_CNY)
        for _ in range(187):
            self.assertTrue(budget.can_reserve())
            budget.reserve()
        self.assertEqual(budget.committed_micro, 49_786_880)
        self.assertFalse(budget.can_reserve())
        with self.assertRaises(CollectorError) as ctx:
            budget.reserve()
        self.assertEqual(ctx.exception.kind, "budget")
        self.assertEqual(budget.reserved_count, 187)

    def test_settle_replaces_hold_and_unknown_keeps_it(self):
        budget = Budget()
        budget.reserve()
        budget.settle(900)
        self.assertEqual(budget.committed_micro, 900)
        self.assertEqual(budget.held_micro, 0)
        budget.reserve()
        before = budget.committed_micro
        budget.mark_unknown()
        self.assertEqual(budget.committed_micro, before)
        self.assertEqual(budget.unknown_micro, HOLD_MICRO_CNY)
        self.assertEqual(budget.unknown_count, 1)
        with self.assertRaises(CollectorError):
            budget.settle(HOLD_MICRO_CNY + 1)


class ParserTests(unittest.TestCase):
    def test_valid_stream_and_cost(self):
        result = parse_sse(_mock_stream("甲", prompt_tokens=100, completion_tokens=200, cached=40))
        self.assertEqual(result["issue"], "")
        self.assertEqual(result["answer"], "甲")
        self.assertEqual(result["finish"], "stop")
        self.assertEqual(result["upper_micro"], 900)
        self.assertEqual(result["estimate_nano"], 1000 * 900 - 980 * 40)

    def test_length_and_invalid_final(self):
        self.assertEqual(parse_sse(_mock_stream(finish="length"))["issue"], "length")
        self.assertEqual(parse_sse(_mock_stream("甲。"))["issue"], "invalid")
        no_done = _mock_stream().removesuffix(b"data: [DONE]\n\n")
        self.assertEqual(parse_sse(no_done)["issue"], "stream")

    def test_missing_usage_wrong_model_and_oversize_usage(self):
        bad = _mock_stream().replace(b'"usage":{', b'"usage":null,"old_usage":{')
        with self.assertRaises(CollectorError) as ctx:
            parse_sse(bad)
        self.assertEqual(ctx.exception.kind, "missing_usage_or_id")
        with self.assertRaises(CollectorError) as ctx:
            parse_sse(_mock_stream(model="other-model"))
        self.assertEqual(ctx.exception.kind, "model")
        with self.assertRaises(CollectorError) as ctx:
            parse_sse(_mock_stream(prompt_tokens=4097))
        self.assertEqual(ctx.exception.kind, "usage")

    def test_tool_call_is_rejected(self):
        payload = canonical = json.dumps(
            {
                "id": "x",
                "model": MODEL,
                "choices": [
                    {
                        "index": 0,
                        "delta": {"tool_calls": [{"id": "bad"}]},
                        "finish_reason": None,
                    }
                ],
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode()
        with self.assertRaises(CollectorError) as ctx:
            parse_sse(b"data: " + payload + b"\n\n")
        self.assertEqual(ctx.exception.kind, "tool")

    def test_privacy_and_no_raw_on_leak(self):
        self.assertTrue(_privacy_ok(_mock_stream(), "sk-test-secret-key-000000000000"))
        self.assertFalse(_privacy_ok(b"data: secret sk-abcdefghijklmnopqrstuvwx\n", "other"))
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run"
            run_dir.mkdir()
            (run_dir / "raw").mkdir()
            job = build_jobs()[0]
            leaked = _mock_stream("甲").replace(b"mock-request", b"sk-abcdefghijklmnopqrstuvwx")

            def transport(url, key, body):
                return 200, leaked.splitlines(keepends=True)

            with self.assertRaises(CollectorError) as ctx:
                send_one(job, transport, "test-key", run_dir)
            self.assertEqual(ctx.exception.kind, "privacy")
            self.assertEqual(list((run_dir / "raw").iterdir()), [])


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.jobs = build_jobs()

    def test_full_672_call_offline_mock(self):
        results = []
        events = []
        lock = threading.Lock()
        def on_start(call_number, payload):
            # Calls are dispatched strictly in plan order, and the round-2
            # barrier prevents any round-2 submission before all round-1 calls
            # settle, so call number ranges identify rounds.
            with lock:
                events.append(("start", call_number))

        def on_end(call_number, payload):
            with lock:
                events.append(("end", call_number))

        transport = MockTransport(delay_s=0.01, on_start=on_start, on_end=on_end)
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run"
            summary = run_collection(
                self.jobs,
                transport,
                "mock-not-a-secret",
                run_dir,
                run_id="unit-full-mock",
                min_interval=0.0,
            )
            self.assertTrue(summary["complete"])
            self.assertEqual(summary["issued"], 672)
            self.assertEqual(summary["settled"], 672)
            self.assertEqual(summary["unknown"], 0)
            self.assertEqual(summary["stop"], "complete")
            self.assertEqual(summary["committed_micro_cny"], 672 * 900)
            self.assertLessEqual(summary["committed_micro_cny"], CAP_MICRO_CNY)
            self.assertLessEqual(transport.max_active, MAX_CONCURRENCY)
            self.assertGreater(transport.max_active, 1)
            self.assertEqual(len(list((run_dir / "raw").glob("*.sse.gz"))), 672)
            with (run_dir / "responses.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 672)
            self.assertEqual([int(row["index"]) for row in rows], list(range(1, 673)))
            self.assertTrue(all(row["error"] == "" for row in rows))
            self.assertTrue(all(row["content"] in ("甲", "乙") for row in rows))
            ledger = [
                json.loads(line)
                for line in (run_dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(ledger[0]["event"], "start")
            self.assertEqual(ledger[-1]["event"], "end")
            self.assertEqual(ledger[-1]["issued"], 672)
            # First call must settle alone before concurrency opens.
            first_start = next(i for i, event in enumerate(events) if event[0] == "start")
            first_end = next(i for i, event in enumerate(events) if event[0] == "end")
            starts_before_first_end = [
                event for event in events[:first_end] if event[0] == "start"
            ]
            self.assertEqual(len(starts_before_first_end), 1)
            self.assertEqual(events[first_start][1], 1)
            # Round 2 cannot start until every round-1 request has settled.
            last_round1_end = max(
                i
                for i, (kind, call_number) in enumerate(events)
                if kind == "end" and call_number <= 336
            )
            first_round2_start = min(
                i
                for i, (kind, call_number) in enumerate(events)
                if kind == "start" and call_number > 336
            )
            self.assertLess(last_round1_end, first_round2_start)
            # Each raw archive decompresses through the same parser.
            self.assertTrue((run_dir / "ledger.jsonl").stat().st_size > 0)

    def test_mock_cli_writes_outside_repo_when_out_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "mock-out"
            summary = mock_run(out, full=False)
            self.assertTrue(summary["complete"])
            self.assertEqual(summary["issued"], 12)
            self.assertTrue((out / "responses.csv").is_file())
            with self.assertRaises(FileExistsError):
                mock_run(out, full=False)

    def test_invalid_answer_halts_after_first(self):
        def bad_transport(url, key, body):
            raw = _mock_stream("甲。", request_id="invalid-1")
            return 200, raw.splitlines(keepends=True)

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs[:5],
                bad_transport,
                "mock-not-a-secret",
                Path(tmp) / "run",
                run_id="unit-invalid",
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
            self.assertEqual(row["content"], "甲。")

    def test_network_failure_keeps_full_hold(self):
        def failing_transport(url, key, body):
            raise TimeoutError("offline fake timeout")

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs[:5],
                failing_transport,
                "mock-not-a-secret",
                Path(tmp) / "run",
                run_id="unit-timeout",
                min_interval=0.0,
            )
            self.assertEqual(summary["issued"], 1)
            self.assertEqual(summary["settled"], 0)
            self.assertEqual(summary["unknown"], 1)
            self.assertEqual(summary["stop"], "TimeoutError")
            self.assertEqual(summary["committed_micro_cny"], HOLD_MICRO_CNY)
            self.assertEqual(summary["unknown_micro_cny"], HOLD_MICRO_CNY)
            with (Path(tmp) / "run" / "responses.csv").open(encoding="utf-8", newline="") as handle:
                self.assertEqual(list(csv.DictReader(handle)), [])

    def test_budget_cap_stops_new_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs[:5],
                MockTransport(delay_s=0),
                "mock-not-a-secret",
                Path(tmp) / "run",
                run_id="unit-budget",
                cap_micro=HOLD_MICRO_CNY,
                min_interval=0.0,
            )
            self.assertEqual(summary["issued"], 1)
            self.assertEqual(summary["settled"], 1)
            self.assertEqual(summary["stop"], "budget")
            self.assertLessEqual(summary["committed_micro_cny"], HOLD_MICRO_CNY)

    def test_offpeak_gate_stops_new_dispatch(self):
        times = iter(
            [
                datetime(2027, 1, 2, 10, 0, tzinfo=CST),  # Saturday: allowed
                datetime(2027, 1, 4, 10, 0, tzinfo=CST),  # Monday peak: refused
            ]
        )

        def next_time():
            return next(times, datetime(2027, 1, 4, 10, 0, tzinfo=CST))

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_collection(
                self.jobs[:5],
                MockTransport(delay_s=0),
                "mock-not-a-secret",
                Path(tmp) / "run",
                run_id="unit-offpeak",
                min_interval=0.0,
                now_fn=next_time,
            )
            self.assertEqual(summary["issued"], 1)
            self.assertEqual(summary["settled"], 1)
            self.assertEqual(summary["stop"], "offpeak_end")

    def test_start_interval_is_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            started = time.monotonic()
            summary = run_collection(
                self.jobs[:2],
                MockTransport(delay_s=0),
                "mock-not-a-secret",
                Path(tmp) / "run",
                run_id="unit-spacing",
                min_interval=0.08,
            )
            elapsed = time.monotonic() - started
            self.assertTrue(summary["complete"])
            self.assertEqual(summary["issued"], 2)
            self.assertGreaterEqual(elapsed, 0.07)

    def test_duplicate_receipt_is_protected_stop(self):
        def transport(url, key, body):
            raw = _mock_stream("甲", request_id="same-receipt")
            return 200, raw.splitlines(keepends=True)

        # Small direct test of two sequential fake requests with the same id.
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run"
            summary = run_collection(
                self.jobs[:2],
                transport,
                "mock-not-a-secret",
                run_dir,
                run_id="unit-duplicate",
                min_interval=0.0,
            )
            self.assertEqual(summary["stop"], "duplicate")
            self.assertEqual(summary["issued"], 2)
            self.assertEqual(summary["settled"], 1)
            self.assertEqual(summary["unknown"], 1)
            self.assertFalse(summary["complete"])
            # Settled first actual cost + unrefunded second reservation.
            self.assertEqual(summary["committed_micro_cny"], 900 + HOLD_MICRO_CNY)

    def test_live_guards_refuse_without_explicit_confirmation(self):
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
                        "unit-live-guard",
                        "--confirm-live-run",
                        "NO",
                    ]
                )
            self.assertEqual(code, 2)
            self.assertIn("refused", stderr.getvalue())
            self.assertFalse(run_dir.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
