"""#10 Stage 2 collector for the frozen menu-only / AB-BA pre-registration.

This module implements the paid-run collector described by README.md in this
directory.  It is deliberately explicit about the safety boundary:

* ``verify`` is completely offline and checks the frozen Stage 1 package.
* ``mock`` runs the full 672-call schedule through an in-memory SSE server; it
  never opens a socket and writes nothing outside a temporary directory.
* ``live`` is the only networked path.  It additionally requires an explicit
  ``--confirm-live-run YES`` acknowledgement, a new run directory, a protected
  API key in ``DEEPSEEK_API_KEY``, the official model preflight, and an
  off-peak dispatch window.  No live call is made by the tests or by this
  issue.

Budget accounting is intentionally conservative and integer-only.  Rates from
K568/protocol/input/rates.txt (off-peak Flash): CNY 1 / million uncached input
tokens and CNY 4 / million output tokens.  Each dispatched request first
reserves 4096 input + 65536 output tokens = 266,240 micro-CNY.  On settlement
the actual un-discounted upper bound (input + 4 * output, ignoring any cache
discount) replaces the reservation; an unresolved/failed request keeps its
full reservation.  A new request is dispatched only when the global committed
amount plus its reservation is <= 50,000,000 micro-CNY (CNY 50).
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import gzip
import hashlib
import http.client
import io
import itertools
import json
import os
import re
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = "deepseek-flash"
API_URL = "https://api.deepseek.com/chat/completions"
MODELS_URL = "https://api.deepseek.com/models"

CAP_MICRO_CNY = 50_000_000          # CNY 50.00
HOLD_MICRO_CNY = 4096 + 4 * 65536   # CNY 0.266240 per in-flight call
MAX_CONCURRENCY = 4
MIN_START_INTERVAL_S = 3.2
PLANNED_CALLS = 672
ROUND_ONE_CALLS = 336

CST = timezone(timedelta(hours=8))
_FORBIDDEN_DELTA_KEYS = ("tool_calls", "function_call", "annotations", "citations")
_SECRET_RE = re.compile(rb"sk-[A-Za-z0-9._-]{16,}")
_KEY_RE = re.compile(r"sk-[A-Za-z0-9_-]{20,150}")


class CollectorError(Exception):
    """A protected-stop condition with a stable short code."""

    def __init__(self, kind: str, http: int | None = None):
        super().__init__(kind)
        self.kind = kind
        self.http = http


def canonical_bytes(obj: Any) -> bytes:
    return json.dumps(
        obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def sha256_hex(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def now_cst() -> datetime:
    return datetime.now(CST)


def is_off_peak(when: datetime, holidays: Iterable[str] = ()) -> bool:
    """Return True inside DeepSeek's documented off-peak rate window.

    Rates archive (2026-12-29): Beijing time Monday-Friday, excluding Chinese
    statutory holidays, 09:00-12:00 and 14:00-18:00 are peak.  All other times
    are off-peak.  Because no authoritative 2027 holiday calendar is bundled,
    weekdays are treated conservatively as non-holidays unless the caller
    explicitly supplies ISO dates in ``holidays``; this can only block some
    valid holiday dispatch, never allow peak dispatch.
    """
    if when.tzinfo is None:
        raise ValueError("time must be timezone-aware")
    local = when.astimezone(CST)
    if local.date().isoformat() in set(holidays):
        return True
    if local.weekday() >= 5:
        return True
    minute = local.hour * 60 + local.minute
    peak = (9 * 60 <= minute < 12 * 60) or (14 * 60 <= minute < 18 * 60)
    return not peak


def verify_freeze() -> None:
    """Check every file listed in the Stage 1 freeze.sha256 manifest."""
    freeze = HERE / "freeze.sha256"
    if not freeze.is_file():
        raise CollectorError("freeze_missing")
    for line_no, raw in enumerate(freeze.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            expected, rel = raw.split(None, 1)
        except ValueError as exc:
            raise CollectorError("freeze_format") from exc
        path = (HERE / rel.strip()).resolve()
        if not path.is_file():
            raise CollectorError(f"freeze_missing:{rel.strip()}")
        if sha256_hex(path.read_bytes()) != expected:
            raise CollectorError(f"freeze_mismatch:{rel.strip()}")


def build_jobs() -> list[dict[str, Any]]:
    """Verify the frozen Stage 1 design and materialize all 672 requests."""
    if not __debug__:
        raise CollectorError("requires_non_optimized_python")
    verify_freeze()
    with contextlib.redirect_stdout(io.StringIO()):
        import validate as stage1_validate

        prompts = stage1_validate.load(HERE / "prompts.jsonl")
        plan = stage1_validate.load(HERE / "plan.jsonl")
        params = json.loads((HERE / "params.json").read_text(encoding="utf-8"))
        stage1_validate.validate(prompts, plan, params)

    if len(plan) != PLANNED_CALLS or len(prompts) != 352:
        raise CollectorError("schedule_shape")
    if params.get("model") != MODEL or params.get("stream") is not True:
        raise CollectorError("params")
    if params.get("stream_options", {}).get("include_usage") is not True:
        raise CollectorError("params")
    bank = {row["id"]: row for row in prompts}
    jobs: list[dict[str, Any]] = []
    for pos, row in enumerate(plan, 1):
        prompt = bank[row["id"]]
        body: dict[str, Any] = {"model": params["model"], "messages": prompt["messages"]}
        for key in sorted(params):
            if key != "model":
                body[key] = params[key]
        body_bytes = canonical_bytes(body)
        digest = sha256_hex(body_bytes)
        if (
            row["index"] != pos
            or digest != row["body_sha256"]
            or len(body_bytes) >= 4096
        ):
            raise CollectorError(f"plan_hash:{pos}")
        jobs.append(
            {
                "index": pos,
                "id": row["id"],
                "round": row["round"],
                "body_sha256": digest,
                "body_bytes": body_bytes,
            }
        )
    if any(job["round"] != (1 if i < ROUND_ONE_CALLS else 2) for i, job in enumerate(jobs)):
        raise CollectorError("round_shape")
    return jobs


class Budget:
    """Integer micro-CNY budget with per-request holds and unresolved holds."""

    def __init__(self, cap_micro: int = CAP_MICRO_CNY, hold_micro: int = HOLD_MICRO_CNY):
        if not isinstance(cap_micro, int) or isinstance(cap_micro, bool) or cap_micro <= 0:
            raise ValueError("cap_micro must be a positive integer")
        if not isinstance(hold_micro, int) or isinstance(hold_micro, bool) or hold_micro <= 0:
            raise ValueError("hold_micro must be a positive integer")
        self.cap_micro = cap_micro
        self.hold_micro = hold_micro
        self.committed_micro = 0
        self.held_micro = 0
        self.unknown_micro = 0
        self.peak_micro = 0
        self.reserved_count = 0
        self.settled_count = 0
        self.unknown_count = 0

    def can_reserve(self) -> bool:
        return self.committed_micro + self.hold_micro <= self.cap_micro

    def reserve(self) -> None:
        if not self.can_reserve():
            raise CollectorError("budget")
        self.committed_micro += self.hold_micro
        self.held_micro += self.hold_micro
        self.peak_micro = max(self.peak_micro, self.committed_micro)
        self.reserved_count += 1

    def settle(self, actual_upper_micro: int) -> None:
        if (
            not isinstance(actual_upper_micro, int)
            or isinstance(actual_upper_micro, bool)
            or actual_upper_micro < 0
            or actual_upper_micro > self.hold_micro
        ):
            raise CollectorError("cost")
        if self.held_micro < self.hold_micro:
            raise CollectorError("budget_state")
        self.held_micro -= self.hold_micro
        self.committed_micro += actual_upper_micro - self.hold_micro
        self.settled_count += 1

    def mark_unknown(self) -> None:
        if self.held_micro < self.hold_micro:
            raise CollectorError("budget_state")
        self.held_micro -= self.hold_micro
        # The reservation remains committed forever.  It is never refunded by
        # a retry or by a later successful call.
        self.unknown_micro += self.hold_micro
        self.unknown_count += 1


class StreamTransport:
    """Minimal no-redirect streaming HTTP transport used only by ``live``."""

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args: Any, **kwargs: Any) -> None:
            return None

    def __call__(self, url: str, api_key: str, body: bytes) -> tuple[int, Iterable[bytes]]:
        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": "Bearer " + api_key,
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            },
            method="POST",
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), self._NoRedirect)
        try:
            response = opener.open(request, timeout=420)
        except urllib.error.HTTPError as exc:
            try:
                raw = exc.read()
            finally:
                exc.close()
            return exc.code, raw.splitlines(keepends=True)
        if response.status != 200:
            try:
                raw = response.read()
            finally:
                response.close()
            return response.status, raw.splitlines(keepends=True)

        def lines() -> Iterable[bytes]:
            with response:
                while True:
                    line = response.readline()
                    if not line:
                        break
                    yield line

        return response.status, lines()


def _usage_int(value: Any) -> bool:
    return type(value) is int


def parse_sse(raw: bytes, expected_model: str = MODEL) -> dict[str, Any]:
    """Strictly parse one DeepSeek SSE stream without repairing bad output."""
    seen_records: set[str] = set()
    models: set[str] = set()
    answers: list[str] = []
    finishes: list[str] = []
    usages: list[dict[str, Any]] = []
    done = False

    for raw_line in raw.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(b":"):
            continue
        if done or not line.startswith(b"data:"):
            raise CollectorError("stream")
        payload = line[5:].strip()
        if payload == b"[DONE]":
            done = True
            continue
        try:
            event = json.loads(payload)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CollectorError("stream") from exc
        if not isinstance(event, dict):
            raise CollectorError("stream")
        if event.get("error"):
            raise CollectorError("error")
        event_id = event.get("id")
        if event_id:
            if not isinstance(event_id, str):
                raise CollectorError("stream")
            seen_records.add(sha256_hex(event_id.encode("utf-8")))
        event_model = event.get("model")
        if event_model:
            if not isinstance(event_model, str):
                raise CollectorError("model")
            models.add(event_model)
        usage = event.get("usage")
        if usage:
            if not isinstance(usage, dict):
                raise CollectorError("usage")
            usages.append(usage)
        choices = event.get("choices", [])
        if choices is None:
            choices = []
        if not isinstance(choices, list):
            raise CollectorError("choices")
        for choice in choices:
            if not isinstance(choice, dict):
                raise CollectorError("choices")
            if choice.get("index") != 0 or choice.get("error"):
                raise CollectorError("choices")
            delta = choice.get("delta") or {}
            if not isinstance(delta, dict):
                raise CollectorError("choices")
            if any(delta.get(key) for key in _FORBIDDEN_DELTA_KEYS):
                raise CollectorError("tool")
            content = delta.get("content")
            if content is not None and not isinstance(content, str):
                raise CollectorError("choices")
            answers.append(content or "")
            finish_reason = choice.get("finish_reason")
            if finish_reason:
                if not isinstance(finish_reason, str):
                    raise CollectorError("choices")
                finishes.append(finish_reason)

    if models != {expected_model}:
        raise CollectorError("model")
    if len(seen_records) != 1 or len(usages) != 1:
        raise CollectorError("missing_usage_or_id")

    usage = usages[0]
    try:
        prompt_tokens = usage["prompt_tokens"]
        completion_tokens = usage["completion_tokens"]
        cached = usage["prompt_cache_hit_tokens"]
        details = usage["completion_tokens_details"]
        if not isinstance(details, dict):
            raise CollectorError("usage")
        reasoning = details["reasoning_tokens"]
        total = usage["total_tokens"]
    except (KeyError, TypeError) as exc:
        raise CollectorError("usage") from exc

    if not all(
        _usage_int(value)
        for value in (prompt_tokens, completion_tokens, cached, reasoning, total)
    ):
        raise CollectorError("usage")
    if not (
        0 < prompt_tokens <= 4096
        and 0 < completion_tokens <= 65536
        and 0 <= cached <= prompt_tokens
        and 0 <= reasoning <= completion_tokens
        and total == prompt_tokens + completion_tokens
    ):
        raise CollectorError("usage")
    server_tools = usage.get("server_tool_use") or {}
    if not isinstance(server_tools, dict) or any(server_tools.values()):
        raise CollectorError("tool")

    answer = "".join(answers)
    if done and finishes == ["stop"] and answer.strip() in ("甲", "乙"):
        issue = ""
    elif "length" in finishes:
        issue = "length"
    elif not done:
        issue = "stream"
    else:
        issue = "invalid"

    return {
        "input": prompt_tokens,
        "output": completion_tokens,
        "cached": cached,
        "thinking": reasoning,
        "upper_micro": prompt_tokens + 4 * completion_tokens,
        "estimate_nano": 1000 * (prompt_tokens + 4 * completion_tokens) - 980 * cached,
        "receipt": next(iter(seen_records)),
        "finish": finishes[0] if len(finishes) == 1 else "unknown",
        "answer": answer,
        "issue": issue,
    }


def _privacy_ok(raw: bytes, api_key: str) -> bool:
    if api_key and api_key.encode("utf-8") in raw:
        return False
    return _SECRET_RE.search(raw) is None


_RETRYABLE_COLLECTOR_KINDS = ("missing_usage_or_id", "stream", "timeout")
_RETRYABLE_HTTP_STATUSES = (429, 500, 502, 503, 504)


def _is_retryable_transport_error(exc: BaseException) -> bool:
    if isinstance(exc, CollectorError):
        if exc.kind in _RETRYABLE_COLLECTOR_KINDS:
            return True
        if exc.kind == "http" and exc.http in _RETRYABLE_HTTP_STATUSES:
            return True
        return False
    return isinstance(
        exc,
        (urllib.error.URLError, TimeoutError, ConnectionError, OSError, http.client.HTTPException),
    )


def send_one(
    job: dict[str, Any],
    transport: Callable[[str, str, bytes], tuple[int, Iterable[bytes]]],
    api_key: str,
    run_dir: Path,
    *,
    transport_retries: int = 0,
    retry_backoff_s: float = 10.0,
) -> dict[str, Any]:
    """Execute one already-reserved transport call and archive sanitized SSE.

    Only pure transport drops (broken/incomplete SSE, socket reset, timeout, or
    transient HTTP 429/5xx) are retried when ``transport_retries > 0``. Privacy,
    model, tool, usage, cost, duplicate, archive, and HTTP 4xx errors never retry.
    """
    max_attempts = max(0, int(transport_retries)) + 1
    parsed: dict[str, Any] | None = None
    raw_bytes = b""
    used_attempt = 1
    for attempt in range(1, max_attempts + 1):
        try:
            status, lines = transport(API_URL, api_key, job["body_bytes"])
            raw = bytearray()
            started = time.monotonic()
            for line in lines:
                if isinstance(line, str):
                    line = line.encode("utf-8")
                if not isinstance(line, (bytes, bytearray)):
                    raise CollectorError("stream")
                raw.extend(line)
                if time.monotonic() - started > 1500:
                    raise CollectorError("timeout")
                if len(raw) > 120_000_000:
                    raise CollectorError("stream")
                if line.strip() in (b"data: [DONE]", b"data:[DONE]"):
                    break
            if status != 200:
                raise CollectorError("http", http=status)
            raw_bytes = bytes(raw)
            if not _privacy_ok(raw_bytes, api_key):
                raise CollectorError("privacy")
            parsed = parse_sse(raw_bytes)
            used_attempt = attempt
            break
        except BaseException as exc:
            if attempt < max_attempts and _is_retryable_transport_error(exc):
                if retry_backoff_s > 0:
                    time.sleep(retry_backoff_s)
                continue
            raise
    assert parsed is not None
    destination = run_dir / "raw" / f"{job['index']:04d}.sse.gz"
    packed = gzip.compress(raw_bytes, compresslevel=4, mtime=0)
    with destination.open("xb") as handle:
        handle.write(packed)
        handle.flush()
        os.fsync(handle.fileno())
    if gzip.decompress(destination.read_bytes()) != raw_bytes:
        raise CollectorError("archive")
    return {**parsed, "raw_sha": sha256_hex(destination.read_bytes()), "attempts": used_attempt}


def _append_jsonl(path: Path, event: dict[str, Any]) -> None:
    with path.open("ab") as handle:
        handle.write(canonical_bytes(event) + b"\n")
        handle.flush()
        os.fsync(handle.fileno())


def run_collection(
    jobs: list[dict[str, Any]],
    transport: Callable[[str, str, bytes], tuple[int, Iterable[bytes]]],
    api_key: str,
    run_dir: Path,
    *,
    run_id: str,
    cap_micro: int = CAP_MICRO_CNY,
    max_workers: int = MAX_CONCURRENCY,
    min_interval: float = MIN_START_INTERVAL_S,
    now_fn: Callable[[], datetime] = now_cst,
    verbose: bool = False,
    resume: bool = False,
    transport_retries: int = 0,
    retry_backoff_s: float = 10.0,
) -> dict[str, Any]:
    """Run one immutable dispatch plan with protected stops.

    When ``resume=True``, valid prior ``settle`` entries in ``ledger.jsonl`` are
    reloaded (and prior ``unsettled`` holds remain conservatively charged against
    the cap), and only unsettled/unissued positions are dispatched.
    """
    if max_workers < 1:
        raise ValueError("max_workers must be positive")
    ledger_path = run_dir / "ledger.jsonl"
    budget = Budget(cap_micro)
    pending: dict[Any, dict[str, Any]] = {}
    receipts: set[str] = set()
    results: dict[int, dict[str, Any]] = {}
    stop = ""
    issued = 0
    settled = 0
    last_start: float | None = None
    current_round: int | None = None
    already_settled = 0

    if resume:
        if not run_dir.is_dir() or not ledger_path.is_file():
            raise CollectorError("resume_missing")
        raw_dir = run_dir / "raw"
        raw_dir.mkdir(exist_ok=True)
        job_by_index = {job["index"]: job for job in jobs}
        for raw_line in ledger_path.read_text(encoding="utf-8").splitlines():
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            ev = json.loads(raw_line)
            kind = ev.get("event")
            if kind == "settle" and ev.get("issue", "") == "":
                idx = int(ev["index"])
                if idx in results or idx not in job_by_index:
                    continue
                results[idx] = {
                    "index": idx,
                    "body_sha256": job_by_index[idx]["body_sha256"],
                    "http_status": "200",
                    "finish_reason": ev["finish"],
                    "error": "",
                    "content": ev["answer"],
                }
                if ev.get("receipt"):
                    receipts.add(ev["receipt"])
                budget.committed_micro += int(ev["upper_micro_cny"])
                budget.settled_count += 1
                settled += 1
            elif kind == "unsettled":
                hold_prev = int(ev.get("reserved_micro_cny", HOLD_MICRO_CNY))
                budget.committed_micro += hold_prev
                budget.unknown_micro += hold_prev
                budget.unknown_count += 1
        budget.peak_micro = max(budget.peak_micro, budget.committed_micro)
        already_settled = len(results)
        issued = already_settled
        jobs_to_run = [job for job in jobs if job["index"] not in results]
        current_round = jobs_to_run[0]["round"] if jobs_to_run else None
        _append_jsonl(
            ledger_path,
            {
                "event": "resume",
                "run_id": run_id,
                "already_settled": already_settled,
                "remaining": len(jobs_to_run),
                "prior_committed_micro_cny": budget.committed_micro,
                "prior_unknown_count": budget.unknown_count,
                "transport_retries": transport_retries,
            },
        )
    else:
        run_dir.mkdir(parents=True, exist_ok=False)
        raw_dir = run_dir / "raw"
        raw_dir.mkdir()
        jobs_to_run = list(jobs)
        _append_jsonl(
            ledger_path,
            {
                "event": "start",
                "run_id": run_id,
                "planned": len(jobs),
                "cap_micro_cny": cap_micro,
                "hold_micro_cny": HOLD_MICRO_CNY,
                "freeze_sha256": sha256_hex((HERE / "freeze.sha256").read_bytes())
                if (HERE / "freeze.sha256").is_file()
                else None,
                "plan_sha256": sha256_hex((HERE / "plan.jsonl").read_bytes())
                if (HERE / "plan.jsonl").is_file()
                else None,
            },
        )

    def problem(reason: str) -> None:
        nonlocal stop
        if not stop:
            stop = reason

    def settle(done_futures: Iterable[Any]) -> None:
        nonlocal settled
        for future in done_futures:
            job = pending.pop(future)
            try:
                result = future.result()
                if result["receipt"] in receipts:
                    raise CollectorError("duplicate")
                if not (0 <= result["upper_micro"] <= HOLD_MICRO_CNY):
                    raise CollectorError("cost")
            except CollectorError as exc:
                if isinstance(exc, CollectorError):
                    kind = exc.kind
                    http = exc.http
                else:  # pragma: no cover - kept defensive
                    kind, http = "error", None
                budget.mark_unknown()
                problem(kind)
                _append_jsonl(
                    ledger_path,
                    {
                        "event": "unsettled",
                        "index": job["index"],
                        "error": kind,
                        "http": http,
                        "reserved_micro_cny": HOLD_MICRO_CNY,
                    },
                )
                if verbose:
                    print("protected_stop", job["index"], kind, http, flush=True)
                continue
            except BaseException as exc:  # transport/worker failures are protected stops
                kind = type(exc).__name__
                budget.mark_unknown()
                problem(kind)
                _append_jsonl(
                    ledger_path,
                    {
                        "event": "unsettled",
                        "index": job["index"],
                        "error": kind,
                        "http": None,
                        "reserved_micro_cny": HOLD_MICRO_CNY,
                    },
                )
                if verbose:
                    print("protected_stop", job["index"], kind, flush=True)
                continue

            receipts.add(result["receipt"])
            budget.settle(result["upper_micro"])
            settled += 1
            record = {
                "index": job["index"],
                "body_sha256": job["body_sha256"],
                "http_status": "200",
                "finish_reason": result["finish"],
                "error": result["issue"],
                "content": result["answer"],
            }
            results[job["index"]] = record
            _append_jsonl(
                ledger_path,
                {
                    "event": "settle",
                    "index": job["index"],
                    "input": result["input"],
                    "output": result["output"],
                    "cached": result["cached"],
                    "thinking": result["thinking"],
                    "upper_micro_cny": result["upper_micro"],
                    "estimate_nano_cny": result["estimate_nano"],
                    "receipt": result["receipt"],
                    "finish": result["finish"],
                    "answer": result["answer"],
                    "issue": result["issue"],
                    "raw_sha": result["raw_sha"],
                },
            )
            if result["issue"]:
                problem(result["issue"])
            if verbose and (settled == 1 or settled % 10 == 0 or result["issue"]):
                print(
                    run_id,
                    "issued",
                    issued,
                    "settled",
                    settled,
                    "committed_micro",
                    budget.committed_micro,
                    "issue",
                    result["issue"],
                    flush=True,
                )

    def drain_pending() -> None:
        while pending:
            done_futures, _ = wait(pending, return_when=FIRST_COMPLETED)
            settle(done_futures)

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        pos = 0
        while pos < len(jobs_to_run):
            done_futures = [future for future in pending if future.done()]
            if done_futures:
                settle(done_futures)
            if stop:
                break

            job = jobs_to_run[pos]
            if pending and current_round is not None and job["round"] != current_round:
                # Clear every in-flight call of the previous round before the
                # next round begins.
                while pending:
                    done_futures, _ = wait(pending, return_when=FIRST_COMPLETED)
                    settle(done_futures)
                if stop:
                    break

            # The first call must settle before any concurrency is opened.
            if already_settled == 0 and issued == 1 and pending:
                while pending:
                    done_futures, _ = wait(pending, return_when=FIRST_COMPLETED)
                    settle(done_futures)
                if stop:
                    break
                continue

            if len(pending) >= max_workers:
                done_futures, _ = wait(pending, return_when=FIRST_COMPLETED)
                settle(done_futures)
                continue

            if last_start is not None:
                delay = last_start + min_interval - time.monotonic()
                if delay > 0:
                    if pending:
                        done_futures, _ = wait(
                            pending, timeout=delay, return_when=FIRST_COMPLETED
                        )
                        settle(done_futures)
                    else:
                        time.sleep(delay)
                    continue

            if not is_off_peak(now_fn()):
                problem("offpeak_end")
                break
            if not budget.can_reserve():
                problem("budget")
                break

            _append_jsonl(
                ledger_path,
                {
                    "event": "reserve",
                    "index": job["index"],
                    "id": job["id"],
                    "round": job["round"],
                    "body_sha256": job["body_sha256"],
                    "hold_micro_cny": HOLD_MICRO_CNY,
                },
            )
            budget.reserve()
            future = pool.submit(
                send_one,
                job,
                transport,
                api_key,
                run_dir,
                transport_retries=transport_retries,
                retry_backoff_s=retry_backoff_s,
            )
            pending[future] = job
            issued += 1
            pos += 1
            current_round = job["round"]
            last_start = time.monotonic()

        # Always settle/account for calls already in flight; never discard or
        # refund their reservations on a protected stop.
        drain_pending()

    stop_reason = stop or ("complete" if len(results) == len(jobs) else "halt")
    all_valid = (
        stop_reason == "complete"
        and len(results) == len(jobs)
        and all(row["error"] == "" for row in results.values())
    )

    csv_path = run_dir / "responses.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "index",
                "body_sha256",
                "http_status",
                "finish_reason",
                "error",
                "content",
            ],
            lineterminator="\n",
        )
        writer.writeheader()
        for index in sorted(results):
            writer.writerow(results[index])

    summary = {
        "run_id": run_id,
        "issued": issued,
        "settled": settled,
        "unknown": budget.unknown_count,
        "planned": len(jobs),
        "stop": stop_reason,
        "complete": bool(all_valid),
        "committed_micro_cny": budget.committed_micro,
        "committed_cny": budget.committed_micro / 1_000_000,
        "cap_micro_cny": budget.cap_micro,
        "cap_cny": budget.cap_micro / 1_000_000,
        "peak_micro_cny": budget.peak_micro,
        "held_micro_cny": budget.held_micro,
        "unknown_micro_cny": budget.unknown_micro,
        "responses_csv": str(csv_path),
    }
    _append_jsonl(ledger_path, {"event": "end", **summary})
    if verbose:
        print(json.dumps(summary, ensure_ascii=False, sort_keys=True), flush=True)
    return summary


def _mock_stream(
    answer: str = "甲",
    *,
    request_id: str = "mock-request",
    prompt_tokens: int = 100,
    completion_tokens: int = 200,
    cached: int = 0,
    reasoning: int = 50,
    finish: str = "stop",
    model: str = MODEL,
) -> bytes:
    def event(payload: dict[str, Any]) -> bytes:
        return b"data: " + canonical_bytes(payload) + b"\n\n"

    chunks = [
        {
            "id": request_id,
            "model": model,
            "choices": [
                {"index": 0, "delta": {"content": answer}, "finish_reason": None}
            ],
        },
        {
            "id": request_id,
            "model": model,
            "choices": [{"index": 0, "delta": {}, "finish_reason": finish}],
        },
        {
            "id": request_id,
            "model": model,
            "choices": [],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "prompt_cache_hit_tokens": cached,
                "prompt_cache_miss_tokens": prompt_tokens - cached,
                "completion_tokens_details": {"reasoning_tokens": reasoning},
                "total_tokens": prompt_tokens + completion_tokens,
            },
        },
    ]
    return b"".join(event(chunk) for chunk in chunks) + b"data: [DONE]\n\n"


class MockTransport:
    """In-memory deterministic SSE transport for offline end-to-end tests."""

    def __init__(
        self,
        *,
        delay_s: float = 0.001,
        on_start: Callable[[int, dict[str, Any]], None] | None = None,
        on_end: Callable[[int, dict[str, Any]], None] | None = None,
    ):
        self.delay_s = delay_s
        self.on_start = on_start
        self.on_end = on_end
        self._counter = itertools.count(1)
        self._lock = threading.Lock()
        self.calls = 0
        self.active = 0
        self.max_active = 0

    def __call__(self, url: str, api_key: str, body: bytes) -> tuple[int, Iterable[bytes]]:
        if url != API_URL:
            raise AssertionError("mock transport only accepts the expected endpoint")
        request_body = json.loads(body)
        if request_body.get("model") != MODEL:
            raise AssertionError("unexpected model")
        with self._lock:
            number = next(self._counter)
            self.calls += 1
            call_number = self.calls
            self.active += 1
            self.max_active = max(self.max_active, self.active)
        payload = {"index": call_number, "body_sha256": sha256_hex(body)}
        if self.on_start:
            self.on_start(call_number, payload)
        try:
            if self.delay_s:
                time.sleep(self.delay_s)
            raw = _mock_stream(request_id=f"mock-{number}")
            return 200, raw.splitlines(keepends=True)
        finally:
            with self._lock:
                self.active -= 1
            if self.on_end:
                self.on_end(call_number, payload)


def mock_run(out_dir: Path | None = None, *, full: bool = True) -> dict[str, Any]:
    """Run the offline mock through the same collector code path as live."""
    jobs = build_jobs()
    if not full:
        jobs = jobs[:12]
    mock_now = lambda: datetime(2027, 1, 2, 12, 0, tzinfo=CST)
    if out_dir is None:
        with tempfile.TemporaryDirectory(prefix="menu-only-mock-") as tmp:
            return run_collection(
                jobs,
                MockTransport(),
                "mock-not-a-secret",
                Path(tmp) / "run",
                run_id="mock-stage2-20270102",
                min_interval=0.0,
                now_fn=mock_now,
            )
    destination = out_dir
    if destination.exists():
        raise FileExistsError(destination)
    return run_collection(
        jobs,
        MockTransport(),
        "mock-not-a-secret",
        destination,
        run_id="mock-stage2-20270102",
        min_interval=0.0,
        now_fn=mock_now,
    )


def preflight_models(api_key: str) -> None:
    """Live-only: verify the official model mapping without sending a chat."""
    request = urllib.request.Request(
        MODELS_URL,
        headers={"Authorization": "Bearer " + api_key, "Accept": "application/json"},
        method="GET",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), StreamTransport._NoRedirect)
    try:
        with opener.open(request, timeout=35) as response:
            if response.status != 200:
                raise CollectorError("live_preflight")
            payload = json.load(response)
    except Exception as exc:
        raise CollectorError("live_preflight") from exc
    model_ids = {row.get("id") for row in payload.get("data", []) if isinstance(row, dict)}
    if MODEL not in model_ids:
        raise CollectorError("live_preflight")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify", help="offline verification of the frozen 672-call plan")
    mock_parser = sub.add_parser("mock", help="offline full-schedule mock run")
    mock_parser.add_argument("--out", type=Path, help="optional new output directory")
    live_parser = sub.add_parser("live", help="networked paid run (requires explicit acknowledgement)")
    live_parser.add_argument("--run-dir", type=Path, required=True)
    live_parser.add_argument("--run-id", required=True)
    live_parser.add_argument("--confirm-live-run", required=True)
    live_parser.add_argument("--resume", action="store_true", help="resume blind from existing ledger.jsonl")
    live_parser.add_argument("--transport-retries", type=int, default=2, help="retries for pure network/stream drops")
    args = parser.parse_args(argv)

    if args.command == "verify":
        jobs = build_jobs()
        print(
            f"OK: {len(jobs)} frozen calls, {ROUND_ONE_CALLS}+{len(jobs) - ROUND_ONE_CALLS} rounds, "
            f"cap={CAP_MICRO_CNY / 1_000_000:.2f} CNY, hold={HOLD_MICRO_CNY / 1_000_000:.6f} CNY"
        )
        return 0

    if args.command == "mock":
        try:
            summary = mock_run(args.out)
        except (CollectorError, FileExistsError) as exc:
            print("MOCK FAILED:", exc, file=sys.stderr)
            return 1
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if summary["complete"] else 1

    if args.confirm_live_run != "YES":
        print("live refused: pass --confirm-live-run YES after written CEO/PM authorization", file=sys.stderr)
        return 2
    if not args.run_id.strip():
        print("live refused: non-empty --run-id required", file=sys.stderr)
        return 2
    if args.resume:
        if not args.run_dir.is_dir() or not (args.run_dir / "ledger.jsonl").is_file():
            print("live refused: --resume requires existing run directory with ledger.jsonl", file=sys.stderr)
            return 2
    elif args.run_dir.exists():
        print("live refused: run directory already exists", file=sys.stderr)
        return 2
    if not is_off_peak(now_cst()):
        print("live refused: outside DeepSeek off-peak window", file=sys.stderr)
        return 2
    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not _KEY_RE.fullmatch(api_key):
        print("live refused: missing or malformed DEEPSEEK_API_KEY", file=sys.stderr)
        return 2
    try:
        jobs = build_jobs()
        preflight_models(api_key)
    except CollectorError as exc:
        print("live refused:", exc.kind, file=sys.stderr)
        return 2
    summary = run_collection(
        jobs,
        StreamTransport(),
        api_key,
        args.run_dir,
        run_id=args.run_id,
        verbose=True,
        resume=args.resume,
        transport_retries=args.transport_retries,
    )
    return 0 if summary["complete"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
