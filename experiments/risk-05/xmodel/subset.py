"""Select the same preregistered subset from the Stage 1 #10 review snapshot."""
import hashlib
import json
import sys
from pathlib import Path
from schedule import canonical_bytes,load_prompts

HERE=Path(__file__).resolve().parent
SOURCE_SHA="84b07209b9d01345fec9ba03faca801ec12c58d6cc5ff227ec070c14b6696324"


def subset_ids():
    ids=[]
    for i in range(16):
        group=f"K{i+1:02d}"
        forms=("AB","DC","AC","DB")[i%4]
        for arm in ("N","M0","H0"):
            ids.extend(f"{group}-{arm}-{form}" for form in forms)
        mode="M" if (i//4)%2 else "H"
        ids.append(f"{group}-C{mode}{i%2}-Q")
    return sorted(ids)


def select(source):
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:
        raise ValueError("Review #10 has changed. Reconcile the revision before selection.")
    selected=load_prompts(source,subset_ids())
    return b"".join(canonical_bytes(z)+b"\n" for z in selected)


if __name__=="__main__":
    data=select(Path(sys.argv[1]))
    if data!=(HERE/"subset.jsonl").read_bytes():
        raise SystemExit("Snapshot differs")
    print("Byte-identical subset:",len(data.splitlines()))
