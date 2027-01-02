#!/usr/bin/env python3
"""One-command, read-only preflight for CogSci 2027 v9.1 (Issue #15).

Runs, without modifying the repository, network access, API calls, or PDF work:

1. the 52-item numeric claim checker in a temporary output directory, then
   compares its generated checklist/report with the committed files;
2. the SUPPLEMENT section 8 verifier;
3. anonymous ZIP SHA-256, CRC/path safety, top-level and K568 manifests,
   freshness against the current repository sources, and leak-pattern scan;
4. optionally (``--with-repro``) runs the package's supplement verifier and
   offline reproduction runner inside a private temporary extraction.

Every item prints ``PASS``, ``FAIL`` or ``SKIP``.  Any FAIL makes the exit
code non-zero; the last line is a single-line pre-merge / pre-PCS summary.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any
from zipfile import BadZipFile, ZipFile

# Never write __pycache__ into the repository while importing its checkers.
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[1]

ZIP_REL = Path("paper/reproducibility/CogSci-2027-v9.1-anonymous-repro.zip")
SUPPLEMENT_REL = Path("paper/typeset/SUPPLEMENT_v9.1.md")
README_ANON_REL = Path("paper/reproducibility/README_anonymous.md")
VERIFY_SUPP_REL = Path("paper/reproducibility/verify_supplement_v9.1.py")
RUN_REPRO_REL = Path("paper/reproducibility/run_offline_repro.py")
CLAIM_CHECKER_REL = Path("paper/final-qa/verify_v9.1_claims.py")
CLAIM_CSV_REL = Path("paper/final-qa/claim_checklist_v9.1.csv")
CLAIM_MD_REL = Path("paper/final-qa/CLAIM_CHECK_REPORT_v9.1.md")

TOP_LEVEL_REQUIRED = {
    "README.md",
    "SUPPLEMENT_v9.1.md",
    "run_offline_repro.py",
    "verify_supplement_v9.1.py",
    "SHA256SUMS",
}
K568_OMIT = {
    "k568-complete.bundle",
    "SHA256SUMS",
    ".gitignore",
    "请先阅读.md",
}
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
MANIFEST_LINE = re.compile(r"^([0-9a-f]{64})  (.+)$")

# Same leak classes as the anonymous package builder, expressed independently
# so a change to the builder cannot silently disable the preflight scan.
LEAK_PATTERNS: dict[str, re.Pattern[str]] = {
    "windows_user_path": re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+", re.I),
    "posix_user_path": re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+"),
    "user_handle": re.compile(r"tritonleo|tritonbupt|triton", re.I),
    "email": re.compile(r"[\w.+-]+@(?!localhost)[\w-]+\.[\w.-]+"),
    "github_url": re.compile(r"github\.com", re.I),
    "github_token": re.compile(r"\b(?:gho|ghp|ghu|github_pat)_[A-Za-z0-9_]{12,}"),
    "sk_key": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    "bearer_token": re.compile(r"Bearer\s+[A-Za-z0-9._-]{12,}"),
    "chatcmpl": re.compile(r"chatcmpl-[A-Za-z0-9]+"),
    "real_name": re.compile(r"刘林果|Tritonbupt"),
}


class CheckError(Exception):
    """A failed preflight item with a user-facing explanation."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def normalize_newlines(data: bytes) -> bytes:
    """Compare text artifacts across Windows/Linux checkout line endings."""
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def check_sha256_sidecar(zip_path: Path, sha_path: Path) -> str:
    if not zip_path.is_file():
        raise CheckError(f"missing ZIP: {zip_path}")
    if not sha_path.is_file():
        raise CheckError(f"missing .sha256 sidecar: {sha_path}")
    lines = [line for line in sha_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(lines) != 1:
        raise CheckError(f".sha256 must contain exactly one line, got {len(lines)}")
    match = MANIFEST_LINE.fullmatch(lines[0].strip())
    if not match:
        raise CheckError(".sha256 line is not '<64 lowercase hex>  <filename>'")
    expected, name = match.groups()
    if name != zip_path.name:
        raise CheckError(f".sha256 names {name!r}, expected {zip_path.name!r}")
    actual = sha256_file(zip_path)
    if actual != expected:
        raise CheckError(f"SHA-256 mismatch: sidecar {expected[:12]}… != file {actual[:12]}…")
    return f"{name} = {actual}"


def safe_member_name(name: str) -> PurePosixPath:
    if not name or name.startswith("/") or "\\" in name or ":" in name or "\x00" in name:
        raise CheckError(f"unsafe ZIP member path: {name!r}")
    pure = PurePosixPath(name)
    if pure.is_absolute() or any(part in ("", ".", "..") for part in pure.parts):
        raise CheckError(f"unsafe ZIP member path: {name!r}")
    if pure.as_posix() != name:
        raise CheckError(f"non-canonical ZIP member path: {name!r}")
    return pure


def load_zip_assets(zip_path: Path) -> dict[str, bytes]:
    """Read all ZIP members once, enforcing CRC, uniqueness, path and file type."""
    try:
        with ZipFile(zip_path, "r") as archive:
            bad = archive.testzip()
            if bad is not None:
                raise CheckError(f"ZIP CRC failure at member: {bad}")
            assets: dict[str, bytes] = {}
            for info in archive.infolist():
                name = info.filename
                if info.is_dir() or name.endswith("/"):
                    raise CheckError(f"unexpected directory member in ZIP: {name!r}")
                safe_member_name(name)
                if name in assets:
                    raise CheckError(f"duplicate ZIP member: {name!r}")
                mode = (info.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    raise CheckError(f"symlink ZIP member not allowed: {name!r}")
                try:
                    assets[name] = archive.read(info)
                except (BadZipFile, RuntimeError) as exc:
                    raise CheckError(f"cannot read ZIP member {name!r}: {exc}") from exc
    except (BadZipFile, OSError) as exc:
        raise CheckError(f"cannot open ZIP {zip_path}: {exc}") from exc
    if not assets:
        raise CheckError("ZIP has no file members")
    return assets


def parse_manifest(blob: bytes, label: str) -> dict[str, str]:
    try:
        text = blob.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CheckError(f"{label}: manifest is not UTF-8") from exc
    entries: dict[str, str] = {}
    for line_no, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        match = MANIFEST_LINE.fullmatch(raw)
        if not match:
            raise CheckError(f"{label}:{line_no}: malformed manifest line")
        digest, name = match.groups()
        safe_member_name(name)
        if name in entries:
            raise CheckError(f"{label}:{line_no}: duplicate manifest entry {name!r}")
        entries[name] = digest
    if not entries:
        raise CheckError(f"{label}: manifest is empty")
    return entries


def verify_manifest(assets: dict[str, bytes], manifest_name: str, prefix: str) -> int:
    if manifest_name not in assets:
        raise CheckError(f"missing ZIP manifest: {manifest_name}")
    entries = parse_manifest(assets[manifest_name], manifest_name)
    if prefix:
        expected = {
            name[len(prefix):]: data
            for name, data in assets.items()
            if name.startswith(prefix) and name != manifest_name
        }
    else:
        expected = {name: data for name, data in assets.items() if name != manifest_name}
    missing = sorted(set(expected) - set(entries))
    extra = sorted(set(entries) - set(expected))
    if missing or extra:
        parts = []
        if missing:
            parts.append(f"missing {missing[:3]}" + ("…" if len(missing) > 3 else ""))
        if extra:
            parts.append(f"extra {extra[:3]}" + ("…" if len(extra) > 3 else ""))
        raise CheckError(f"{manifest_name}: manifest coverage mismatch ({'; '.join(parts)})")
    mismatches = [
        name for name, data in expected.items() if sha256_bytes(data) != entries[name]
    ]
    if mismatches:
        raise CheckError(
            f"{manifest_name}: {len(mismatches)} hash mismatch(es), first {mismatches[:3]}"
        )
    return len(entries)


def check_manifests(assets: dict[str, bytes]) -> tuple[int, int]:
    top = verify_manifest(assets, "SHA256SUMS", "")
    k568 = verify_manifest(assets, "K568/SHA256SUMS", "K568/")
    return top, k568


def expected_k568_files(root: Path) -> set[str]:
    base = root / "K568"
    if not base.is_dir():
        raise CheckError(f"missing repository directory: {base}")
    expected: set[str] = set()
    for source in base.rglob("*"):
        if not source.is_file():
            continue
        rel = source.relative_to(base)
        if rel.as_posix() in K568_OMIT:
            continue
        if "__pycache__" in rel.parts or source.suffix == ".pyc":
            continue
        expected.add(rel.as_posix())
    return expected


def check_package_freshness(root: Path, assets: dict[str, bytes]) -> str:
    top_actual = {name for name in assets if "/" not in name}
    if top_actual != TOP_LEVEL_REQUIRED:
        raise CheckError(
            "top-level package mismatch: "
            f"missing={sorted(TOP_LEVEL_REQUIRED - top_actual)} "
            f"extra={sorted(top_actual - TOP_LEVEL_REQUIRED)}"
        )

    source_map: dict[str, Path] = {
        "SUPPLEMENT_v9.1.md": root / SUPPLEMENT_REL,
        "README.md": root / README_ANON_REL,
        "run_offline_repro.py": root / RUN_REPRO_REL,
        "verify_supplement_v9.1.py": root / VERIFY_SUPP_REL,
    }
    stale: list[str] = []
    matched = 0
    for member, source in source_map.items():
        if not source.is_file():
            stale.append(f"{member} (source missing: {source.relative_to(root).as_posix()})")
            continue
        if assets[member] != source.read_bytes():
            stale.append(f"{member} (ZIP differs from {source.relative_to(root).as_posix()})")
        else:
            matched += 1

    expected_k568 = expected_k568_files(root)
    actual_k568 = {
        name[len("K568/"):]
        for name in assets
        if name.startswith("K568/") and name != "K568/SHA256SUMS"
    }
    missing = sorted(expected_k568 - actual_k568)
    extra = sorted(actual_k568 - expected_k568)
    if missing:
        stale.append(f"K568 missing {missing[:3]}" + ("…" if len(missing) > 3 else ""))
    if extra:
        stale.append(f"K568 extra {extra[:3]}" + ("…" if len(extra) > 3 else ""))
    for rel in sorted(expected_k568 & actual_k568):
        source = root / "K568" / rel
        if assets["K568/" + rel] != source.read_bytes():
            stale.append(f"K568/{rel}")
    if stale:
        raise CheckError(
            "anonymous package is stale vs current sources: "
            + "; ".join(stale[:6])
            + (f" (+{len(stale) - 6} more)" if len(stale) > 6 else "")
        )
    source_backed = matched + len(expected_k568)
    return (
        f"{source_backed} source-backed files byte-identical to current repo "
        f"(package has {len(assets)} members)"
    )


def scan_package_leaks(assets: dict[str, bytes]) -> list[str]:
    hits: list[str] = []
    for name, data in sorted(assets.items()):
        haystack = name + "\n" + data.decode("utf-8", errors="ignore")
        for label, pattern in LEAK_PATTERNS.items():
            if pattern.search(haystack):
                hits.append(f"{name}: {label}")
    return hits


def extract_assets(assets: dict[str, bytes], destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    base = destination.resolve()
    for name, data in sorted(assets.items()):
        pure = safe_member_name(name)
        target = (base / Path(*pure.parts)).resolve()
        try:
            target.relative_to(base)
        except ValueError as exc:
            raise CheckError(f"ZIP extraction escaped temp dir: {name!r}") from exc
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("wb") as handle:
            handle.write(data)


def run_claim_check(root: Path, temp_dir: Path) -> tuple[int, int, Path, Path]:
    checker_path = root / CLAIM_CHECKER_REL
    if not checker_path.is_file():
        raise CheckError(f"missing claim checker: {checker_path}")
    try:
        spec = importlib.util.spec_from_file_location("_preflight_claim_checker", checker_path)
        if spec is None or spec.loader is None:
            raise CheckError("cannot load claim checker module")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        generated_csv = temp_dir / "claim_checklist_v9.1.csv"
        generated_md = temp_dir / "CLAIM_CHECK_REPORT_v9.1.md"
        module.OUT_CSV = generated_csv
        module.OUT_MD = generated_md
        module.RESULTS.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            module.check_r1()
            module.check_e1b()
            module.check_e2()
            module.check_e2b()
            module.check_e3()
            module.check_prompt_and_docs()
            passed, failed = module.write_outputs()
        if len(module.RESULTS) != 52:
            raise CheckError(f"claim checker produced {len(module.RESULTS)} rows, expected 52")
        if failed or passed != 52:
            raise CheckError(f"claim checker result {passed} PASS / {failed} FAIL")
        return passed, failed, generated_csv, generated_md
    except CheckError:
        raise
    except Exception as exc:
        raise CheckError(f"claim checker crashed: {type(exc).__name__}: {exc}") from exc


def compare_claim_artifacts(
    root: Path, generated_csv: Path, generated_md: Path
) -> str:
    committed_csv = root / CLAIM_CSV_REL
    committed_md = root / CLAIM_MD_REL
    if not committed_csv.is_file():
        raise CheckError(f"missing committed checklist: {committed_csv}")
    if not committed_md.is_file():
        raise CheckError(f"missing committed report: {committed_md}")
    if normalize_newlines(generated_csv.read_bytes()) != normalize_newlines(
        committed_csv.read_bytes()
    ):
        raise CheckError(
            "generated claim checklist differs from committed "
            "paper/final-qa/claim_checklist_v9.1.csv (rerun verify_v9.1_claims.py)"
        )
    if normalize_newlines(generated_md.read_bytes()) != normalize_newlines(
        committed_md.read_bytes()
    ):
        raise CheckError(
            "generated claim report differs from committed "
            "paper/final-qa/CLAIM_CHECK_REPORT_v9.1.md (rerun verify_v9.1_claims.py)"
        )
    return "52-row checklist and report match committed files"


def run_subprocess(command: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    try:
        return subprocess.run(
            command,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise CheckError(f"timed out after {timeout}s: {' '.join(command)}") from exc
    except OSError as exc:
        raise CheckError(f"cannot execute {command[0]}: {exc}") from exc


def last_nonempty_line(text: str) -> str:
    for line in reversed(text.splitlines()):
        if line.strip():
            return line.strip()
    return ""


def check_supplement_verifier(root: Path) -> str:
    script = root / VERIFY_SUPP_REL
    if not script.is_file():
        raise CheckError(f"missing verifier: {script}")
    result = run_subprocess(
        [sys.executable, "-B", str(script), "--root", str(root)], root, 120
    )
    output = (result.stdout or "") + "\n" + (result.stderr or "")
    if result.returncode != 0:
        tail = last_nonempty_line(output)
        raise CheckError(f"EXIT {result.returncode}: {tail[:240]}")
    final = last_nonempty_line(result.stdout)
    if "OK:" not in final:
        raise CheckError(f"verifier returned 0 without OK line: {final[:240]}")
    return final


def check_with_repro(package_dir: Path) -> list[tuple[str, str, str]]:
    """Run the two package-side scripts strictly inside the temp extraction."""
    results: list[tuple[str, str, str]] = []
    verify_script = package_dir / "verify_supplement_v9.1.py"
    run_script = package_dir / "run_offline_repro.py"
    try:
        verify = run_subprocess([sys.executable, "-B", str(verify_script)], package_dir, 180)
        if verify.returncode != 0 or "OK:" not in (verify.stdout or ""):
            tail = last_nonempty_line((verify.stdout or "") + "\n" + (verify.stderr or ""))
            results.append(("FAIL", "Temp package verify_supplement_v9.1.py", f"EXIT {verify.returncode}: {tail[:220]}"))
        else:
            results.append(("PASS", "Temp package verify_supplement_v9.1.py", last_nonempty_line(verify.stdout)))
    except CheckError as exc:
        results.append(("FAIL", "Temp package verify_supplement_v9.1.py", str(exc)))

    try:
        repro = run_subprocess([sys.executable, "-B", str(run_script)], package_dir, 600)
        out = (repro.stdout or "") + "\n" + (repro.stderr or "")
        if repro.returncode != 0 or "Offline reproduction completed successfully." not in (
            repro.stdout or ""
        ):
            results.append(("FAIL", "Temp package run_offline_repro.py", f"EXIT {repro.returncode}: {last_nonempty_line(out)[:220]}"))
        else:
            summary_lines = [
                line.strip()
                for line in (repro.stdout or "").splitlines()
                if "recomputed files checked" in line or "Offline reproduction completed" in line
            ]
            detail = " | ".join(summary_lines[-2:]) if summary_lines else "completed"
            results.append(("PASS", "Temp package run_offline_repro.py", detail))
    except CheckError as exc:
        results.append(("FAIL", "Temp package run_offline_repro.py", str(exc)))
    return results


def run_preflight(root: Path, with_repro: bool = False, stream: Any = sys.stdout) -> int:
    passed = 0
    failed = 0
    skipped = 0

    def report(status: str, name: str, detail: str) -> None:
        nonlocal passed, failed, skipped
        if status == "PASS":
            passed += 1
        elif status == "FAIL":
            failed += 1
        elif status == "SKIP":
            skipped += 1
        else:
            raise ValueError(status)
        print(f"[{status}] {name}: {detail}", file=stream, flush=True)

    root = root.resolve()
    zip_path = root / ZIP_REL
    sha_path = zip_path.with_name(zip_path.name + ".sha256")

    with tempfile.TemporaryDirectory(prefix="cogsci-preflight-claims-") as tmp:
        try:
            count_pass, count_fail, generated_csv, generated_md = run_claim_check(
                root, Path(tmp)
            )
            report(
                "PASS",
                "Claim verification (read-only)",
                f"{count_pass} PASS / {count_fail} FAIL; generated in temp dir",
            )
            try:
                detail = compare_claim_artifacts(root, generated_csv, generated_md)
                report("PASS", "Claim report freshness", detail)
            except CheckError as exc:
                report("FAIL", "Claim report freshness", str(exc))
        except CheckError as exc:
            report("FAIL", "Claim verification (read-only)", str(exc))
            report("SKIP", "Claim report freshness", "claim verification failed")

    try:
        detail = check_supplement_verifier(root)
        report("PASS", "Supplement §8 verifier", detail)
    except CheckError as exc:
        report("FAIL", "Supplement §8 verifier", str(exc))

    zip_ok = False
    try:
        detail = check_sha256_sidecar(zip_path, sha_path)
        report("PASS", "Anonymous ZIP SHA-256", detail)
        zip_ok = True
    except CheckError as exc:
        report("FAIL", "Anonymous ZIP SHA-256", str(exc))

    assets: dict[str, bytes] | None = None
    if zip_ok:
        try:
            assets = load_zip_assets(zip_path)
            report(
                "PASS",
                "Anonymous ZIP integrity",
                f"{len(assets)} members, CRCs OK, paths/files safe",
            )
        except CheckError as exc:
            report("FAIL", "Anonymous ZIP integrity", str(exc))
    else:
        report("SKIP", "Anonymous ZIP integrity", "SHA-256 sidecar failed")

    if assets is not None:
        try:
            top_count, k568_count = check_manifests(assets)
            report(
                "PASS",
                "Anonymous package manifests",
                f"top-level {top_count}/{top_count}, K568 {k568_count}/{k568_count}",
            )
        except CheckError as exc:
            report("FAIL", "Anonymous package manifests", str(exc))

        try:
            detail = check_package_freshness(root, assets)
            report("PASS", "Anonymous package freshness", detail)
        except CheckError as exc:
            report("FAIL", "Anonymous package freshness", str(exc))

        try:
            hits = scan_package_leaks(assets)
            if hits:
                sample = "; ".join(hits[:5])
                more = f" (+{len(hits) - 5} more)" if len(hits) > 5 else ""
                report(
                    "FAIL",
                    "Anonymous package leak scan",
                    f"{len(hits)} hit(s): {sample}{more}",
                )
            else:
                report(
                    "PASS",
                    "Anonymous package leak scan",
                    f"0 hits across {len(assets)} members",
                )
        except CheckError as exc:
            report("FAIL", "Anonymous package leak scan", str(exc))
    else:
        report("SKIP", "Anonymous package manifests", "ZIP integrity failed")
        report("SKIP", "Anonymous package freshness", "ZIP integrity failed")
        report("SKIP", "Anonymous package leak scan", "ZIP integrity failed")

    if with_repro:
        if assets is None:
            report("FAIL", "Offline reproduction (temp package)", "ZIP unavailable")
        else:
            with tempfile.TemporaryDirectory(prefix="cogsci-preflight-repro-") as tmp:
                try:
                    package_dir = Path(tmp) / "package"
                    extract_assets(assets, package_dir)
                    for status, name, detail in check_with_repro(package_dir):
                        report(status, name, detail)
                except CheckError as exc:
                    report("FAIL", "Offline reproduction (temp package)", str(exc))
    else:
        report("SKIP", "Offline reproduction (temp package)", "--with-repro not requested")

    if failed:
        print(
            f"PREFLIGHT FAIL: {failed} failed, {passed} passed, {skipped} skipped; "
            "do not merge/upload until FAIL items above are fixed.",
            file=stream,
            flush=True,
        )
        return 1
    print(
        f"PREFLIGHT PASS: ready for PM post-merge / pre-PCS check "
        f"({passed} passed, 0 failed, {skipped} skipped; read-only, ¥0, no network).",
        file=stream,
        flush=True,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--with-repro",
        action="store_true",
        help="also run verify_supplement and run_offline_repro inside a temp extraction",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_ROOT,
        help="repository root (default: inferred from this script)",
    )
    args = parser.parse_args(argv)
    return run_preflight(args.root, with_repro=args.with_repro)


if __name__ == "__main__":
    raise SystemExit(main())
