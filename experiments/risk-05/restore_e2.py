"""Restore selected data files from a single snapshot. Never extract code or paths."""
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import collect_e2 as c
from resume_e2 import require, inspect, FILES


def unpack(parts, root):
    require(parts and len(set(parts)) == len(parts), "Missing or repeated input file.")
    if len(parts) > 1 or parts[0].name.startswith("E2-00"):
        names = [p.name for p in parts]
        expected = {f"E2-{i+1:03d}-of-{len(parts):03d}.zip" for i in range(len(parts))}
        require(set(names) == expected, "Select all numbered ZIP parts from the same snapshot.")
    total = 0
    prefixes = set()
    for part in parts:
        with zipfile.ZipFile(part) as z:
            for info in z.infolist():
                base, _, name = info.filename.replace(chr(92), "/").rpartition("/")
                if not FILES.fullmatch(name) or (base and base.split("/")[-1] != "e2-data"):
                    continue
                prefixes.add(base)
                require(len(prefixes) == 1, "Multiple data roots in archive.")
                total += info.file_size
                require(total <= 2**30 and info.file_size <= 256*2**20, "Oversized archive.")
                data = z.read(info)
                require(not re.search(rb"sk-[a-zA-Z0-9_-]{16,}", data), "Potential credential in data.")
                with (root/name).open("xb") as out:
                    out.write(data)


def restore(parts):
    os.umask(0o077)
    with c.exclusive(c.BASE):
        require(not c.RAW.exists() and not c.RAW.is_symlink(), "Existing e2-data left untouched.")
        plan = c.verify()
        with tempfile.TemporaryDirectory(dir=c.BASE, prefix="restore-") as tmp:
            root = Path(tmp) / "e2-data"
            root.mkdir(mode=0o700)
            unpack(parts, root)
            inspect(root, plan)
            root.rename(c.RAW)
        print("Verified checkpoint installed. No requests made.")


if __name__ == "__main__":
    try:
        restore([Path(p) for p in sys.argv[1:]])
    except Exception as exc:
        raise SystemExit("Restore stopped: " + type(exc).__name__) from None
