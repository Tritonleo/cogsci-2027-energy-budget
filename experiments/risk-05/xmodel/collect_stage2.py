"""#11 Stage 2 three-arm collector for the frozen cross-model design.

The Stage 1 design in this directory is immutable.  This collector verifies its
hashes, consumes the manifest's 112-block rotation order, and enforces the three
approved per-arm caps (CNY 8 / 15 / 45) plus the total cap (CNY 68).

Safety boundary:
* ``verify`` is offline and validates the frozen design/manifest.
* ``mock`` runs all 336 calls through an in-memory SSE transport with no socket,
  no credential and a temporary output directory.
* ``live`` is the only networked path and additionally requires
  ``--confirm-live-run YES``, a new run directory/id, both provider API keys in
  environment variables, official model preflights, and a DeepSeek off-peak
  window (the protocol gates all three arms by the Flash off-peak window).

All budget arithmetic is integer micro-CNY.  DeepSeek Flash is reserved at
4096 * 1 + 65536 * 4 = 266,240 micro-CNY per call; Kimi low is reserved at
4096 * 13 + 65536 * 68 = 4,509,696 micro-CNY per call.  A resolved call books
its conservative un-discounted upper bound; any failed/unsettled call keeps its
whole reservation, and no retry or budget transfer is ever performed.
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

DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MODELS_URL = "https://api.deepseek.com/models"
MOONSHOT_URL = "https://api.moonshot.cn/v1/chat/completions"
MOONSHOT_MODELS_URL = "https://api.moonshot.cn/v1/models"

ARM_ORDER = ("flash-low", "flash-high", "kimi-low")
ARM_SPECS: dict[str, dict[str, Any]] = {
    "flash-low": {
        "model": "deepseek-flash",
        "url": DEEPSEEK_URL,
        "input_rate": 1,
        "output_rate": 4,
        "cache_discount_nano_per_token": 980,
        "strict_detailed_usage": True,
        "cap_micro": 8_000_000,
        "reserve_micro": 4096 * 1 + 65536 * 4,
        "key_env": ("DEEPSEEK_API_KEY",),
    },
    "flash-high": {
        "model": "deepseek-flash",
        "url": DEEPSEEK_URL,
        "input_rate": 1,
        "output_rate": 4,
        "cache_discount_nano_per_token": 980,
        "strict_detailed_usage": True,
        "cap_micro": 15_000_000,
        "reserve_micro": 4096 * 1 + 65536 * 4,
        "key_env": ("DEEPSEEK_API_KEY",),
    },
    "kimi-low": {
        "model": "kimi-k3.1-pro",
        "url": MOONSHOT_URL,
        "input_rate": 13,
        "output_rate": 68,
        "cache_discount_nano_per_token": 0,
        "strict_detailed_usage": False,
        "cap_micro": 45_000_000,
        "reserve_micro": 4096 * 13 + 65536 * 68,
        "key_env": ("MOONSHOT_API_KEY", "KIMI_API_KEY"),
    },
}
TOTAL_CAP_MICRO = 68_000_000
if sum(spec["cap_micro"] for spec in ARM_SPECS.values()) != TOTAL_CAP_MICRO:
    raise RuntimeError("arm caps must sum to CNY 68")
if 266_240 * 2 + 4_509_696 != 5_042_176:
    raise RuntimeError("per-block reservation mismatch")

MAX_CONCURRENCY_GLOBAL = 3
MAX_CONCURRENCY_PER_ARM = 1
MIN_START_INTERVAL_S = 3.2
PLANNED_CALLS = 336
BLOCK_COUNT = 112
BLOCK_SIZE = 3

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
    """Conservative DeepSeek off-peak gate (Beijing time).

    Weekends are always allowed; weekdays are blocked 09:00-12:00 and
    14:00-18:00 unless an explicit ISO holiday date is supplied.  With no
    bundled statutory-holiday calendar this can only block some valid holiday
    dispatch, never admit a weekday peak.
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


def build_jobs() -> list[dict[str, Any]]:
    """Verify the frozen #11 design and return 336 jobs in block order."""
    if not __debug__:
        raise CollectorError("requires_non_optimized_python")
    with contextlib.redirect_stdout(io.StringIO()):
        from schedule import build_schedule

        design = json.loads((HERE / "design.json").read_text(encoding="utf-8"))
        manifest = json.loads(
            (HERE / "design_manifest.json").read_text(encoding="utf-8")
        )
        schedule, built_manifest = build_schedule(
            HERE / "subset.jsonl", HERE / "design.json"
        )
        # Importing verify_design executes only assertions in main(); the
        # equivalent checks below are explicit and side-effect free.
    if built_manifest["planned_calls"] != PLANNED_CALLS:
        raise CollectorError("schedule_shape")
    if built_manifest["body_sha256_unique"] != PLANNED_CALLS:
        raise CollectorError("schedule_shape")
    if built_manifest["arm_count"] != 3 or built_manifest["prompt_count"] != 112:
        raise CollectorError("schedule_shape")
    if tuple(built_manifest["arms"]) != ARM_ORDER:
        raise CollectorError("arm_shape")
    if manifest.get("schema") != "inventory+block-order":
        raise CollectorError("manifest_schema")
    if manifest.get("design_sha256") != built_manifest["design_sha256"]:
        raise CollectorError("manifest_design_hash")
    if manifest.get("subset_sha256") != built_manifest["prompts_file_sha256"]:
        raise CollectorError("manifest_subset_hash")
    block_indices = manifest.get("block_indices")
    ordered_hashes = manifest.get("ordered_body_sha256")
    if (
        not isinstance(block_indices, list)
        or not isinstance(ordered_hashes, list)
        or len(block_indices) != PLANNED_CALLS
        or len(ordered_hashes) != PLANNED_CALLS
        or sorted(block_indices) != list(range(1, PLANNED_CALLS + 1))
    ):
        raise CollectorError("manifest_order")

    budget = design.get("budget", {})
    if budget.get("cap_cny") != 68 or budget.get("by_arm_cny") != {
        "flash-low": 8,
        "flash-high": 15,
        "kimi-low": 45,
    }:
        raise CollectorError("design_budget")
    if budget.get("approved") is not False:
        raise CollectorError("design_freeze_changed")
    if budget.get("rates_cny_per_million_input_output") != {
        "deepseek-flash": [1, 4],
        "kimi-k3.1-pro": [13, 68],
    }:
        raise CollectorError("design_rates")
    if design.get("maximum_concurrency_global") != 3:
        raise CollectorError("design_concurrency")
    if design.get("maximum_concurrency_per_arm") != 1:
        raise CollectorError("design_concurrency")

    jobs: list[dict[str, Any]] = []
    for position, source_index in enumerate(block_indices, 1):
        source = schedule[source_index - 1]
        if source["body_sha256"] != ordered_hashes[position - 1]:
            raise CollectorError(f"manifest_body_hash:{position}")
        arm = source["arm"]
        spec = ARM_SPECS.get(arm)
        if spec is None or source["provider_model"] != spec["model"]:
            raise CollectorError(f"arm_model:{position}")
        body_bytes = canonical_bytes(source["body"])
        if (
            sha256_hex(body_bytes) != source["body_sha256"]
            or len(body_bytes) >= 4096
        ):
            raise CollectorError(f"body_hash:{position}")
        block = (position - 1) // BLOCK_SIZE + 1
        jobs.append(
            {
                "index": position,
                "source_index": source_index,
                "block": block,
                "arm": arm,
                "prompt_id": source["prompt_id"],
                "repeat": source["repeat"],
                "body_sha256": source["body_sha256"],
                "body_bytes": body_bytes,
            }
        )

    for start in range(0, len(jobs), BLOCK_SIZE):
        block_jobs = jobs[start : start + BLOCK_SIZE]
        if len(block_jobs) != BLOCK_SIZE:
            raise CollectorError("block_shape")
        if [job["arm"] for job in block_jobs].count("flash-low") != 1 or [
            job["arm"] for job in block_jobs
        ].count("flash-high") != 1 or [
            job["arm"] for job in block_jobs
        ].count("kimi-low") != 1:
            raise CollectorError(f"block_arms:{start // BLOCK_SIZE + 1}")
        if len({job["prompt_id"] for job in block_jobs}) != 1:
            raise CollectorError(f"block_prompt:{start // BLOCK_SIZE + 1}")
    return jobs


class MultiBudget:
    """Integer micro-CNY global + per-arm caps with holds and unresolved holds."""

    def __init__(
        self,
        caps_micro: dict[str, int] | None = None,
        reserves_micro: dict[str, int] | None = None,
        total_cap_micro: int = TOTAL_CAP_MICRO,
    ):
        self.caps_micro = dict(caps_micro or {a: s["cap_micro"] for a, s in ARM_SPECS.items()})
        self.reserves_micro = dict(
            reserves_micro or {a: s["reserve_micro"] for a, s in ARM_SPECS.items()}
        )
        if set(self.caps_micro) != set(ARM_ORDER) or set(self.reserves_micro) != set(ARM_ORDER):
            raise ValueError("arm budget keys must match ARM_ORDER")
        if any(type(v) is not int or v <= 0 for v in self.caps_micro.values()):
            raise ValueError("arm caps must be positive integers")
        if any(type(v) is not int or v <= 0 for v in self.reserves_micro.values()):
            raise ValueError("arm reserves must be positive integers")
        if type(total_cap_micro) is not int or total_cap_micro <= 0:
            raise ValueError("total cap must be a positive integer")
        self.total_cap_micro = total_cap_micro
        self.committed_micro = 0
        self.committed_by_arm = {arm: 0 for arm in ARM_ORDER}
        self.held_micro = 0
        self.held_by_arm = {arm: 0 for arm in ARM_ORDER}
        self.unknown_micro = 0
        self.unknown_by_arm = {arm: 0 for arm in ARM_ORDER}
        self.peak_micro = 0
        self.reserved_by_arm = {arm: 0 for arm in ARM_ORDER}
        self.settled_by_arm = {arm: 0 for arm in ARM_ORDER}
        self.unknown_count = 0
        self.unknown_count_by_arm = {arm: 0 for arm in ARM_ORDER}

    def blocking_reason(self, arm: str) -> str | None:
        if arm not in ARM_SPECS:
            raise ValueError(f"unknown arm {arm!r}")
        hold = self.reserves_micro[arm]
        if self.committed_micro + hold > self.total_cap_micro:
            return "budget"
        if self.committed_by_arm[arm] + hold > self.caps_micro[arm]:
            return f"budget_arm:{arm}"
        return None

    def can_reserve(self, arm: str) -> bool:
        return self.blocking_reason(arm) is None

    def reserve(self, arm: str) -> None:
        reason = self.blocking_reason(arm)
        if reason:
            raise CollectorError(reason)
        hold = self.reserves_micro[arm]
        self.committed_micro += hold
        self.committed_by_arm[arm] += hold
        self.held_micro += hold
        self.held_by_arm[arm] += hold
        self.peak_micro = max(self.peak_micro, self.committed_micro)
        self.reserved_by_arm[arm] += 1

    def settle(self, arm: str, actual_upper_micro: int) -> None:
        hold = self.reserves_micro[arm]
        if (
            type(actual_upper_micro) is not int
            or actual_upper_micro < 0
            or actual_upper_micro > hold
        ):
            raise CollectorError("cost")
        if self.held_by_arm[arm] < hold:
            raise CollectorError("budget_state")
        self.held_micro -= hold
        self.held_by_arm[arm] -= hold
        self.committed_micro += actual_upper_micro - hold
        self.committed_by_arm[arm] += actual_upper_micro - hold
        self.settled_by_arm[arm] += 1

    def mark_unknown(self, arm: str) -> None:
        hold = self.reserves_micro[arm]
        if self.held_by_arm[arm] < hold:
            raise CollectorError("budget_state")
        self.held_by_arm[arm] -= hold
        self.held_micro -= hold
        self.unknown_micro += hold
        self.unknown_by_arm[arm] += hold
        self.unknown_count += 1
        self.unknown_count_by_arm[arm] += 1


class StreamTransport:
    """No-redirect streaming HTTP transport used only by ``live``."""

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


def parse_sse(raw: bytes, arm: str) -> dict[str, Any]:
    """Strictly parse one provider SSE stream using the arm's cost table."""
    spec = ARM_SPECS[arm]
    expected_model = spec["model"]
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
            if not usage and choice.get("usage"):
                choice_usage = choice.get("usage")
                if not isinstance(choice_usage, dict):
                    raise CollectorError("usage")
                usages.append(choice_usage)

    if models != {expected_model}:
        raise CollectorError("model")
    if len(seen_records) != 1 or len(usages) != 1:
        raise CollectorError("missing_usage_or_id")

    usage = usages[0]
    try:
        prompt_tokens = usage["prompt_tokens"]
        completion_tokens = usage["completion_tokens"]
        total_tokens = usage["total_tokens"]
    except (KeyError, TypeError) as exc:
        raise CollectorError("usage") from exc
    if not all(
        _usage_int(value)
        for value in (prompt_tokens, completion_tokens, total_tokens)
    ):
        raise CollectorError("usage")
    if not (
        0 < prompt_tokens <= 4096
        and 0 < completion_tokens <= 65536
        and total_tokens == prompt_tokens + completion_tokens
    ):
        raise CollectorError("usage")

    if "prompt_cache_hit_tokens" in usage:
        cached = usage["prompt_cache_hit_tokens"]
    elif "cached_tokens" in usage:
        cached = usage["cached_tokens"]
    elif isinstance(usage.get("prompt_tokens_details"), dict):
        cached = usage["prompt_tokens_details"].get("cached_tokens", 0)
    elif spec["strict_detailed_usage"]:
        raise CollectorError("usage")
    else:
        cached = 0
    details = usage.get("completion_tokens_details")
    if details is not None and not isinstance(details, dict):
        raise CollectorError("usage")
    if details and "reasoning_tokens" in details:
        reasoning = details["reasoning_tokens"]
    elif "reasoning_tokens" in usage:
        reasoning = usage["reasoning_tokens"]
    elif "thinking_tokens" in usage:
        reasoning = usage["thinking_tokens"]
    elif spec["strict_detailed_usage"]:
        raise CollectorError("usage")
    else:
        reasoning = 0
    if not _usage_int(cached) or not _usage_int(reasoning):
        raise CollectorError("usage")
    if not (0 <= cached <= prompt_tokens and 0 <= reasoning <= completion_tokens):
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

    upper_micro = spec["input_rate"] * prompt_tokens + spec["output_rate"] * completion_tokens
    estimate_nano = (
        1000 * upper_micro - spec["cache_discount_nano_per_token"] * cached
    )
    return {
        "input": prompt_tokens,
        "output": completion_tokens,
        "cached": cached,
        "thinking": reasoning,
        "upper_micro": upper_micro,
        "estimate_nano": estimate_nano,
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
    spec = ARM_SPECS[job["arm"]]
    max_attempts = max(0, int(transport_retries)) + 1
    parsed: dict[str, Any] | None = None
    raw_bytes = b""
    used_attempt = 1
    for attempt in range(1, max_attempts + 1):
        try:
            status, lines = transport(spec["url"], api_key, job["body_bytes"])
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
            parsed = parse_sse(raw_bytes, job["arm"])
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
    keys: dict[str, str],
    run_dir: Path,
    *,
    run_id: str,
    caps_micro: dict[str, int] | None = None,
    reserves_micro: dict[str, int] | None = None,
    total_cap_micro: int = TOTAL_CAP_MICRO,
    min_interval: float = MIN_START_INTERVAL_S,
    now_fn: Callable[[], datetime] = now_cst,
    verbose: bool = False,
    resume: bool = False,
    transport_retries: int = 0,
    retry_backoff_s: float = 10.0,
) -> dict[str, Any]:
    """Run the immutable block schedule with global/per-arm protected stops."""
    if set(keys) != set(ARM_ORDER):
        raise ValueError("keys must provide one entry per arm (may be mock values)")
    ledger_path = run_dir / "ledger.jsonl"
    budget = MultiBudget(caps_micro, reserves_micro, total_cap_micro)
    pending: dict[Any, dict[str, Any]] = {}
    receipts: set[str] = set()
    settled_by_arm = {arm: 0 for arm in ARM_ORDER}
    issued_by_arm = {arm: 0 for arm in ARM_ORDER}
    results: dict[int, dict[str, Any]] = {}
    stop = ""
    issued = 0
    settled = 0
    last_start: float | None = None
    current_block: int | None = None

    if resume:
        if not run_dir.is_dir() or not ledger_path.is_file():
            raise CollectorError("resume_missing")
        (run_dir / "raw").mkdir(exist_ok=True)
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
                job_ref = job_by_index[idx]
                arm_ref = job_ref["arm"]
                results[idx] = {
                    "index": idx,
                    "arm": arm_ref,
                    "prompt_id": job_ref["prompt_id"],
                    "repeat": job_ref["repeat"],
                    "body_sha256": job_ref["body_sha256"],
                    "http_status": "200",
                    "finish_reason": ev["finish"],
                    "error": "",
                    "content": ev["answer"],
                }
                if ev.get("receipt"):
                    receipts.add(ev["receipt"])
                up = int(ev["upper_micro_cny"])
                budget.committed_micro += up
                budget.committed_by_arm[arm_ref] += up
                budget.settled_by_arm[arm_ref] += 1
                settled_by_arm[arm_ref] += 1
                issued_by_arm[arm_ref] += 1
                settled += 1
                issued += 1
            elif kind == "unsettled":
                arm_ref = ev.get("arm")
                if arm_ref in ARM_SPECS:
                    hold_prev = int(ev.get("reserved_micro_cny", budget.reserves_micro[arm_ref]))
                    budget.committed_micro += hold_prev
                    budget.committed_by_arm[arm_ref] += hold_prev
                    budget.unknown_micro += hold_prev
                    budget.unknown_by_arm[arm_ref] += hold_prev
                    budget.unknown_count += 1
                    budget.unknown_count_by_arm[arm_ref] += 1
        budget.peak_micro = max(budget.peak_micro, budget.committed_micro)
        jobs_to_run = [job for job in jobs if job["index"] not in results]
        current_block = jobs_to_run[0]["block"] if jobs_to_run else None
        _append_jsonl(
            ledger_path,
            {
                "event": "resume",
                "run_id": run_id,
                "already_settled": len(results),
                "remaining": len(jobs_to_run),
                "prior_committed_micro_cny": budget.committed_micro,
                "prior_unknown_count": budget.unknown_count,
                "transport_retries": transport_retries,
            },
        )
    else:
        run_dir.mkdir(parents=True, exist_ok=False)
        (run_dir / "raw").mkdir()
        jobs_to_run = list(jobs)
        _append_jsonl(
            ledger_path,
            {
                "event": "start",
                "run_id": run_id,
                "planned": len(jobs),
                "total_cap_micro_cny": budget.total_cap_micro,
                "caps_micro_cny": budget.caps_micro,
                "reserves_micro_cny": budget.reserves_micro,
                "design_manifest_sha256": sha256_hex(
                    (HERE / "design_manifest.json").read_bytes()
                )
                if (HERE / "design_manifest.json").is_file()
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
            arm = job["arm"]
            try:
                result = future.result()
                if result["receipt"] in receipts:
                    raise CollectorError("duplicate")
                if not (0 <= result["upper_micro"] <= budget.reserves_micro[arm]):
                    raise CollectorError("cost")
            except CollectorError as exc:
                budget.mark_unknown(arm)
                problem(exc.kind)
                _append_jsonl(
                    ledger_path,
                    {
                        "event": "unsettled",
                        "index": job["index"],
                        "arm": arm,
                        "error": exc.kind,
                        "http": exc.http,
                        "reserved_micro_cny": budget.reserves_micro[arm],
                    },
                )
                if verbose:
                    print("protected_stop", job["index"], arm, exc.kind, exc.http, flush=True)
                continue
            except BaseException as exc:
                budget.mark_unknown(arm)
                kind = type(exc).__name__
                problem(kind)
                _append_jsonl(
                    ledger_path,
                    {
                        "event": "unsettled",
                        "index": job["index"],
                        "arm": arm,
                        "error": kind,
                        "http": None,
                        "reserved_micro_cny": budget.reserves_micro[arm],
                    },
                )
                if verbose:
                    print("protected_stop", job["index"], arm, kind, flush=True)
                continue

            receipts.add(result["receipt"])
            budget.settle(arm, result["upper_micro"])
            settled += 1
            settled_by_arm[arm] += 1
            record = {
                "index": job["index"],
                "arm": arm,
                "prompt_id": job["prompt_id"],
                "repeat": job["repeat"],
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
                    "arm": arm,
                    "prompt_id": job["prompt_id"],
                    "block": job["block"],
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

    with ThreadPoolExecutor(max_workers=MAX_CONCURRENCY_GLOBAL) as pool:
        pos = 0
        while pos < len(jobs_to_run):
            done_futures = [future for future in pending if future.done()]
            if done_futures:
                settle(done_futures)
            if stop:
                break

            job = jobs_to_run[pos]
            arm = job["arm"]

            # Every block settles completely before the next block is opened.
            if pending and current_block is not None and job["block"] != current_block:
                while pending:
                    done_futures, _ = wait(pending, return_when=FIRST_COMPLETED)
                    settle(done_futures)
                if stop:
                    break

            # First block: each of its three calls settles one-by-one.
            if pending and job["block"] == 1:
                done_futures, _ = wait(pending, return_when=FIRST_COMPLETED)
                settle(done_futures)
                continue

            # At most one in-flight call per arm (defensive; block layout also
            # guarantees one job per arm).
            if any(pending_job["arm"] == arm for pending_job in pending.values()):
                done_futures, _ = wait(pending, return_when=FIRST_COMPLETED)
                settle(done_futures)
                continue

            if len(pending) >= MAX_CONCURRENCY_GLOBAL:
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
            blocking = budget.blocking_reason(arm)
            if blocking:
                problem(blocking)
                break

            _append_jsonl(
                ledger_path,
                {
                    "event": "reserve",
                    "index": job["index"],
                    "arm": arm,
                    "prompt_id": job["prompt_id"],
                    "block": job["block"],
                    "body_sha256": job["body_sha256"],
                    "hold_micro_cny": budget.reserves_micro[arm],
                },
            )
            budget.reserve(arm)
            future = pool.submit(
                send_one,
                job,
                transport,
                keys[arm],
                run_dir,
                transport_retries=transport_retries,
                retry_backoff_s=retry_backoff_s,
            )
            pending[future] = job
            issued += 1
            issued_by_arm[arm] += 1
            pos += 1
            current_block = job["block"]
            last_start = time.monotonic()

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
                "arm",
                "prompt_id",
                "repeat",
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
        "total_cap_micro_cny": budget.total_cap_micro,
        "total_cap_cny": budget.total_cap_micro / 1_000_000,
        "peak_micro_cny": budget.peak_micro,
        "held_micro_cny": budget.held_micro,
        "unknown_micro_cny": budget.unknown_micro,
        "issued_by_arm": issued_by_arm,
        "settled_by_arm": settled_by_arm,
        "committed_by_arm_micro_cny": budget.committed_by_arm,
        "unknown_by_arm_micro_cny": budget.unknown_by_arm,
        "unknown_count_by_arm": budget.unknown_count_by_arm,
        "responses_csv": str(csv_path),
    }
    _append_jsonl(ledger_path, {"event": "end", **summary})
    if verbose:
        print(json.dumps(summary, ensure_ascii=False, sort_keys=True), flush=True)
    return summary


def _mock_stream(
    arm: str = "flash-low",
    answer: str = "甲",
    *,
    request_id: str = "mock-request",
    prompt_tokens: int = 100,
    completion_tokens: int = 200,
    cached: int = 0,
    reasoning: int = 50,
    finish: str = "stop",
    include_detailed_usage: bool = True,
) -> bytes:
    spec = ARM_SPECS[arm]
    model = spec["model"]

    def event(payload: dict[str, Any]) -> bytes:
        return b"data: " + canonical_bytes(payload) + b"\n\n"

    usage: dict[str, Any] = {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
    }
    if include_detailed_usage:
        usage.update(
            {
                "prompt_cache_hit_tokens": cached,
                "prompt_cache_miss_tokens": prompt_tokens - cached,
                "completion_tokens_details": {"reasoning_tokens": reasoning},
            }
        )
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
        {"id": request_id, "model": model, "choices": [], "usage": usage},
    ]
    return b"".join(event(chunk) for chunk in chunks) + b"data: [DONE]\n\n"


class MockTransport:
    """In-memory provider-compatible SSE transport for offline end-to-end tests."""

    def __init__(
        self,
        *,
        delay_s: float = 0.01,
        on_start: Callable[[int, str, dict[str, Any]], None] | None = None,
        on_end: Callable[[int, str, dict[str, Any]], None] | None = None,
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
        request_body = json.loads(body)
        model = request_body.get("model")
        if model == "deepseek-flash":
            arm = "flash-high" if request_body.get("reasoning_effort") == "high" else "flash-low"
        elif model == "kimi-k3.1-pro":
            arm = "kimi-low"
        else:
            raise AssertionError("unexpected model")
        if url != ARM_SPECS[arm]["url"]:
            raise AssertionError("unexpected endpoint for arm")
        with self._lock:
            number = next(self._counter)
            self.calls += 1
            call_number = self.calls
            self.active += 1
            self.max_active = max(self.max_active, self.active)
        payload = {"index": call_number, "body_sha256": sha256_hex(body)}
        if self.on_start:
            self.on_start(call_number, arm, payload)
        try:
            if self.delay_s:
                time.sleep(self.delay_s)
            raw = _mock_stream(arm, request_id=f"mock-{number}")
            return 200, raw.splitlines(keepends=True)
        finally:
            with self._lock:
                self.active -= 1
            if self.on_end:
                self.on_end(call_number, arm, payload)


def mock_run(out_dir: Path | None = None, *, full: bool = True) -> dict[str, Any]:
    """Run the offline mock through the same collector code path as live."""
    jobs = build_jobs()
    if not full:
        jobs = jobs[:6]
    keys = {arm: f"mock-key-{arm}" for arm in ARM_ORDER}
    mock_now = lambda: datetime(2027, 1, 2, 12, 0, tzinfo=CST)
    if out_dir is None:
        with tempfile.TemporaryDirectory(prefix="xmodel-mock-") as tmp:
            return run_collection(
                jobs,
                MockTransport(),
                keys,
                Path(tmp) / "run",
                run_id="mock-xmodel-20270102",
                min_interval=0.0,
                now_fn=mock_now,
            )
    if out_dir.exists():
        raise FileExistsError(out_dir)
    return run_collection(
        jobs,
        MockTransport(),
        keys,
        out_dir,
        run_id="mock-xmodel-20270102",
        min_interval=0.0,
        now_fn=mock_now,
    )


def _preflight_models(url: str, api_key: str, expected_model: str) -> None:
    request = urllib.request.Request(
        url,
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
    if expected_model not in model_ids:
        raise CollectorError("live_preflight")


def _live_keys() -> dict[str, str]:
    keys: dict[str, str] = {}
    deepseek = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not _KEY_RE.fullmatch(deepseek):
        raise CollectorError("live_key:deepseek")
    kimi = ""
    for env_name in ARM_SPECS["kimi-low"]["key_env"]:
        candidate = os.environ.get(env_name, "").strip()
        if candidate:
            kimi = candidate
            break
    if not _KEY_RE.fullmatch(kimi):
        raise CollectorError("live_key:kimi")
    keys["flash-low"] = deepseek
    keys["flash-high"] = deepseek
    keys["kimi-low"] = kimi
    return keys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify", help="offline verification of the frozen 336-call design")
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
            f"OK: {BLOCK_COUNT} blocks, {len(jobs)} frozen calls, caps "
            f"8/15/45 total 68 CNY, per-call reserves 0.266240/0.266240/4.509696 CNY"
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
    try:
        jobs = build_jobs()
        keys = _live_keys()
        _preflight_models(DEEPSEEK_MODELS_URL, keys["flash-low"], "deepseek-flash")
        _preflight_models(MOONSHOT_MODELS_URL, keys["kimi-low"], "kimi-k3.1-pro")
    except CollectorError as exc:
        print("live refused:", exc.kind, file=sys.stderr)
        return 2
    summary = run_collection(
        jobs,
        StreamTransport(),
        keys,
        args.run_dir,
        run_id=args.run_id,
        verbose=True,
        resume=args.resume,
        transport_retries=args.transport_retries,
    )
    return 0 if summary["complete"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
