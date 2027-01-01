"""Strict final-answer parser for the Stage 1 cross-model / reasoning scaffold.

No network access. The rules mirror the paper's scoring rule: only a normal
stop with exactly one allowed Chinese code (甲 or 乙) after trimming leading and
trailing whitespace is valid; everything else is missing/failed and must not be
replaced or retried silently.
"""

from __future__ import annotations

from typing import Any


ALLOWED_CODES = ("甲", "乙")


def parse_final_answer(text: Any) -> str:
    """Return 甲 or 乙, or raise ValueError for anything else."""
    if not isinstance(text, str):
        raise ValueError("response content is not text")
    trimmed = text.strip()
    if trimmed not in ALLOWED_CODES:
        raise ValueError(f"expected exactly one of 甲/乙 after trim; got {trimmed!r}")
    return trimmed


def classify_response(record: dict[str, Any]) -> dict[str, str]:
    """Classify one normalized response record.

    Expected keys (missing keys are treated as absent):
      http_status: int (optional; default 200)
      error: str | None
      finish_reason: str | None
      content: str | None

    Returns a dict with:
      state: 'valid' or 'missing'
      answer: '甲' or '乙' if valid, else ''
      reason: 'ok' or a short failure category
    """
    if not isinstance(record, dict):
        raise ValueError("record must be a dict")
    status = record.get("http_status", 200)
    if status != 200:
        return {"state": "missing", "answer": "", "reason": f"http_status:{status}"}
    if record.get("error"):
        return {"state": "missing", "answer": "", "reason": "error_field"}
    finish_reason = record.get("finish_reason")
    if finish_reason != "stop":
        return {
            "state": "missing",
            "answer": "",
            "reason": f"finish_reason:{finish_reason!r}",
        }
    content = record.get("content")
    if not isinstance(content, str):
        return {"state": "missing", "answer": "", "reason": "missing_content"}
    try:
        answer = parse_final_answer(content)
    except ValueError:
        return {"state": "missing", "answer": "", "reason": "unexpected_answer"}
    return {"state": "valid", "answer": answer, "reason": "ok"}
