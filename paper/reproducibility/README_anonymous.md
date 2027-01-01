# Anonymous reproduction package (CogSci 2027, v9.1)

This package accompanies the anonymous CogSci 2027 submission *When Heuristics Mimic Inverse Decision-Making: Preference Attribution and Context Effects in Large Language Models* (v9.1). It contains the frozen Chinese prompts, summary tables and offline analysis scripts for Experiments 1b and 2b (the K568 study), together with a standard-library verifier for the numbers reported in Supplementary Technical Notes section 8.

No author-identifying metadata, Git history, API credentials or unredacted model-reasoning traces are included. Raw provider response streams and request identifiers are not part of this package; only final answers, prompt texts, token counts and derived tables are included.

## Contents

- `SUPPLEMENT_v9.1.md` — Supplementary Technical Notes (see section 8).
- `verify_supplement_v9.1.py` — standard-library verifier for every numeric claim in Supplement section 8.
- `run_offline_repro.py` — cross-platform runner for the full offline replay (Python 3.12 + NumPy 2.3.5).
- `SHA256SUMS` — SHA-256 manifest covering every file in this package.
- `K568/`
  - `protocol/input/` — frozen design inputs (`braid.json`, `braid_568.csv`, `audit_braid.csv`, prompt files, `METHODS.md`, `PREREG.md`, etc.).
  - `continuation/data/` — final data views (`replacement/`, `first_attempt/`), per-attempt usage (`attempts.csv`) and all summary CSV/JSON tables, including `replacement/effects.csv`, `replacement/diagnostic_groups.csv`, `replacement/diagnostic_summary.csv` and `questions.md`.
  - `continuation/analysis/` — offline reproduction scripts (`analyse.py`, `auxiliary.py`, `diagnostics.py`, `reproduce.py`, etc.).
  - `analysis/`, `results/`, `questions.md` — stop-stage archive tables and replay scripts, retained for completeness.
  - `REPORT.md`, `continuation/REPORT.md`, `continuation/K568-report.html` — human-readable reports. The local Git bundle mentioned in the original K568 README is intentionally excluded from this anonymous package.

## Correspondence with the manuscript

- **Experiment 1b, crossing contrast C** (`effects.csv`, `test=1`, `effect=C`): −2.08 pp, 95% CI [−8.33, 4.17], raw p = 1.0000, Holm p = 1.00 (48 planned positions, no missing).
- **Experiment 2b, swap C_A** (`test=2`, `effect=C_A`): −3.13 pp, 95% CI [−7.81, 1.56], raw p = 0.4063, Holm p = 1.00 (256 planned positions, no missing).
- **Experiment 2b, floor C_B** (`test=2`, `effect=C_B`): +3.13 pp, 95% CI [−2.34, 8.59], raw p = 0.5000, Holm p = 1.00, oriented as the drop before − after. Figure 3A displays the opposite orientation (after − before): −3.13 pp, 95% CI [−8.59, 2.34].
- **Display-order diagnostics** (`diagnostic_groups.csv` and `braid.json`; 8 A-first 甲乙 sets and 8 B-first 乙甲 sets, 64 records per order over B0/B1 and the four (h, A) menus):
  - B-first (乙甲): 128/64 = 2.00 mean-for-minimum sacrifices per record; 3/8 sets with a strict mean crossing (`K02`, `K07`, `K15`, each present in history 0); excluding those three sets leaves 6/80 X forecasts.
  - A-first (甲乙): 92/64 = 1.4375 (1.44) sacrifices per record; 0/8 crossing sets; 68/128 X forecasts.

## Offline checks

Python 3.12 is recommended. The verifier uses the standard library only; the full replay scripts additionally require NumPy 2.3.5. No network access, credentials or model calls are needed.

```sh
python3 -B verify_supplement_v9.1.py
python3 -B run_offline_repro.py
sha256sum --check --quiet SHA256SUMS

cd K568
sha256sum --check --quiet SHA256SUMS
python3 -B analysis/check.py
python3 -B analysis/replay.py
OPENBLAS_NUM_THREADS=1 python3 -B continuation/analysis/reproduce.py
```

`verify_supplement_v9.1.py` recomputes all rounded effect-table entries from `effects.csv` and the display-order diagnostics from `braid.json` plus `diagnostic_groups.csv`, and compares them with Supplement section 8. `run_offline_repro.py` runs `analysis/check.py`, `analysis/replay.py` and the continuation re-computation; it requires byte equality for all tables except the auxiliary float tables `conditional_models.csv` and `families.csv`, where a 1e-12 tolerance allows last-digit platform differences. `analysis/check.py` runs synthetic scoring checks. `analysis/replay.py` and `continuation/analysis/reproduce.py` are the original sealed scripts and regenerate the sealed tables for byte-for-byte comparison.

As noted in the original K568 documentation, the byte-for-byte replay was generated with Python 3.12 and NumPy 2.3.5 on Linux; other NumPy or system math-library versions can differ in the last decimal digit of floating-point auxiliary tables. On Windows, text outputs also need LF newlines for byte-exact comparison (handled by `run_offline_repro.py`). The original frozen `protocol/` collector scripts are included only as archived design artifacts; they are not needed for reproduction and should not be run.
