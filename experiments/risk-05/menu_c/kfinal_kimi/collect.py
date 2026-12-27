"""Kimi independent replication. One run, audited pauses after each 200. Offline by default."""

import os, sys, re, json, time, gzip, resource, getpass, warnings, urllib.request, subprocess
from pathlib import Path
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kfinal"))
import design as p
from audit import check
import score

sys.path.insert(0, str(HERE.parent / "kpilot"))
import run as pilot
from run import require, now, log, sha, read, save
from export_results import measures

RUN = "rp05-k-final-kimi-01"
TAG = "rp05-k-final-kimi-freeze-v1"
WORK = p.ROOT / "work" / RUN
OUT = p.ROOT / "reports/risk-05-k-final-kimi"
CAP = 300_000_000
HOLD = 13 * 4096 + 68 * 65536
MODEL = "kimi-k3.1-pro"
pilot.MAX_OUT = 65536


def payload(messages):
    return p.encode(
        dict(
            model=MODEL,
            messages=messages,
            reasoning_effort="low",
            stream=True,
            stream_options={"include_usage": True},
            tool_choice="none",
            max_completion_tokens=65536,
        )
    )


def build():
    require(__debug__ and CAP == 300000000 and HOLD == 4509696)
    require(pilot.MAX_IN == 4096 and pilot.MAX_OUT == 65536 and pilot.RATES["K"] == (13, 68))
    require(pilot.BASE["K"] == "https://api.moonshot.cn/v1" and pilot.MODEL["K"] == MODEL)
    for row in (p.HERE / "freeze.sha256").read_text().splitlines():
        digest, path = row.split("  ", 1)
        require(sha((p.ROOT / path).read_bytes()) == digest)
    data = p.build()
    check(data)
    for k, b in p.files(data).items():
        require((p.OUT / "data" / k).read_bytes() == b)
    _, ms, keys, jobs = data
    batch = []
    for i, j in enumerate(jobs, 1):
        m = ms[j["id"]]
        body = payload(m)
        require(i == j["index"] and j["sha256"] == sha(p.encode(p.body(m))) and len(body) < 4096)
        batch.append(
            (
                dict(
                    index=i,
                    block=j["block"],
                    id=j["id"],
                    repeat=j["repeat"],
                    stage=(i - 1) // 200 + 1,
                    message_sha=sha(p.encode(m)),
                    sha256=sha(body),
                ),
                body,
            )
        )
    require(len(batch) == 800 and len(set(b for j, b in batch)) == 416)
    for i in range(0, 800, 200):
        require(sum(j["id"] in keys for j, b in batch[i : i + 200]) == 8)
    return batch


def verify():
    for row in (HERE / "freeze.sha256").read_text().splitlines():
        digest, path = row.split("  ", 1)
        require(sha((p.ROOT / path).read_bytes()) == digest)
    batch = build()
    require([j for j, b in batch] == read(OUT / "schedule.jsonl"))
    return batch


def recover(path):
    buf = path.read_bytes()
    raw = gzip.decompress(buf)
    a = pilot.parse("K", raw)
    i, o, c, w, t = measures(raw, "K")
    require(type(c) == type(w) == int and 0 <= c + w <= i and (t is None or type(t) == int))
    require((i, o) == (a["input"], a["output"]) and 0 < a["micro_cny"] == 13 * i + 68 * o <= HOLD)
    return dict(
        **a,
        cached=c,
        cache_write=w,
        thinking=t,
        raw_sha=sha(buf),
        estimate_e8=a["micro_cny"] * 100 - 1170 * c,
    )


def gate(folder, n):
    """Never continue until armed by a separate verified, zero-length-stop review."""
    ticket = folder / f"allow-{n}"
    ledger = folder / "ledger.jsonl"
    digest = sha(ledger.read_bytes())
    while not ticket.exists():
        time.sleep(5)
    require(not ticket.is_symlink() and ticket.read_text() == digest and sha(ledger.read_bytes()) == digest)


def collect(folder, batch, send, limit=CAP, delay=3.2, width=4, pause=gate, report=True):
    require(0 < limit <= CAP and len(batch) == 800 and 1 <= width <= 4)
    folder.mkdir(mode=0o700, exist_ok=False)
    ledger = folder / "ledger.jsonl"
    log(ledger, dict(event="start", run=RUN, utc=now(), budget=CAP, hold=HOLD))
    peak = upper = estimated = issued = length = invalid = max_output = 0
    receipts = set()
    reason = "complete"
    next_time = 0
    with ThreadPoolExecutor(max_workers=width) as pool:
        for begin in range(0, 800, 4):
            if upper + 4 * HOLD > limit:
                reason = "budget" if limit == CAP else "funds"
                break
            pending = {}

            def settle(f):
                nonlocal upper, estimated, reason, length, invalid, max_output
                k, path = pending.pop(f)
                try:
                    result = f.result()
                    a = recover(path)
                    require(all(a[name] == v for name, v in result.items()) and a["receipt"] not in receipts)
                except Exception as ex:
                    reason = "unknown"
                    log(
                        ledger,
                        dict(
                            event="unknown",
                            utc=now(),
                            index=k,
                            error=type(ex).__name__,
                            http=getattr(ex, "code", None),
                        ),
                    )
                    print(
                        "Stopped new sends. Hold retained.",
                        k,
                        type(ex).__name__,
                        getattr(ex, "code", None),
                        flush=True,
                    )
                    return
                log(ledger, dict(event="settle", utc=now(), index=k, **a))
                receipts.add(a["receipt"])
                upper += a["micro_cny"] - HOLD
                estimated += a["estimate_e8"]
                length += a["finish"] == "length"
                invalid += score.valid(a) is None
                max_output = max(max_output, a["output"])
                if report:
                    print(
                        "Settled",
                        len(receipts),
                        "issued",
                        issued,
                        "length",
                        length,
                        "invalid",
                        invalid,
                        "estimate",
                        estimated / 1e8,
                        "upper",
                        upper / 1e6,
                        "max_out",
                        max_output,
                        flush=True,
                    )

            for j, b in batch[begin : begin + 4]:
                if len(pending) >= width:
                    settle(next(as_completed(list(pending))))
                if reason != "complete":
                    break
                if next_time > time.monotonic():
                    time.sleep(max(0, next_time - time.monotonic()))
                for f in list(pending):
                    if f.done():
                        settle(f)
                if reason != "complete":
                    break
                require(issued + 1 == j["index"] and sha(b) == j["sha256"] and upper + HOLD <= limit)
                log(ledger, dict(event="reserve", utc=now(), hold=HOLD, **j))
                upper += HOLD
                peak = max(upper, peak)
                issued += 1
                dst = folder / f"{issued:04d}.sse.gz"
                f = pool.submit(send, b, dst)
                pending[f] = (issued, dst)
                next_time = time.monotonic() + delay
                if issued == 1:
                    settle(f)
            for f in as_completed(list(pending)):
                settle(f)
            if reason != "complete":
                break
            if issued % 200 == 0:
                require(issued == len(receipts))
                log(
                    ledger,
                    dict(
                        event="checkpoint",
                        utc=now(),
                        n=issued,
                        length=length,
                        invalid=invalid,
                        max_output=max_output,
                        estimate_e8=estimated,
                        upper_micro=upper,
                        peak_micro=peak,
                    ),
                )
                if report:
                    print("Checkpoint", issued, "length", length, "invalid", invalid, flush=True)
                if issued < 800:
                    if length:
                        reason = "truncation"
                        break
                    pause(folder, issued)
                    log(ledger, dict(event="continue", utc=now(), n=issued))
    end = dict(
        event="end",
        utc=now(),
        issued=issued,
        settled=len(receipts),
        length=length,
        invalid=invalid,
        max_output=max_output,
        estimate_e8=estimated,
        upper_micro=upper,
        peak_micro=peak,
        stop=reason,
    )
    log(ledger, end)
    return end


def git(*args):
    return (
        subprocess.check_output(["git", *args], cwd=p.ROOT, stderr=subprocess.DEVNULL, timeout=90)
        .decode()
        .strip()
    )


def claim():
    require(
        git("remote", "get-url", "origin") == "https://github.com/Tritonleo/cogsci-2027-energy-budget.git"
    )
    require(
        git("rev-parse", "HEAD") == git("rev-parse", TAG + "^{commit}") and not git("status", "--porcelain")
    )
    name = RUN + "-started"
    ref = "refs/tags/" + name
    require(not git("ls-remote", "origin", ref))
    git("tag", "-a", name, "-m", "One Kimi replication " + now() + " " + os.urandom(8).hex())
    git("push", "origin", ref + ":" + ref)
    require(git("ls-remote", "origin", ref).split()[0] == git("rev-parse", ref))


def preflight(key):
    with pilot.connect("K", key) as f:
        require(f.status == 200 and MODEL in {m["id"] for m in json.load(f)["data"]})
    request = urllib.request.Request(
        pilot.BASE["K"] + "/users/me/balance", headers={"Authorization": "Bearer " + key}
    )
    with urllib.request.build_opener(pilot.NoRedirect).open(request, timeout=45) as f:
        require(f.status == 200)
        balance = Decimal(str(json.load(f, parse_float=Decimal)["data"]["available_balance"]))
        require(balance.is_finite() and balance > 0)
    print("Model confirmed. Funds cover nominal estimate:", balance >= Decimal("183.06"), flush=True)
    return min(CAP, int(balance * 1_000_000))


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    batch = verify()
    if sys.argv[1:] != ["collect", RUN, "--approved-cny", "300", "--checkpoint", "200"]:
        print("Offline verified 800 requests and four stages. No calls.")
        return
    require(not WORK.exists() and not WORK.is_symlink() and not WORK.parent.is_symlink())
    WORK.parent.mkdir(mode=0o700, exist_ok=True)
    key = os.environ.get("MOONSHOT_API_KEY", "").strip()
    if not key:
        require(os.isatty(0) and os.isatty(2))
        warnings.simplefilter("error", getpass.GetPassWarning)
        key = getpass.getpass("Official Kimi only (hidden): ").strip()
    require(re.fullmatch(r"sk-ms-[a-zA-Z0-9._-]{20,260}", key))
    limit = preflight(key)
    if limit < 4 * HOLD:
        print("Insufficient preflight coverage for first four holds. No requests.")
        return
    claim()
    print("Single-use reservation. First stage starts.", flush=True)
    print(collect(WORK, batch, lambda b, d: pilot.fetch("K", b, {"K": key}, d), limit), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Stopped", type(exc).__name__, getattr(exc, "code", None), flush=True)
        sys.exit(1)
