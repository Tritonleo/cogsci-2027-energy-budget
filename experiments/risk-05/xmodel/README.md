# Cross-model / reasoning-effort Stage 1 engineering scaffold (Issue #11)

This directory is the **DeepSeek 4.1 engineering part** of Issue #11: pure-offline scheduling, prompt/body SHA-256 verification and strict final-answer parsing tests. It contains **no network client, no API key handling and no Stage 2 collection code**.

## Review snapshot

The proposed [Stage 1 protocol](PROTOCOL.md) uses [design.json](design.json) and [subset.jsonl](subset.jsonl). Validate the inventory and matched block order with `python3 -B verify_design.py`. No Stage 2 execution is authorized.

## Boundary of responsibility

- **DeepSeek 4.1 (this directory, ¥0):** deterministic scheduler, request-body hash checker, strict parser and unit tests.
- **GPT-6 / Codex (Stage 1 design submitted for review):** the compact Stage 1 design — final prompt subset / comparison arms, the second frontier-model family, aligned decode settings (`temperature`, `top_p`, `max_tokens`, reasoning effort) and explicit budget caps with price bases.
- **Human author (to approve):** any Stage 2 paid API collection, in writing, with a budget ceiling and model configuration. **Stage 2 is blocked until then.** A separate `run_id` must archive any approved run and must not mix decoding/gateway configurations.

`example_prompts.jsonl` and `example_design.json` are **demo placeholders only** (e.g. `second-model-placeholder` / `TBD-BY-GPT-DESIGN` / `cap_cny: null`); they are not a proposed experiment.

## Files

- `schedule.py` — `build` turns a prompt JSONL + design JSON into a deterministic `schedule.jsonl` and `manifest.json`; `verify` re-checks every row against the inputs.
- `parse.py` — strict final-answer parsing and response classification.
- `test_offline.py` — unit tests (stdlib only).
- `example_prompts.jsonl`, `example_design.json` — tiny self-test fixtures.

## Input contract

Prompt JSONL rows follow the frozen K568 prompt convention:

```json
{"id": "unique-id", "messages": [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]}
```

If `sha256_messages` is present, it must equal `SHA-256(canonical_json(messages))`, using UTF-8 JSON with `ensure_ascii=False, separators=(",", ":"), allow_nan=False` (identical to the K568 convention).

Design JSON requires:

- `run_id` (non-empty string)
- `stage`: must be `stage1_offline` (Stage 2 is not implemented here)
- `repeats`: positive integer (default 1)
- `prompt_ids`: optional list; if omitted/null all prompts in the file are used in sorted id order
- `arms`: non-empty list of `{name, model, params}`; `params` must contain `temperature`, `top_p`, and one model-specific limit (`max_completion_tokens` for `kimi-k3.1-pro`, `max_tokens` otherwise), and may not override `model`/`messages`; other decode fields are allowed
- `budget`: an offline proposal only. Stage 2 must enforce the approved cap separately

Request bodies are canonicalized as `{"model": ..., "messages": ..., **params_sorted_by_key}`; `body_sha256` is the SHA-256 of that canonical UTF-8 JSON. No credentials or secrets may be put in the design or body.

## Strict answer rules

`parse_final_answer(text)` accepts only `甲` or `乙` after trimming leading/trailing whitespace. `classify_response(record)` additionally requires `http_status == 200`, no error field, `finish_reason == "stop"` and non-null text content; everything else returns `state: "missing"` with a reason (truncation, HTTP error, empty/unexpected answer). Invalid responses are never repaired or silently retried.

## Run

```sh
python3 -B experiments/risk-05/xmodel/test_offline.py
python3 -B experiments/risk-05/xmodel/schedule.py build \
  --prompts experiments/risk-05/xmodel/example_prompts.jsonl \
  --design experiments/risk-05/xmodel/example_design.json \
  --out /tmp/xmodel-demo
python3 -B experiments/risk-05/xmodel/schedule.py verify \
  --schedule /tmp/xmodel-demo/schedule.jsonl \
  --prompts experiments/risk-05/xmodel/example_prompts.jsonl \
  --design experiments/risk-05/xmodel/example_design.json
```

All tests are offline; the 9 unit tests cover canonical hashes, cross-product scheduling, subset selection, tamper detection, design validation and strict parsing.
