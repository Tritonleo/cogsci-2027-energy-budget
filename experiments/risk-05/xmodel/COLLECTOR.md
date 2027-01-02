# #11 Stage 2 three-arm collector (offline build + guarded live path)

Added by Issue #20. The frozen Stage 1 design (`design.json`, `subset.jsonl`, `schedule.py`, `design_manifest.json`, `PROTOCOL.md`) is not modified.

## Safety boundary

- `python3 -B collect_stage2.py verify` re-runs the Stage 1 scheduler, checks `design_manifest.json` hashes/order and rebuilds all 336 request bodies. Offline only.
- `python3 -B collect_stage2.py mock` runs all 336 calls through an in-memory SSE transport. No socket, no credential, temporary (or new `--out`) directory only.
- `python3 -B collect_stage2.py live ...` is the only networked command. It refuses unless:
  - `--confirm-live-run YES` is passed after the PM/human written Stage 2 authorization;
  - `--run-dir` is new and `--run-id` is non-empty;
  - Beijing local time is in the DeepSeek off-peak window (the Stage 1 protocol gates all three arms by this window);
  - `DEEPSEEK_API_KEY` and either `MOONSHOT_API_KEY` or `KIMI_API_KEY` are present and well-formed;
  - frozen design verification and both official `/models` preflights pass (`deepseek-flash`, `kimi-k3.1-pro`).

No live command or paid request is executed by Issue #20.

## Caps, reservations and ordering

| Arm | Official endpoint / model | Per-call reservation | Arm hard cap |
|---|---|---:|---:|
| `flash-low` | `https://api.deepseek.com/chat/completions` · `deepseek-flash` | ¥0.266240 | ¥8 |
| `flash-high` | `https://api.deepseek.com/chat/completions` · `deepseek-flash` | ¥0.266240 | ¥15 |
| `kimi-low` | `https://api.moonshot.cn/v1/chat/completions` · `kimi-k3.1-pro` | ¥4.509696 | ¥45 |
| **Total** | | per 3-call block ¥5.042176 | **¥68** |

- Reservations use the protocol rates: Flash CNY 1/4 per million input/output tokens; Kimi CNY 13/68. No cache discount is assumed when booking cost. DeepSeek cached-token savings are reported separately and never free budget.
- A new call is allowed only if the global committed amount plus its reservation is ≤ ¥68 **and** that arm's committed amount plus its reservation is ≤ its arm cap. Any arm hitting its cap stops new dispatch for the entire batch.
- Failed, timed-out, duplicate-receipt or unsettled calls retain their full reservation forever; nothing is refunded, retried, shifted to another arm, or silently replaced.
- Dispatch follows `design_manifest.json`'s 112-block rotation exactly. Block 1's three calls settle one-by-one; later blocks allow at most one in-flight call per arm and three globally, with ≥3.2 s between starts, and every block fully settles before the next block opens.
- Any HTTP/stream/truncation/usage/duplicate/model/invalid-final-answer/privacy error halts new dispatch, drains in-flight calls and records the protected stop. Raw SSE is archived only after privacy scanning.

## Files and offline commands

- `collect_stage2.py` — frozen-design verification, block collector, strict provider stream parser, integer global/per-arm budget ledger, off-peak gate and CLI.
- `test_collect_stage2.py` — 18 offline tests with fake transports/clocks.

Run from this directory:

```sh
python3 -B collect_stage2.py verify
python3 -B test_collect_stage2.py
python3 -B collect_stage2.py mock
```

Expected: `verify` reports 112 blocks / 336 frozen calls and caps 8/15/45 total ¥68; the mock summary reports `issued=settled=336`, `complete=true`, per-arm settlements 112/112/112 and mock committed cost ¥1.8704 (`flash-low`/`flash-high` ¥0.1008 each, `kimi-low` ¥1.6688).
