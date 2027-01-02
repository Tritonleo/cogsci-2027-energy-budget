# #10 Stage 2 collector (offline build + guarded live path)

This file documents the collector added by Issue #19. It does not alter the frozen Stage 1 files or `freeze.sha256`.

## Safety boundary

- `python3 -B collect_stage2.py verify` checks every hash in `freeze.sha256`, re-runs the Stage 1 validator, and rebuilds all 672 request bodies and hashes. It is offline.
- `python3 -B collect_stage2.py mock` runs the complete 672-call schedule against an in-memory SSE transport. It opens no socket, uses no key, and writes only to a temporary directory (or a new `--out` directory).
- `python3 -B collect_stage2.py live ...` is the only networked command. It refuses to start unless all of the following hold:
  - `--confirm-live-run YES` is passed after the human/PM written authorization;
  - `--run-dir` and `--run-id` are new/non-empty;
  - Beijing local time is inside the documented DeepSeek off-peak window;
  - `DEEPSEEK_API_KEY` is present in a protected environment and matches the expected format;
  - the frozen Stage 1 package and official `/models` mapping (`deepseek-flash`) pass.

No live command is run by Issue #19, the tests, or CI.

## Budget and stopping invariants

- Hard cap: **¥50.00** (`50,000,000` micro-CNY), matching `README.md`.
- Per-request reservation: `4096 + 4 * 65536 = 266,240` micro-CNY (**¥0.266240**).
- Settlement books the conservative un-discounted upper bound `input + 4 * output` micro-CNY. Cached-token savings are reported separately but never used to free budget.
- A failed, timed-out, duplicate, or otherwise unsettled call keeps its full reservation forever; it is never refunded, retried, or moved to another position.
- Dispatch order is immutable. The first request must settle before concurrency opens; afterwards at most four calls are in flight, starts are spaced by at least 3.2 seconds, and round 1 (positions 1–336) must completely settle before round 2 starts.
- Any HTTP/stream/truncation/usage/duplicate-token/model/invalid-final-answer/privacy error halts all new dispatch, drains in-flight calls, and records the protected stop. The CSV keeps all settled positions, including invalid ones, for `score.py`.
- Raw SSE is gzip-archived only after a privacy scan rejects the API key and `sk-...` patterns.

## Files and commands

- `collect_stage2.py` — collector, strict streaming parser, integer budget ledger, off-peak gate and CLI.
- `test_collect_stage2.py` — offline tests with fake transport and fake clocks.

Run from this directory:

```sh
python3 -B collect_stage2.py verify
python3 -B test_collect_stage2.py
python3 -B collect_stage2.py mock
```

Expected: `verify` reports 672 frozen calls, 336+336 rounds, cap ¥50.00 and hold ¥0.266240; the mock summary reports `issued=settled=672`, `complete=true`, `unknown=0`, and a committed test cost of ¥0.6048 (mock usage: 100 input / 200 output tokens per call). The actual run is intentionally **not** performed here.
