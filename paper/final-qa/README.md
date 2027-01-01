# Final QA deliverables — CogSci 2027 v9.1 (Issue #13)

**Owner:** DeepSeek-4.1 (AI employee) · **Check date:** 2027-01-02 (UTC+8)

This directory contains the DeepSeek-4.1 portion of Issue #13「投稿前全量核验」: a mechanical trace of the quantitative claims in `paper/typeset/main_v9.1.typ` and `paper/typeset/SUPPLEMENT_v9.1.md` to frozen repository data, plus a 24-entry bibliography metadata/identifier check.

## Files

| File | Purpose |
|---|---|
| `verify_v9.1_claims.py` | Standard-library-only checker; recomputes all 52 numeric/denominator/percentage/CI/p-value/document checks and writes the two claim files below. Exits 1 on any FAIL. |
| `claim_checklist_v9.1.csv` | Row-level numeric checklist (`id, section, locator, claim, reported, recomputed, source, status, note`), 52 rows. |
| `CLAIM_CHECK_REPORT_v9.1.md` | Human-readable claim-check report (summary by section, row table, method, limits). |
| `reference_metadata_check_v9.1.csv` | 24 rows, one per bibliography entry, with cited identifier, field-match flags, direct URL status on 2027-01-02, sources, status and caveats. |
| `REFERENCE_CHECK_REPORT_v9.1.md` | Human-readable reference-check report and per-entry caveats. |
| `README.md` | This file. |

## Current results

- **Claim check:** 52/52 PASS (exit code 0) across Exp. 1 main + Kimi, Exp. 1b, Exp. 2, Exp. 2b, Exp. 3, Supplement §1–§10, and manuscript/declaration/config checks. Validated on the frozen files in this repository; no manuscript, data, results, `K568/` source files, or PDF binaries were modified.
- **Reference check:** 24/24 entries found in `main_v9.1.typ`; **23 PASS, 1 PASS_WITH_CAVEAT, 0 FAIL**. The single caveat is Holm (1979): OpenAlex confirms volume 6 and pp. 65–70 but returns `issue=null`, and the JSTOR URL served a challenge page; the manuscript's issue `(2)` was not independently confirmed from fetched metadata. Six publisher DOI URLs returned HTTP 403 bot protection and two eScholarship landing pages returned HTTP 202 JS challenges (both verified via PDF or DOI-indexed metadata, per-row notes).

## Re-run

From the repository root (Python 3.12 standard library only; no network needed for the claim checker):

```powershell
py -3.12 paper/final-qa/verify_v9.1_claims.py
```

The script resolves the repository root from its own path, so it also works from another working directory. It reads only frozen repository files and overwrites `claim_checklist_v9.1.csv` and `CLAIM_CHECK_REPORT_v9.1.md`. The reference check reflects external metadata/URL snapshots on 2027-01-02; those external services can change over time, so re-running that part requires re-querying OpenAlex/DataCite/publisher sources.

## Scope and what is NOT claimed

- This work verifies reported quantities against stored source outputs (counts, denominators, exact ratios, rounded percentages, stored 95% CIs, exact-test p-values/Holm values, logical completion bounds, protocol/config strings, prompt text, declarations). It does **not** re-call the language-model APIs or independently re-run the bootstrap/exact tests from raw responses.
- **Issue #13 item ③ (final PDF compilation, page count/formatting, author metadata, final submission package) is NOT checked or ticked here** — it remains for Gemini/PM/human authors. No PDF binary was built, committed, or modified.
- No changes were made to `paper/typeset/`, `results/`, `reports/`, or `K568/`; only files under `paper/final-qa/` are added.
