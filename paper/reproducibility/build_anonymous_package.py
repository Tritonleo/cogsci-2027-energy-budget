"""Build the deterministic double-blind reproduction ZIP for K568 (Issue #12).

Inputs (all from the repository):
  - K568/ (the archived K568 package imported on this branch)
  - paper/typeset/SUPPLEMENT_v9.1.md
  - paper/reproducibility/README_anonymous.md
  - paper/reproducibility/verify_supplement_v9.1.py

Outputs:
  - paper/reproducibility/CogSci-2027-v9.1-anonymous-repro.zip
  - paper/reproducibility/CogSci-2027-v9.1-anonymous-repro.zip.sha256
"""

from __future__ import annotations

import hashlib
import re
import shutil
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
ZIP_NAME = "CogSci-2027-v9.1-anonymous-repro.zip"
ZIP_PATH = OUT_DIR / ZIP_NAME
ZIP_HASH_PATH = OUT_DIR / (ZIP_NAME + ".sha256")

# Files from K568/ that are intentionally omitted from the anonymous package:
# the sanitized local Git bundle (Git history must not be shipped), the original
# checksum manifest (it names the bundle and is regenerated below), and the two
# local-orientation notes (.gitignore and 请先阅读.md).
K568_OMIT = {
    "k568-complete.bundle",
    "SHA256SUMS",
    ".gitignore",
    "请先阅读.md",
}

LEAK_PATTERNS = {
    "windows_user_path": re.compile(r"[A-Za-z]:\\\\?Users\\\\?", re.I),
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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_package(source_root: Path, work: Path) -> None:
    """Populate the package tree in work/."""
    # Top-level files.
    shutil.copy2(OUT_DIR / "verify_supplement_v9.1.py", work / "verify_supplement_v9.1.py")
    shutil.copy2(OUT_DIR / "run_offline_repro.py", work / "run_offline_repro.py")
    shutil.copy2(ROOT / "paper/typeset/SUPPLEMENT_v9.1.md", work / "SUPPLEMENT_v9.1.md")
    shutil.copy2(OUT_DIR / "README_anonymous.md", work / "README.md")

    # K568/ archive (all files except the omitted local-only ones).
    dest = work / "K568"
    for source in sorted(source_root.rglob("*")):
        if not source.is_file():
            continue
        rel = source.relative_to(source_root)
        if rel.as_posix() in K568_OMIT:
            continue
        if "__pycache__" in rel.parts or source.suffix == ".pyc":
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def write_manifest(root: Path, manifest_name: str = "SHA256SUMS") -> int:
    """Write a sorted SHA-256 manifest covering every file under root except itself."""
    manifest = root / manifest_name
    files = sorted(
        p for p in root.rglob("*") if p.is_file() and p != manifest
    )
    lines = [
        f"{sha256_file(p)}  {p.relative_to(root).as_posix()}" for p in files
    ]
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return len(lines)


def scan_text_leaks(root: Path) -> list[str]:
    leaks: list[str] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        data = path.read_bytes()
        text = data.decode("utf-8", errors="ignore")
        for name, pattern in LEAK_PATTERNS.items():
            match = pattern.search(text)
            if match:
                leaks.append(f"{path.relative_to(root).as_posix()}: {name}: {match.group(0)!r}")
    return leaks


def write_zip(root: Path, zip_path: Path) -> None:
    with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            rel = path.relative_to(root).as_posix()
            info = ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())


def main() -> int:
    source_k568 = ROOT / "K568"
    if not (source_k568 / "protocol/input/braid.json").is_file():
        raise SystemExit(f"missing K568 archive under {source_k568}")

    with tempfile.TemporaryDirectory(prefix="cogsci-anon-") as tmp:
        work = Path(tmp) / "package"
        work.mkdir()
        copy_package(source_k568, work)

        # Regenerate manifests for the package itself (no .git/, no bundle).
        k568_count = write_manifest(work / "K568")
        top_count = write_manifest(work)

        leaks = scan_text_leaks(work)
        if leaks:
            print("LEAK SCAN FAILED:")
            for item in leaks:
                print("  " + item)
            return 1

        write_zip(work, ZIP_PATH)

    digest = sha256_file(ZIP_PATH)
    ZIP_HASH_PATH.write_text(f"{digest}  {ZIP_NAME}\n", encoding="utf-8", newline="\n")
    print(f"package files: {top_count} (K568 manifest entries: {k568_count})")
    print(f"leak scan: 0 hits")
    print(f"wrote {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")
    print(f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
