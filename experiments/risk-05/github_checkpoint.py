"""Read-only branch discovery. Never check out, import, or run a handoff's code."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import collect_e2 as c
from resume_e2 import FILES, SNAPSHOT, inspect, require

ORIGIN = "https://github.com/Tritonleo/cogsci-2027-energy-budget.git"
SOURCE = "f8906728ce640b03a497434d65493be60ee2bdc2"
TREE = "f206f01d05335f5e0769236549be4db19a5a0d16"
PARTIAL = SNAPSHOT
BASELINE = c.BASE.parents[1] / "work" / "original-heads.refs"


def git(*args):
    return subprocess.check_output(["git","--no-replace-objects",*args],cwd=c.BASE,timeout=180)


def refs(raw):
    return {ref:head for head,ref in (line.split("\t",1) for line in raw.decode().splitlines())}


def current():
    require(git("remote","get-url","origin").decode().strip()==ORIGIN, "Wrong remote")
    return refs(git("ls-remote","--heads","origin"))


def candidates():
    heads = current()
    original = refs(BASELINE.read_bytes()) if BASELINE.exists() else {}
    out = {}
    for ref,head in heads.items():
        if original.get(ref)==head and head!=SOURCE:
            continue
        require(re.fullmatch("[0-9a-f]{40}",head),"Unexpected revision")
        if subprocess.run(["git","cat-file","-e",head+"^{commit}"],cwd=c.BASE,
                          stderr=subprocess.DEVNULL).returncode:
            git("fetch","--no-tags","--no-recurse-submodules","--no-write-fetch-head","origin",head)
        paths = git("ls-tree","--full-tree","-r","-z","--name-only",head).split(b"\0")
        names = [p.split(b"/")[-1] for p in paths]
        if not any(n in (b"DS-holds.jsonl",b"Q-holds.jsonl") and
                   (b"/e2-data/" in b"/"+p or b"/" not in p) for n,p in zip(names,paths)):
            if any(n.lower()==b"energy.zip" or (n.lower().endswith(b".zip") and b"e2" in n.lower())
                   for n in names):
                print("Review ZIP on",ascii(ref),head)
                out.setdefault(head,[]).append(ref)
            continue
        print("E2 checkpoint",ascii(ref),head)
        out.setdefault(head,[]).append(ref)
    return out


def copy_snapshot(revision,root):
    require(revision==SOURCE,"New snapshot needs independent reconciliation")
    tree=git("rev-parse",revision+":experiments/risk-05/e2-data").decode().strip()
    require(tree==TREE,"Unexpected tree")
    rows=[]
    for item in git("ls-tree","-z","--full-tree",tree).split(b"\0"):
        if not item:continue
        spec,name=item.decode().split("\t",1)
        require(FILES.fullmatch(name) and re.fullmatch("100644 blob [0-9a-f]{40}",spec),"Unexpected file")
        data=git("cat-file","blob",spec.split()[2])
        rows.append((name,len(data),hashlib.sha256(data).hexdigest()))
        with (root/name).open("xb") as out:out.write(data)
    digest=hashlib.sha256("".join("%s %d %s\n"%t for t in sorted(rows)).encode()).hexdigest()
    require(len(rows)==73 and digest==PARTIAL,"Archive digest mismatch")


def restore(revision):
    with c.exclusive(c.BASE):
        require(not c.RAW.exists() and not c.RAW.is_symlink(),"Existing working data preserved.")
        require(set(candidates())=={revision},"Remote checkpoint changed or ambiguous.")
        plan=c.verify()
        with tempfile.TemporaryDirectory(dir=c.BASE,prefix="restore-") as folder:
            dest=Path(folder)/"e2-data"
            dest.mkdir(mode=0o700)
            copy_snapshot(revision,dest)
            inspect(dest,plan)
            require(set(candidates())=={revision},"Source changed while verifying.")
            dest.rename(c.RAW)
        print("Restored. No model calls.")


if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)==1:
        print("Distinct candidate commits",len(candidates()))
    elif len(sys.argv)==3 and sys.argv[1]=="restore":
        restore(sys.argv[2])
    else:
        raise SystemExit("Expected no arguments or restore COMMIT")
