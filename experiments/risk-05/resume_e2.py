"""E2 noon continuation. The default command is a local inspection only."""
import hashlib
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import collect_e2 as c
import retry_e2 as retry

KEYS = {"DS": "DEEPSEEK_API_KEY", "Q": "OPENROUTER_API_KEY"}
FILES = re.compile(r"(?:events\.jsonl|(?:DS|Q)-(?:(?:holds|answers)\.jsonl|frames-\d{2}\.gz))")


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


# Only this final, manually reconciled snapshot has permission to continue
# after an interrupted writer. Later interruptions require their own review.
SNAPSHOT = "52f7c58ff19cdb6093685e9e47b0acce39db20d85b9d386c783b8b6f2ab375ed"
PREFIX = {"DS-holds.jsonl": 645696, "DS-answers.jsonl": 37156378, "events.jsonl": 1257}
UNSETTLED = retry.UNSETTLED
Q_STOP = "1b5cbce1632b819efe485c8315aa3b1c73ccb28ff938fdaf159abd990422f55c"
Q_REVIEWED = {"E2-0544":Q_STOP,
              "E2-2410":"e95f07e646baa436632b01c6575732a21e0e70163248a44337c3ee39061e8c8c"}
Q_CHECKPOINT = "2bc2580a85e1c37b698b719ed6c62dbf4555e05dc651b530e774967cea368937"


def check_q_checkpoint(root, stages, spent):
    """Require the exact reviewed checkpoint. A new stop needs separate review."""
    require(stages == ["Q"] and spent == 72251953, "Unexpected stage or combined budget.")
    files = [*root.iterdir(), *(root.parent / retry.DATA).iterdir()]
    rows = []
    for file in sorted(files):
        require(file.is_file() and not file.is_symlink(), "Invalid checkpoint path")
        with file.open("rb") as src:
            digest = hashlib.file_digest(src,"sha256").hexdigest()
        rows.append(f"{digest}  {file.relative_to(root.parent).as_posix()}\n")
    require(c.sha("".join(rows).encode()) == Q_CHECKPOINT, "Not the authorized Qwen checkpoint.")
    holds = c.read(root / "Q-holds.jsonl")
    require(len(holds)==2448 and holds[-1]["ticket"]=="E2-2448", "Wrong Qwen offset.")


def check_handoff(root, holds, answers):
    records = []
    for name in sorted([*PREFIX, *(f"DS-frames-{i:02d}.gz" for i in range(70))]):
        with (root / name).open("rb") as file:
            data = file.read(PREFIX.get(name, -1))
        records.append(f"{name} {len(data)} {hashlib.sha256(data).hexdigest()}\n")
    require(hashlib.sha256("".join(records).encode()).hexdigest()==SNAPSHOT,
            "Handoff prefixes or raw frames changed.")
    gap = {("DS", f"E2-{i:04d}") for i in UNSETTLED}
    require(set(holds)-set(answers)==gap, "New unsettled ticket or altered old ticket.")
    for ticket, digest in Q_REVIEWED.items():
        if ("Q",ticket) in holds:
            require(c.sha(c.encode(answers["Q",ticket]))==digest, "Changed Qwen redaction.")
    require(all((k=="DS" and int(t[3:])<=1177) or (k=="Q" and t in Q_REVIEWED and
                 r.get("error")=="redacted" and c.sha(c.encode(r))==Q_REVIEWED[t]) for (k,t),r in answers.items()
                if r.get("error") or not r.get("sent")), "New provider/transport error.")
    initial = [("DS", f"E2-{i:04d}") for i in range(1,2243)]
    require(sum(answers.get(key, holds[key])["micro_cny"] for key in initial)==49334157,
            "Handoff budget mismatch.")

def inspect(root, plan):
    """Rebuild charges and replay frames without scoring the experimental results."""
    require(root.is_dir() and not root.is_symlink(), "Missing original e2-data. No dispatch.")
    for f in root.iterdir():
        require(not f.is_symlink() and f.is_file() and FILES.fullmatch(f.name),
                "Unexpected file in e2-data. Review the snapshot.")
    holds, answers, spent = c.recover(root, plan)
    require(holds, "Refusing an empty or unverified checkpoint.")
    held = Counter(k for k, t in holds)
    received = Counter(k for k, t in answers)
    for k in c.MODEL:
        print(k, "reserved tickets", held[k], "responses", received[k],
              "unsettled", held[k]-received[k], "not reserved", len(plan)-held[k])
    events = c.read(root / "events.jsonl")
    require(events, "Missing event ledger. No dispatch.")
    handoff = any(ev.get("kind")=="pause_reconciliation" for ev in events)
    if handoff:
        check_handoff(root, holds, answers)
    last = {}
    for index,ev in enumerate(events):
        k = ev.get("model")
        if handoff and index==1:
            require(k=="DS" and ev["kind"]=="pause_reconciliation" and
                    ev["sent"]==ev["archived"]==509 and ev["spent_micro"]==13816606,
                    "Original reconciliation event missing.")
            continue
        require(k in c.MODEL and ev.get("kind") in ("start", "end"), "Unexpected event.")
        if ev["kind"] == "start":
            require(ev["run"] == c.RUN and ev["digest"] == c.DIGEST and
                    0 <= ev["from_index"] <= held[k], "Wrong batch or truncated snapshot.")
        else:
            require(ev["sent"] <= held[k] and ev["archived"] <= received[k] and
                    ev["spent_micro"] <= spent, "Missing ledger entries or cost mismatch.")
        last[k] = ev
    require(set(held) == set(last), "Model ledger does not match event history.")
    from analyze_e2 import audit
    replay = SimpleNamespace(RAW=root, sha=c.sha, parse=c.parse, HOLD=c.HOLD, allowed=c.allowed)
    seen = set()
    money = 0
    tickets = [p["ticket"] for p in plan]
    for k in c.MODEL:
        _, bill = audit(k, tickets, holds, answers, seen, replay)
        money += bill["reserved_micro"]
        if held[k]:
            ev = last[k]
            if handoff and k=="DS" and len(events)==5 and ev is events[4]:
                require(held[k]==2242 and received[k]==2218 and spent==49334157,
                        "Unexpected handoff length.")
                continue
            require(ev["kind"] == "end" and ev["sent"] == held[k] and
                    ev["archived"] == received[k], "Unclosed run. Verify original machine and checkpoint.")
    expected = 49334157 if handoff and len(events)==5 else events[-1]["spent_micro"]
    require(money == spent == expected, "Combined event and ticket costs disagree.")
    require(handoff or not any(r.get("error") or not r.get("sent") for r in answers.values()),
            "Prior provider/dispatch error. Review before continuing.")
    stages = [k for k in c.MODEL if held[k] < len(plan)]
    if handoff:
        supplemental = retry.audit(root, plan, holds, answers, spent)
        if supplemental is None:
            if "DS" not in stages:
                stages.insert(0,"DS")
            print("DeepSeek supplemental: 24 pending, original reservations unchanged.")
        else:
            extra = supplemental[1]["reserved_micro"]
            spent += extra
            print("DeepSeek supplemental: 24 archived, exposure CNY",extra/1e6)
    print("Combined CNY incl. pending %.6f, remaining %.6f" %
          (spent/1e6, (c.LIMIT-spent)/1e6))
    return stages, spent


def window():
    now = datetime.fromisoformat(c.now())
    require(c.NOON_START <= now < c.NOON_END or c.Q_START <= now < c.Q_END,
            "Outside approved window. No new requests.")



def run_stage(k, key, plan, holds, replies, spent):
    ds_held = sum(m=="DS" for m,t in holds)
    if k=="DS":
        require(not (c.RAW.parent/retry.DATA).exists(), "Prior supplemental dispatch found.")
        if ds_held<len(plan):
            window()
            result = c.collect(k, key, plan, root=c.RAW, workers=24)
            require(result["stop"]=="complete", "DS stopped. Review before continuing.")
        window()
        holds,replies,spent = c.recover(c.RAW,plan)
        check_handoff(c.RAW,holds,replies)
        retry.dispatch(c.RAW,plan,key)
    else:
        verified = retry.audit(c.RAW,plan,holds,replies,spent)
        require(k=="Q" and verified is not None, "Complete the 24 attempts before Qwen.")
        _,bill,extra_ids = verified
        cap = c.LIMIT - bill["reserved_micro"]
        require(spent+c.HOLD["Q"]<=cap, "No room under combined ceiling.")
        window()
        result=c.collect(k,key,plan,root=c.RAW,workers=32,limit=cap,prior_ids=extra_ids)
        require(result["stop"]=="complete", "Qwen stopped. Review before continuing.")


def run(mode, key_source=None):
    require(mode in ("inspect", "collect"), "Use inspect or collect.")
    os.umask(0o077)
    with c.exclusive(c.BASE):
        plan = c.verify()
        stages, spent = inspect(c.RAW, plan)
        if not stages:
            print("All tickets reserved. Do not resend.")
            return
        if mode == "inspect":
            return
        window()
        if datetime.fromisoformat(c.now()) >= c.Q_START:
            check_q_checkpoint(c.RAW, stages, spent)
        require(spent + c.HOLD[stages[0]] <= c.LIMIT, "Insufficient remaining budget.")
        # Do not open any credential source before checking the archive, time and cap.
        keys = (key_source(stages) if key_source is not None else
                {k: os.environ.get(KEYS[k], "").strip() for k in stages})
        require(all(keys.get(k) for k in stages), "Missing protected binding. No calls.")
        for k in stages:
            window()
            c.preflight(k, keys[k])
        for k in stages:
            if k != stages[0]:
                window()
                c.preflight(k, keys[k])
            plan = c.verify()
            holds, replies, spent = c.recover(c.RAW, plan)
            check_handoff(c.RAW,holds,replies)
            if datetime.fromisoformat(c.now()) >= c.Q_START:
                require(k=="Q" and spent==71726841, "Wrong configuration or original ledger.")
                check_q_checkpoint(c.RAW, stages, spent + 525112)
            run_stage(k, keys.pop(k), plan, holds, replies, spent)
        inspect(c.RAW, plan)


if __name__ == "__main__":
    try:
        require(len(sys.argv) <= 2, "Too many arguments.")
        run(sys.argv[1] if len(sys.argv) == 2 else "inspect")
    except Exception as exc:
        raise SystemExit("Offline integrity or runtime error: " + type(exc).__name__) from None
