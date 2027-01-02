# v9.1 read-only preflight (Issue #15)

`preflight_v9.1.py` is the single read-only gate to run after thesis/supplement changes and before PCS upload. It never edits paper sources, `K568/`, anonymous ZIP/manifests, or PDF files; generated claim outputs and optional extraction live in private temporary directories.

## Run

From the repository root (Python 3.12 standard library is enough for the default check):

```sh
python -B paper/final-qa/preflight_v9.1.py
```

With the optional package-side replay (requires NumPy in the same Python environment):

```sh
python -B paper/final-qa/preflight_v9.1.py --with-repro
```

Exit code is `0` only if every required item passes; any `FAIL` returns non-zero and the final line starts with `PREFLIGHT FAIL:`. The successful final line is a single-line summary starting with `PREFLIGHT PASS:`.

## What each line checks

1. **Claim verification (read-only)** — imports `verify_v9.1_claims.py`, redirects its CSV/Markdown outputs into a temp directory, runs all six check groups and requires `52 PASS / 0 FAIL` (no committed file is overwritten).
2. **Claim report freshness** — compares the newly generated checklist/report with `claim_checklist_v9.1.csv` and `CLAIM_CHECK_REPORT_v9.1.md` (line endings normalized only for cross-platform comparison).
3. **Supplement §8 verifier** — executes `paper/reproducibility/verify_supplement_v9.1.py --root <repo>` and requires exit 0.
4. **Anonymous ZIP SHA-256** — validates the one-line `.sha256` sidecar (filename + digest).
5. **Anonymous ZIP integrity** — checks CRCs, duplicate names, traversal/absolute/backslash paths, symlinks, and unexpected directories for every member.
6. **Anonymous package manifests** — verifies `SHA256SUMS` and `K568/SHA256SUMS` cover exactly the packaged files and all hashes match.
7. **Anonymous package freshness** — requires exact expected top-level files, compares `SUPPLEMENT_v9.1.md`, `README.md`, both scripts, and every packaged K568 source file byte-for-byte with the current repository; reports stale or missing/extra members.
8. **Anonymous package leak scan** — scans member names and UTF-8 text for author names/handles, emails, GitHub URLs/tokens, Windows/POSIX user paths, `sk-` keys, bearer tokens and chat IDs.
9. **Optional `--with-repro`** — extracts validated members to a temp directory and runs both `verify_supplement_v9.1.py` and `run_offline_repro.py` there; nothing is executed against the repository sources.

## Scope

This gate does not replace Issue #13's final English polish, `Declaration of Generative AI Use` review, strict 7-page PDF layout, author-metadata anonymity check or PCS upload. It does not make network/API requests and costs ¥0.
