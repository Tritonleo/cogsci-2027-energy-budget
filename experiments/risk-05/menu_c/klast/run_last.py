"""One approved last DeepSeek experiment, no paid operation in the default mode."""

import csv
import getpass
import json
import os
from pathlib import Path
import re
import resource
import sys
import time
import warnings
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "reports/risk-05-k-last"
RUN = "rp05-k-last-01"
WORK = ROOT / "work" / RUN
TAG = "rp05-k-last-freeze-v1"
START = RUN + "-started"
HOLD = 532480
CAP = 60000000
LIMIT = 4
BEGIN = "2026-12-28T12:00"
LAST_START = "2026-12-28T13:00"
sys.path.insert(0, str(HERE.parent / "kfinal"))
from collect import pilot, recover, costs, git, log, now, sha, require
import design as original


def verify():
    require(__debug__ and original.ROOT == ROOT and pilot.ROOT == ROOT)
    for line in (HERE / "freeze.sha256").read_text().splitlines():
        h, path = line.split("  ", 1)
        require(sha((ROOT / path).read_bytes()) == h)
    pilot.MAX_OUT = 65536
    require(
        pilot.BASE["DS"] == "https://api.deepseek.com"
        and pilot.MODEL["DS"] == "deepseek-flash"
    )
    require(
        pilot.RATES["DS"] == (2, 8)
        and pilot.MAX_IN == 4096
        and HOLD == 4096 * 2 + 8 * 65536
    )
    q = {row["id"]: row for row in pilot.read(OUT / "questions.jsonl")}
    with (OUT / "schedule.csv").open(encoding="utf-8-sig") as f:
        jobs = list(csv.DictReader(f))
    batch = []
    for idx, j in enumerate(jobs, 1):
        v = q[j["id"]]
        messages = [
            dict(role="system", content=v["system"]),
            dict(role="user", content=v["question"]),
        ]
        b = pilot.encode(original.body(messages))
        require(b == pilot.body("DS", dict(system=v["system"], prompt=v["question"])))
        require(int(j["index"]) == idx and len(b) < 4096)
        require(int(j["repeat"]) == 1 + (idx > 160))
        batch.append(
            (dict(index=idx, id=j["id"], repeat=int(j["repeat"]), sha256=sha(b)), b)
        )
    require(len(batch) == 320 and len(q) == len(set(b for _, b in batch)) == 160)
    require(len(set((j["id"], j["repeat"]) for j, b in batch)) == 320)
    return batch


def claim():
    # Unique annotated remote tag is the cross-workspace one-shot lock.
    require(
        git("remote", "get-url", "origin")
        == "https://github.com/Tritonleo/cogsci-2027-energy-budget.git"
    )
    require(
        not git("status", "--porcelain") and not WORK.exists() and not WORK.is_symlink()
    )
    head = git("rev-parse", "HEAD")
    require(
        git("rev-parse", TAG + "^{commit}")
        == head
        == git("ls-remote", "origin", "refs/tags/" + TAG).split()[0]
    )
    ref = "refs/tags/" + START
    require(not git("ls-remote", "origin", ref))
    git(
        "tag",
        "-a",
        START,
        "-m",
        "One authorized acquisition " + now() + " " + os.urandom(8).hex(),
    )
    git("push", "origin", ref + ":" + ref)
    require(git("ls-remote", "origin", ref).split()[0] == git("rev-parse", ref))


def receive(body, dst, key):
    live = pilot.fetch("DS", body, {"DS": key}, dst)
    a = recover(dst, dict(cap=65536, hold=HOLD))
    require(all(a[k] == v for k, v in live.items()))
    return a


def collect(folder, batch, send, cap=CAP, limit=LIMIT, delay=1.5):
    require(len(batch) == 320 and 0 < cap <= CAP and 1 <= limit <= LIMIT)
    folder.mkdir(mode=0o700, exist_ok=False)
    ledger = folder / "ledger.jsonl"
    log(
        ledger,
        dict(event="start", utc=now(), run=RUN, budget=cap, hold=HOLD, workers=limit),
    )
    pending = {}
    receipts = set()
    issued = upper = guard = estimate = peak = truncated = invalid = unknown = 0
    stop = ""
    next_time = 0

    def state(event):
        line = dict(
            event=event,
            utc=now(),
            issued=issued,
            settled=len(receipts),
            unknown=unknown,
            truncated=truncated,
            invalid=invalid,
            upper_micro=upper,
            peak_micro=peak,
            peak_rate_holds_micro=guard,
            estimate_e8=estimate,
            stop=stop,
        )
        log(ledger, line)
        print(json.dumps(line), flush=True)
        return line

    with ThreadPoolExecutor(max_workers=limit) as pool:
        for end in (160, 320):
            while pending or (not stop and issued < end):
                ready = [f for f in pending if f.done()]
                for f in ready:
                    index, start = pending.pop(f)
                    try:
                        a = f.result()
                        require(
                            a["receipt"] not in receipts
                            and a["model"] == "deepseek-flash"
                        )
                        t = now()
                        c = costs(a, start, t)
                    except Exception as exc:
                        stop = "unknown"
                        unknown += 1
                        log(
                            ledger,
                            dict(
                                event="unknown",
                                utc=now(),
                                index=index,
                                error=type(exc).__name__,
                                http=getattr(exc, "code", None),
                            ),
                        )
                        print(
                            "Outstanding hold",
                            index,
                            type(exc).__name__,
                            getattr(exc, "code", None),
                            flush=True,
                        )
                        continue
                    log(ledger, dict(event="settle", utc=t, index=index, **a, **c))
                    upper += c["upper_micro"] - HOLD
                    guard += a["micro_cny"] - HOLD
                    require(0 <= upper <= guard <= cap)
                    estimate += c["estimate_e8"]
                    receipts.add(a["receipt"])
                    if a["finish"] == "length":
                        truncated += 1
                        stop = stop or "length"
                    if a["finish"] != "stop" or a["answer"].strip() not in ("甲", "乙"):
                        invalid += 1
                        if invalid > 4:
                            stop = stop or "invalid"
                    if len(receipts) % 10 == 0 or len(receipts) == 1:
                        print(
                            "Settled",
                            len(receipts),
                            "issued",
                            issued,
                            "estimate",
                            round(estimate / 1e8, 5),
                            "upper incl. pending",
                            upper / 1e6,
                            "invalid",
                            invalid,
                            "truncated",
                            truncated,
                            flush=True,
                        )
                if (
                    not stop
                    and issued < end
                    and guard + HOLD <= cap
                    and len(pending) < limit
                ):
                    gap = next_time - time.monotonic()
                    if gap > 0:
                        time.sleep(gap)
                        continue
                    j, b = batch[issued]
                    require(j["index"] == issued + 1 and sha(b) == j["sha256"])
                    start = now()
                    log(ledger, dict(event="reserve", utc=start, hold=HOLD, **j))
                    issued += 1
                    upper += HOLD
                    guard += HOLD
                    peak = max(peak, guard)
                    pending[pool.submit(send, b, folder / f"{issued:04d}.sse.gz")] = (
                        issued,
                        start,
                    )
                    next_time = time.monotonic() + delay
                    continue
                if pending:
                    wait(pending, return_when=FIRST_COMPLETED)
                elif not stop and issued < end:
                    stop = "budget"
            if stop:
                break
            require(
                len(receipts) == issued == end
                and not (truncated or unknown)
                and invalid <= 4
                and upper <= guard <= cap
            )
            if end == 160:
                state("half")
        stop = stop or "complete"
    return state("end")


def start_allowed():
    from datetime import datetime, timezone, timedelta

    local = datetime.now(timezone(timedelta(hours=8)))
    return BEGIN <= local.isoformat(timespec="minutes")[:16] < LAST_START


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    batch = verify()
    if sys.argv[1:] != ["collect", RUN, "--approved-cny", "60"]:
        print("Offline only:", len(batch), "positions verified")
        return
    require(
        not WORK.parent.is_symlink() and not WORK.exists() and not WORK.is_symlink()
    )
    WORK.parent.mkdir(mode=0o700, exist_ok=True)
    require(start_allowed())
    key = os.environ.pop("DEEPSEEK_API_KEY", "").strip()
    if not key:
        require(os.isatty(0) and os.isatty(2))
        warnings.simplefilter("error", getpass.GetPassWarning)
        key = getpass.getpass("DeepSeek official (hidden): ").strip()
    require(re.fullmatch(r"sk-(?!ms-)[a-zA-Z0-9._-]{20,260}", key))
    with pilot.connect("DS", key) as resp:
        require(
            resp.status == 200
            and "deepseek-flash" in {r["id"] for r in json.load(resp)["data"]}
        )
    require(start_allowed())
    claim()
    require(start_allowed())
    print("Model verified and single-run tag claimed.", flush=True)
    collect(WORK, batch, lambda b, p: receive(b, p, key))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("Stopped", type(e).__name__, getattr(e, "code", None), flush=True)
        sys.exit(1)
