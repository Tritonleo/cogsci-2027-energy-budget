"""A single run. No retries, alternate endpoints, unplanned repeats or resumption."""

import getpass, json, os, re, resource, subprocess, sys, time, warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import design as p
from audit import check

sys.path.insert(0, str(p.HERE.parent / "klimit"))
from limit import pilot, recover
from run import require, log, now, sha

RUN = "rp05-k-final-01"
WORK = p.ROOT / "work" / RUN
CAP = 100_000_000
HOLD = 2 * 4096 + 8 * 65536
TZ = timezone(timedelta(hours=8))
TAG = "rp05-k-final-freeze-v1"
CLAIM = RUN + "-started"


def verify():
    require(__debug__ and HOLD == 532480 and CAP == 100000000)
    for line in (p.HERE / "freeze.sha256").read_text().splitlines():
        h, path = line.split("  ", 1)
        require(sha((p.ROOT / path).read_bytes()) == h)
    data = p.build()
    check(data)
    for k, b in p.files(data).items():
        require((p.OUT / "data" / k).read_bytes() == b)
    _, ms, _, jobs = data
    pilot.MAX_OUT = 65536
    require(pilot.BASE["DS"] == "https://api.deepseek.com" and pilot.MODEL["DS"] == "deepseek-flash")
    require(pilot.MAX_IN == 4096 and pilot.RATES["DS"] == (2, 8))
    batch = []
    for i, j in enumerate(jobs, 1):
        body = p.encode(p.body(ms[j["id"]]))
        require(j["index"] == i and j["sha256"] == sha(body) and len(body) < 4096)
        batch.append((j, body))
    return batch


def rate(start, end):
    """Max price including cross-boundary cases, no public-holiday rebate."""
    a, b = [datetime.fromisoformat(s).astimezone(TZ) for s in (start, end)]
    require(a <= b)
    if a.date() != b.date():
        return 2
    if a.weekday() >= 5:
        return 1
    return 2 if any(a.hour < hi and b.hour >= lo for lo, hi in ((9, 12), (14, 18))) else 1


def costs(a, start, end):
    factor = rate(start, end)
    u = a["input"] + 4 * a["output"]
    require(a["micro_cny"] == 2 * u and 0 < 2 * u <= HOLD)
    require(type(a["cached"]) == int and 0 <= a["cached"] <= a["input"])
    return dict(factor=factor, upper_micro=factor * u, estimate_e8=factor * (u * 100 - 98 * a["cached"]))


def collect(folder, batch, send, delay=1.5, budget=CAP, report=True):
    require(0 < budget <= CAP and 0 < len(batch) <= 800 and len(batch) % 4 == 0)
    folder.mkdir(mode=0o700, exist_ok=False)
    ledger = folder / "ledger.jsonl"
    log(ledger, dict(event="start", run=RUN, utc=now(), budget=budget, hold=HOLD))
    peak = total = estimate = issued = 0
    seen = set()
    stop = "complete"
    with ThreadPoolExecutor(max_workers=4) as pool:
        for begin in range(0, len(batch), 4):
            if total + 4 * HOLD > budget:
                stop = "budget"
                break
            pending = {}

            def settle(f):
                nonlocal total, estimate, stop
                i, dst, start = pending.pop(f)
                try:
                    r = f.result()
                    a = recover(dst, dict(cap=65536, hold=HOLD))
                    require(all(a[k] == v for k, v in r.items()) and a["receipt"] not in seen)
                    end = now()
                    c = costs(a, start, end)
                except Exception as exc:
                    stop = "unknown"
                    log(
                        ledger,
                        dict(
                            event="unknown",
                            utc=now(),
                            index=i,
                            error=type(exc).__name__,
                            http=getattr(exc, "code", None),
                        ),
                    )
                    print(
                        "Halt. Retained full hold.",
                        i,
                        type(exc).__name__,
                        getattr(exc, "code", None),
                        flush=True,
                    )
                    return
                log(ledger, dict(event="settle", utc=end, index=i, **a, **c))
                seen.add(a["receipt"])
                total += c["upper_micro"] - HOLD
                estimate += c["estimate_e8"]
                if report:
                    print(
                        "Settled",
                        len(seen),
                        "issued",
                        issued,
                        "estimated",
                        estimate / 1e8,
                        "upper incl. pending",
                        total / 1e6,
                        flush=True,
                    )

            for j, b in batch[begin : begin + 4]:
                if pending:
                    time.sleep(delay)
                for f in list(pending):
                    if f.done():
                        settle(f)
                if stop != "complete":
                    break
                require(issued + 1 == j["index"] and sha(b) == j["sha256"] and total + HOLD <= budget)
                start = now()
                log(ledger, dict(event="reserve", utc=start, **j, hold=HOLD))
                total += HOLD
                peak = max(peak, total)
                issued += 1
                dst = folder / f"{issued:04d}.sse.gz"
                pending[pool.submit(send, b, dst)] = (issued, dst, start)
            for f in as_completed(list(pending)):
                settle(f)
            if stop != "complete":
                break
    end = dict(
        event="end",
        utc=now(),
        issued=issued,
        settled=len(seen),
        upper_micro=total,
        peak_micro=peak,
        estimate_e8=estimate,
        stop=stop,
    )
    log(ledger, end)
    return end


def git(*args):
    return (
        subprocess.check_output(["git", *args], cwd=p.ROOT, stderr=subprocess.DEVNULL, timeout=60)
        .decode()
        .strip()
    )


def claim():
    """Require an empty remote start ref. A fresh tag object prevents duplicate launches."""
    require(
        git("remote", "get-url", "origin") == "https://github.com/Tritonleo/cogsci-2027-energy-budget.git"
    )
    head = git("rev-parse", "HEAD")
    require(head == git("rev-parse", TAG + "^{commit}"))
    require(not git("status", "--porcelain", "--untracked-files=normal"))
    ref = "refs/tags/" + CLAIM
    require(not git("ls-remote", "origin", ref))
    git("tag", "-a", CLAIM, "-m", "Single-use run reservation " + now() + " " + os.urandom(8).hex())
    git("push", "origin", ref + ":" + ref)
    require(git("ls-remote", "origin", ref).split()[0] == git("rev-parse", ref))


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    batch = verify()
    if sys.argv[1:] != ["collect", RUN, "--approved-cny", "100"]:
        print("Offline verified", len(batch), "positions, no requests")
        return
    require(not WORK.exists() and not WORK.is_symlink() and not WORK.parent.is_symlink())
    WORK.parent.mkdir(mode=0o700, exist_ok=True)
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key:
        require(os.isatty(0) and os.isatty(2))
        warnings.simplefilter("error", getpass.GetPassWarning)
        key = getpass.getpass("Official DeepSeek only (hidden): ").strip()
    require(re.fullmatch(r"sk-(?!ms-)[a-zA-Z0-9._-]{20,260}", key))
    with pilot.connect("DS", key) as resp:
        require(resp.status == 200 and "deepseek-flash" in {m["id"] for m in json.load(resp)["data"]})
    claim()
    print("Single-use run reserved. Starting.", flush=True)
    print(collect(WORK, batch, lambda b, d: pilot.fetch("DS", b, {"DS": key}, d)), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Stopped", type(exc).__name__, getattr(exc, "code", None), flush=True)
        sys.exit(1)
