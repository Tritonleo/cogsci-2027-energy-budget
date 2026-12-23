"""Reproduce only the DS descriptive report after its single-stage archive is sealed.

The original two-configuration report and its sequential tests remain frozen.
No network calls. No substitution of missing answers or absent configurations.
"""
import hashlib
import sys

import analyze_e2 as a
import collect_e2 as c
import experiment2 as e
import seal_e2 as seal
from analyze_e2 import require


def inventory(base):
    folder = base / "e2-data"
    path = base / "archive-DS.sha256"
    require(path.is_file() and not path.is_symlink() and not folder.is_symlink(), "Missing DS seal")
    require(not (base / "archive-Q.sha256").exists(), "Wrong scope for this report")
    names = [f"DS-frames-{i:02d}.gz" for i in range(94)] + ["DS-holds.jsonl", "DS-answers.jsonl"]
    require({f.name for f in folder.iterdir()} == set(names) | {"events.jsonl"}, "Archive inventory")
    manifest = path.read_bytes()
    expected = []
    for name in names:
        f = folder / name
        require(f.is_file() and not f.is_symlink() and f.resolve().parent == base.resolve() / "e2-data", name)
        expected.append(f"{seal.sha_file(f)}  e2-data/{name}\n")
    require(manifest == "".join(expected).encode(), "Hash or path mismatch")
    return hashlib.sha256(manifest).hexdigest()


def chain(z):
    t = z["free"]["T2"]
    require(z["descriptive_only"] and z["quality"]["free"]["valid"] < 2008, "Wrong inference scope")
    source_ok = z["source_quality_ok"] and all(
        z["source_delta"][f"{r}_pooled"]["mean_bounds"][0] > 0 for r in "PD")
    return dict(DS_T2=dict(tested=False, passed=False, bounds=t["mean_bounds"],
                           ci=t["sensitivity_interval"], source_diagnostic=source_ok,
                           role_pattern=False, baseline_advantage=False))


def transport(plan, replies):
    for ticket in plan:
        r = replies["DS", ticket]
        u = r.get("usage") or {}
        yield dict(ticket=ticket, configuration="DS", error=r.get("error", ""), http=r.get("http", ""),
                   done=int(r.get("done", False)), dispatch="sent" if r["sent"] else "unsent",
                   input_tokens=u.get("prompt_tokens", ""), output_tokens=u.get("completion_tokens", ""),
                   reasoning_tokens=(u.get("completion_tokens_details") or {}).get("reasoning_tokens", ""),
                   assumed_micro_cny=r["micro_cny"])


def run():
    if not __debug__ or not sys.flags.utf8_mode:
        raise RuntimeError("Enable UTF-8 and assertions")
    require(c.BASE == a.BASE and c.RUN == a.RUN and c.RAW == a.BASE / "e2-data", "Wrong collector")
    archive_hash = inventory(c.BASE)
    frozen = c.verify()
    plan = e.schedule(2)
    require(frozen == list(e.packets(plan)), "Schedule mismatch")
    hs, rs, total = c.recover(c.RAW, frozen)
    require(set(hs) == set(rs) == {("DS", t) for t in plan}, "Incomplete or mixed archive")
    used, peak = seal.check_cap(hs, rs)
    require(used == total <= peak <= c.LIMIT, "Ledger exposure")
    answers, bill = a.audit("DS", plan, hs, rs, set(), c)
    require(bill["reserved_micro"] == total and bill["n_sent"] == len(plan), "Ledger mismatch")
    rows = list(transport(plan, rs))
    del hs, rs
    result, details = a.extended(plan, answers)
    result.update(billing=bill, configuration="DS", run_id=c.RUN, archive_sha256=archive_hash,
                  schedule_sha256=c.DIGEST)
    seq = chain(result["frozen"])
    out = a.OUT
    require(not any(out.glob("Q-*")), "Results folder already includes another configuration")
    out.mkdir(parents=True, exist_ok=True)
    path = out / "DS-scoring.jsonl"
    path.write_bytes(b"".join(c.encode(r) + b"\n" for r in answers.values()))
    identity, checked = e.verified_responses(path, plan)
    require(identity == ("DS", c.RUN) and checked == answers, "Projection failed round trip")
    a.write(out / "DS-summary.json", result)
    for name, data in details.items():
        a.table(out / f"DS-{name}.csv", data)
    a.table(out / "transport.csv", rows)
    a.write(out / "sequence.json", seq)
    a.write(out / "billing.json", dict(run_id=c.RUN, reserved_micro=total, limit_micro=c.LIMIT,
            peak_micro=peak, cny_estimate=bill["cny_estimate"], unknown_micro=bill["unknown_micro"],
            configurations={"DS": bill}))
    print("Verified DS only. Descriptive report ready for independent verification.")


if __name__ == "__main__":
    with c.exclusive(c.BASE):
        run()
