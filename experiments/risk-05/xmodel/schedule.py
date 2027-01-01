"""Offline Stage 1 scheduler and request-body hash checker for Issue #11.

This module performs no network access and contains no API client. It turns a
frozen prompt JSONL file plus a design JSON (arms, decode parameters, repeats)
into a deterministic dispatch JSONL with canonical message/body SHA-256 hashes,
and re-verifies a dispatch file against its inputs.

Prompt rows follow the frozen K568 convention:
  {"id": "...", "messages": [{"role": "system", "content": "..."},
                             {"role": "user", "content": "..."}], ...}
The canonical byte form is UTF-8 JSON with ensure_ascii=False,
separators=(",", ":"), allow_nan=False. messages_sha256 matches K568's
sha256_messages calculation.

Request-body canonical form is the body dict assembled as:
  {"model": arm["model"], "messages": prompt["messages"], **sorted(params)}
encoded with the same canonical JSON rules. No credentials or secrets belong
in the body; Stage 2 must read API keys from the environment at call time.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_PARAMS = ("temperature", "top_p")
RESERVED_BODY_KEYS = {"model", "messages"}


def canonical_bytes(obj: Any) -> bytes:
    return json.dumps(
        obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_no}: row is not an object")
            rows.append(row)
    return rows


def validate_prompt(row: dict[str, Any], source: str = "prompts") -> dict[str, Any]:
    if not isinstance(row.get("id"), str) or not row["id"].strip():
        raise ValueError(f"{source}: prompt row missing non-empty string id")
    messages = row.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError(f"{source}:{row['id']}: messages must be a non-empty list")
    for i, message in enumerate(messages):
        if not isinstance(message, dict):
            raise ValueError(f"{source}:{row['id']}: message {i} is not an object")
        if message.get("role") not in {"system", "user", "assistant"}:
            raise ValueError(f"{source}:{row['id']}: message {i} has invalid role")
        if not isinstance(message.get("content"), str) or not message["content"]:
            raise ValueError(f"{source}:{row['id']}: message {i} needs text content")
    digest = sha256_hex(canonical_bytes(messages))
    if "sha256_messages" in row and row["sha256_messages"]:
        if row["sha256_messages"] != digest:
            raise ValueError(
                f"{source}:{row['id']}: sha256_messages mismatch: "
                f"{row['sha256_messages']} != {digest}"
            )
    return row


def load_prompts(
    path: Path, selected_ids: list[str] | None = None
) -> list[dict[str, Any]]:
    rows = load_jsonl(path)
    prompts: dict[str, dict[str, Any]] = {}
    for row in rows:
        row = validate_prompt(row, str(path))
        prompt_id = row["id"]
        if prompt_id in prompts:
            raise ValueError(f"{path}: duplicate prompt id {prompt_id!r}")
        prompts[prompt_id] = row
    if selected_ids is not None:
        if not isinstance(selected_ids, list) or not selected_ids:
            raise ValueError("design prompt_ids must be a non-empty list when given")
        if len(set(selected_ids)) != len(selected_ids):
            raise ValueError("design prompt_ids contains duplicates")
        missing = [prompt_id for prompt_id in selected_ids if prompt_id not in prompts]
        if missing:
            raise ValueError(f"design prompt_ids not found in prompts: {missing[:5]}")
        selected = set(selected_ids)
        prompts = {k: v for k, v in prompts.items() if k in selected}
    if not prompts:
        raise ValueError("no prompts selected")
    return [prompts[k] for k in sorted(prompts)]


def validate_design(design: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(design, dict):
        raise ValueError("design must be a JSON object")
    if design.get("stage") != "stage1_offline":
        raise ValueError("design.stage must be 'stage1_offline' (Stage 2 is not implemented here)")
    if not isinstance(design.get("run_id"), str) or not design["run_id"].strip():
        raise ValueError("design.run_id must be a non-empty string")
    repeats = design.get("repeats", 1)
    if not isinstance(repeats, int) or isinstance(repeats, bool) or repeats < 1:
        raise ValueError("design.repeats must be a positive integer")
    arms = design.get("arms")
    if not isinstance(arms, list) or not arms:
        raise ValueError("design.arms must be a non-empty list")
    seen = set()
    for i, arm in enumerate(arms):
        if not isinstance(arm, dict):
            raise ValueError(f"design.arms[{i}] is not an object")
        name = arm.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"design.arms[{i}].name must be non-empty")
        if name in seen:
            raise ValueError(f"duplicate arm name: {name!r}")
        seen.add(name)
        if not isinstance(arm.get("model"), str) or not arm["model"].strip():
            raise ValueError(f"design.arms[{name!r}].model must be non-empty")
        params = arm.get("params")
        if not isinstance(params, dict):
            raise ValueError(f"design.arms[{name!r}].params must be an object")
        if RESERVED_BODY_KEYS & set(params):
            raise ValueError(f"design.arms[{name!r}].params must not override model/messages")
        for key in REQUIRED_PARAMS:
            if key not in params:
                raise ValueError(f"design.arms[{name!r}].params missing {key!r}")
        limit = "max_completion_tokens" if arm["model"] == "kimi-k3.1-pro" else "max_tokens"
        if set(params).intersection({"max_tokens", "max_completion_tokens"}) != {limit}:
            raise ValueError(f"design.arms[{name!r}].params must use only {limit} for the output cap")
        if type(params[limit]) is not int or params[limit] <= 0:
            raise ValueError(f"design.arms[{name!r}].params.{limit} must be a positive integer")
        if not isinstance(params["temperature"], (int, float)) or isinstance(params["temperature"], bool):
            raise ValueError(f"design.arms[{name!r}].params.temperature must be numeric")
        if not isinstance(params["top_p"], (int, float)) or isinstance(params["top_p"], bool):
            raise ValueError(f"design.arms[{name!r}].params.top_p must be numeric")
    prompt_ids = design.get("prompt_ids")
    if prompt_ids is not None:
        if not isinstance(prompt_ids, list) or not prompt_ids:
            raise ValueError("design.prompt_ids must be a non-empty list or null")
        if not all(isinstance(x, str) and x for x in prompt_ids):
            raise ValueError("design.prompt_ids entries must be non-empty strings")
        if len(set(prompt_ids)) != len(prompt_ids):
            raise ValueError("design.prompt_ids contains duplicates")
    return design


def request_body(arm: dict[str, Any], messages: list[dict[str, Any]]) -> dict[str, Any]:
    body: dict[str, Any] = {"model": arm["model"], "messages": messages}
    for key in sorted(arm["params"]):
        body[key] = arm["params"][key]
    return body


def build_schedule(
    prompts_path: Path, design_path: Path
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    design = validate_design(json.loads(design_path.read_text(encoding="utf-8")))
    prompts = load_prompts(prompts_path, design.get("prompt_ids"))
    arms = design["arms"]
    repeats = design.get("repeats", 1)
    schedule: list[dict[str, Any]] = []
    index = 0
    for arm in arms:
        for prompt in prompts:
            for repeat in range(1, repeats + 1):
                index += 1
                messages = prompt["messages"]
                body = request_body(arm, messages)
                messages_bytes = canonical_bytes(messages)
                body_bytes = canonical_bytes(body)
                schedule.append(
                    {
                        "index": index,
                        "run_id": design["run_id"],
                        "arm": arm["name"],
                        "provider_model": arm["model"],
                        "params": arm["params"],
                        "prompt_id": prompt["id"],
                        "repeat": repeat,
                        "messages_sha256": sha256_hex(messages_bytes),
                        "body_sha256": sha256_hex(body_bytes),
                        "body": body,
                    }
                )
    manifest = {
        "run_id": design["run_id"],
        "stage": design["stage"],
        "prompt_count": len(prompts),
        "arm_count": len(arms),
        "repeats": repeats,
        "planned_calls": len(schedule),
        "body_sha256_unique": len({row["body_sha256"] for row in schedule}),
        "max_output_tokens_reserved": sum(
            arm["params"].get("max_tokens", arm["params"].get("max_completion_tokens"))
            * len(prompts) * repeats for arm in arms
        ),
        "design_sha256": sha256_hex(canonical_bytes(design)),
        "prompts_file_sha256": sha256_hex(prompts_path.read_bytes()),
        "prompt_ids": [prompt["id"] for prompt in prompts],
        "arms": [arm["name"] for arm in arms],
    }
    return schedule, manifest


def write_outputs(
    schedule: list[dict[str, Any]], manifest: dict[str, Any], out_dir: Path
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    schedule_path = out_dir / "schedule.jsonl"
    with schedule_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in schedule:
            handle.write(canonical_bytes(row).decode("utf-8") + "\n")
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def verify_schedule(
    schedule_path: Path, prompts_path: Path, design_path: Path
) -> dict[str, Any]:
    design = validate_design(json.loads(design_path.read_text(encoding="utf-8")))
    expected, manifest = build_schedule(prompts_path, design_path)
    actual = load_jsonl(schedule_path)
    if len(actual) != len(expected):
        raise ValueError(f"schedule length {len(actual)} != expected {len(expected)}")
    for got, want in zip(actual, expected):
        if got != want:
            raise ValueError(
                f"schedule mismatch at index {want['index']} "
                f"(arm={want['arm']}, prompt_id={want['prompt_id']})"
            )
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prompts", type=Path, required=True)
    build.add_argument("--design", type=Path, required=True)
    build.add_argument("--out", type=Path, required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--schedule", type=Path, required=True)
    verify.add_argument("--prompts", type=Path, required=True)
    verify.add_argument("--design", type=Path, required=True)
    args = parser.parse_args(argv)

    if args.command == "build":
        schedule, manifest = build_schedule(args.prompts, args.design)
        write_outputs(schedule, manifest, args.out)
        print(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    manifest = verify_schedule(args.schedule, args.prompts, args.design)
    print(
        f"OK: schedule verified ({manifest['planned_calls']} calls, "
        f"{manifest['body_sha256_unique']} unique body hashes, "
        f"run_id={manifest['run_id']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
