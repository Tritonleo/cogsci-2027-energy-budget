"""Offline tests for paper/final-qa/preflight_v9.1.py (Issue #15).

The real-repository test only reads sources; generated claim outputs and ZIP
extractions are always placed in temporary directories.  No test uses network.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = HERE / "preflight_v9.1.py"


def load_module():
    spec = importlib.util.spec_from_file_location("preflight_v9_1_under_test", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


preflight = load_module()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class HelperTests(unittest.TestCase):
    def test_manifest_parse_verify_and_failures(self):
        a = b"alpha\n"
        b = b"beta\n"
        k = b"k568\n"
        k_manifest = f"{sha(k)}  a.txt\n".encode()
        top_manifest = (
            f"{sha(a)}  README.md\n"
            f"{sha(b)}  SUPPLEMENT_v9.1.md\n"
            f"{sha(k_manifest)}  K568/SHA256SUMS\n"
            f"{sha(k)}  K568/a.txt\n"
        ).encode()
        assets = {
            "README.md": a,
            "SUPPLEMENT_v9.1.md": b,
            "K568/a.txt": k,
            "K568/SHA256SUMS": k_manifest,
            "SHA256SUMS": top_manifest,
        }
        self.assertEqual(preflight.parse_manifest(top_manifest, "top")["README.md"], sha(a))
        self.assertEqual(preflight.check_manifests(assets), (4, 1))

        tampered = dict(assets)
        tampered["K568/a.txt"] = b"tampered"
        with self.assertRaises(preflight.CheckError) as ctx:
            preflight.check_manifests(tampered)
        self.assertIn("K568/a.txt", str(ctx.exception))

        missing = dict(assets)
        missing["SHA256SUMS"] = b"0" * 64 + b"  README.md\n"
        with self.assertRaises(preflight.CheckError):
            preflight.check_manifests(missing)
        for bad in (
            b"not a manifest\n",
            (f"{sha(a)}  README.md\n" + f"{sha(a)}  README.md\n").encode(),
            (sha(a) + "  ../evil\n").encode(),
        ):
            with self.assertRaises(preflight.CheckError):
                preflight.parse_manifest(bad, "bad")

    def test_sha256_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / "demo.zip"
            zip_path.write_bytes(b"abc")
            side = Path(tmp) / "demo.zip.sha256"
            good = f"{sha(b'abc')}  demo.zip\n"
            side.write_text(good, encoding="utf-8")
            self.assertIn(sha(b"abc"), preflight.check_sha256_sidecar(zip_path, side))
            side.write_text(f"{'0' * 64}  demo.zip\n", encoding="utf-8")
            with self.assertRaises(preflight.CheckError):
                preflight.check_sha256_sidecar(zip_path, side)
            side.write_text(f"{sha(b'abc')}  other.zip\n", encoding="utf-8")
            with self.assertRaises(preflight.CheckError):
                preflight.check_sha256_sidecar(zip_path, side)
            side.write_text(good + good, encoding="utf-8")
            with self.assertRaises(preflight.CheckError):
                preflight.check_sha256_sidecar(zip_path, side)

    def test_leak_patterns(self):
        clean = {
            "README.md": b"Anonymous CogSci package; contact not included.",
            "K568/a.csv": b"x,y\n1,2\n",
        }
        self.assertEqual(preflight.scan_package_leaks(clean), [])
        bad = {
            "README.md": b"written by someone@example.com",
            "K568/a.txt": b"see https://github.com/example/repo",
            "K568/b.txt": "作者：刘林果".encode("utf-8"),
            "K568/c.txt": b"path C:\\Users\\triton\\file",
            "K568/d.txt": b"key sk-abcdefghijklmnopqrstuvwx",
        }
        hits = preflight.scan_package_leaks(bad)
        self.assertGreaterEqual(len(hits), 5)
        joined = " ".join(hits)
        for label in ("email", "github_url", "real_name", "windows_user_path", "sk_key"):
            self.assertIn(label, joined)

    def test_zip_integrity_and_path_safety(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.zip"
            with zipfile.ZipFile(good, "w") as archive:
                archive.writestr("a.txt", b"alpha")
            assets = preflight.load_zip_assets(good)
            self.assertEqual(assets, {"a.txt": b"alpha"})
            extract = Path(tmp) / "extract"
            preflight.extract_assets(assets, extract)
            self.assertEqual((extract / "a.txt").read_bytes(), b"alpha")

            evil = Path(tmp) / "evil.zip"
            with zipfile.ZipFile(evil, "w") as archive:
                archive.writestr("../escape.txt", b"boom")
            with self.assertRaises(preflight.CheckError):
                preflight.load_zip_assets(evil)

            dup = Path(tmp) / "dup.zip"
            with zipfile.ZipFile(dup, "w") as archive:
                archive.writestr("same.txt", b"one")
                archive.writestr("same.txt", b"two")
            with self.assertRaises(preflight.CheckError):
                preflight.load_zip_assets(dup)


class FreshnessTests(unittest.TestCase):
    def _make_mini(self, tmp: Path, stale_supplement: bool) -> tuple[Path, dict[str, bytes]]:
        root = tmp / "repo"
        (root / "paper/typeset").mkdir(parents=True)
        (root / "paper/reproducibility").mkdir(parents=True)
        (root / "paper/final-qa").mkdir(parents=True)
        (root / "K568").mkdir(parents=True)
        supplement = b"current supplement\n"
        readme = b"current anonymous readme\n"
        run = b"# run repro\n"
        verify = b"# verify supplement\n"
        k_file = b"k568 payload\n"
        (root / "paper/typeset/SUPPLEMENT_v9.1.md").write_bytes(supplement)
        (root / "paper/reproducibility/README_anonymous.md").write_bytes(readme)
        (root / "paper/reproducibility/run_offline_repro.py").write_bytes(run)
        (root / "paper/reproducibility/verify_supplement_v9.1.py").write_bytes(verify)
        (root / "K568/a.txt").write_bytes(k_file)
        (root / "K568/SHA256SUMS").write_bytes(b"repo original manifest\n")
        (root / "K568/k568-complete.bundle").write_bytes(b"omitted bundle\n")
        assets = {
            "README.md": readme,
            "SUPPLEMENT_v9.1.md": b"OLD supplement\n" if stale_supplement else supplement,
            "run_offline_repro.py": run,
            "verify_supplement_v9.1.py": verify,
            "K568/a.txt": k_file,
        }
        assets["K568/SHA256SUMS"] = f"{sha(k_file)}  a.txt\n".encode()
        manifest_lines = [
            f"{sha(data)}  {name}"
            for name, data in sorted(assets.items())
            if name != "SHA256SUMS"
        ]
        assets["SHA256SUMS"] = ("\n".join(manifest_lines) + "\n").encode()
        return root, assets

    def test_fresh_and_stale_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, assets = self._make_mini(Path(tmp), stale_supplement=False)
            detail = preflight.check_package_freshness(root, assets)
            self.assertIn("5 source-backed files", detail)
            self.assertGreaterEqual(preflight.check_manifests(assets)[0], 5)

        with tempfile.TemporaryDirectory() as tmp:
            root, stale = self._make_mini(Path(tmp), stale_supplement=True)
            with self.assertRaises(preflight.CheckError) as ctx:
                preflight.check_package_freshness(root, stale)
            self.assertIn("SUPPLEMENT_v9.1.md", str(ctx.exception))

        with tempfile.TemporaryDirectory() as tmp:
            root, assets = self._make_mini(Path(tmp), stale_supplement=False)
            missing = dict(assets)
            del missing["K568/a.txt"]
            with self.assertRaises(preflight.CheckError) as ctx:
                preflight.check_package_freshness(root, missing)
            self.assertIn("K568 missing", str(ctx.exception))


class ClaimArtifactTests(unittest.TestCase):
    def test_compare_detects_drift_and_normalizes_newlines(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "paper/final-qa").mkdir(parents=True)
            gen_csv = Path(tmp) / "gen.csv"
            gen_md = Path(tmp) / "gen.md"
            gen_csv.write_bytes(b"\xef\xbb\xbfid,status\r\nA,PASS\r\n")
            gen_md.write_bytes(b"# report\r\nlines\r\n")
            (root / "paper/final-qa/claim_checklist_v9.1.csv").write_bytes(
                b"\xef\xbb\xbfid,status\nA,PASS\n"
            )
            (root / "paper/final-qa/CLAIM_CHECK_REPORT_v9.1.md").write_bytes(
                b"# report\nlines\n"
            )
            self.assertIn("match committed", preflight.compare_claim_artifacts(root, gen_csv, gen_md))
            (root / "paper/final-qa/CLAIM_CHECK_REPORT_v9.1.md").write_bytes(
                b"# report\nDRIFT\n"
            )
            with self.assertRaises(preflight.CheckError):
                preflight.compare_claim_artifacts(root, gen_csv, gen_md)

    def test_missing_root_fails_nonzero_without_touching_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "empty"
            root.mkdir()
            out = io.StringIO()
            code = preflight.run_preflight(root, with_repro=False, stream=out)
            self.assertEqual(code, 1)
            text = out.getvalue()
            self.assertIn("[FAIL] Claim verification (read-only)", text)
            self.assertIn("[FAIL] Supplement §8 verifier", text)
            self.assertIn("PREFLIGHT FAIL", text)
            self.assertEqual(list(root.iterdir()), [])


class RealRepositoryTests(unittest.TestCase):
    def test_real_repo_preflight_is_read_only_and_passes(self):
        watched = [
            ROOT / "paper/final-qa/claim_checklist_v9.1.csv",
            ROOT / "paper/final-qa/CLAIM_CHECK_REPORT_v9.1.md",
            ROOT / "paper/typeset/SUPPLEMENT_v9.1.md",
            ROOT / "paper/reproducibility/CogSci-2027-v9.1-anonymous-repro.zip",
            ROOT / "paper/reproducibility/CogSci-2027-v9.1-anonymous-repro.zip.sha256",
            ROOT / "paper/reproducibility/README_anonymous.md",
        ]
        before = {str(p): sha(p.read_bytes()) for p in watched if p.is_file()}
        dir_before = sorted(p.name for p in (ROOT / "paper/final-qa").iterdir())
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + "\n" + result.stderr)
        out = result.stdout
        self.assertIn("[PASS] Claim verification (read-only): 52 PASS / 0 FAIL", out)
        self.assertIn("[PASS] Claim report freshness:", out)
        self.assertIn("[PASS] Supplement §8 verifier:", out)
        self.assertIn("[PASS] Anonymous ZIP SHA-256:", out)
        self.assertIn("[PASS] Anonymous package manifests: top-level 116/116, K568 111/111", out)
        self.assertIn("[PASS] Anonymous package freshness:", out)
        self.assertIn("[PASS] Anonymous package leak scan: 0 hits", out)
        self.assertIn("[SKIP] Offline reproduction", out)
        self.assertIn("PREFLIGHT PASS:", out.splitlines()[-1])
        after = {str(p): sha(p.read_bytes()) for p in watched if p.is_file()}
        self.assertEqual(before, after)
        self.assertEqual(dir_before, sorted(p.name for p in (ROOT / "paper/final-qa").iterdir()))

    @unittest.skipUnless(shutil.which(sys.executable) and importlib.util.find_spec("numpy"), "NumPy not available")
    def test_optional_with_repro_in_temp_package(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--with-repro"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + "\n" + result.stderr)
        self.assertIn("[PASS] Temp package verify_supplement_v9.1.py:", result.stdout)
        self.assertIn("[PASS] Temp package run_offline_repro.py:", result.stdout)
        self.assertIn("10 passed, 0 failed, 0 skipped", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
