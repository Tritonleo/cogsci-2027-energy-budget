"""Offline E2 audit and scoring. Both archive inventories are mandatory.

Run python -B -X utf8 analyze_e2.py after archiving both configurations.
The replay uses no API keys or requests. Outputs contain final answers only.
"""
import csv
import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import mean, stdev

import experiment2 as e
import score

BASE = Path(__file__).resolve().parent
OUT = BASE.parents[1] / "reports" / "risk-05-e2"
RUN = "05-e2-20261222-v1"
MODELS = ("DS", "Q")  # Confirmatory order, independent of collection order.
FX = Decimal("7.1782") / Decimal("1.0707")
LETTERS = ("甲", "乙")
METRICS = ("T2", "P_same", "D_same", "P_split", "D_split", "P_pooled", "D_pooled")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def archive_inventory(base):
    """Require both manifests before opening any of the archived files."""
    manifests = {k: (base / f"archive-{k}.sha256").read_bytes() for k in MODELS}
    files, hashes = {}, {}
    for k, blob in manifests.items():
        hashes[k] = hashlib.sha256(blob).hexdigest()
        for line in blob.decode("utf-8-sig").splitlines():
            digest, sep, path = line.partition("  ")
            require(sep and re.fullmatch("[0-9a-f]{64}", digest), "Invalid archive digest")
            require(re.fullmatch(rf"e2-data/({k}-(?:answers|holds)\.jsonl|{k}-frames-\d+\.gz|events\.jsonl)", path),
                    "Unexpected archive path")
            require(path not in files, "Duplicate archive path")
            files[path] = digest
        for ledger in ("answers", "holds"):
            require(f"e2-data/{k}-{ledger}.jsonl" in files, f"Incomplete {k} inventory")
    for path, digest in files.items():
        file = base / path
        require(not file.is_symlink() and file.resolve().parent == base.resolve() / "e2-data",
                "Archive path escapes data directory")
        with file.open("rb") as src:
            require(hashlib.file_digest(src, "sha256").hexdigest() == digest, f"Hash mismatch: {path}")
    actual = {f"e2-data/{f.name}" for f in (base / "e2-data").glob("*-frames-*.gz")}
    require(actual == {p for p in files if p.endswith(".gz")}, "Frame inventory mismatch")
    return hashes


def audit(k, plan, holds, replies, seen_ids, collector):
    """Audit every reserved slot and reconstruct final text and usage from its frame."""
    counts, models, providers, finishes = Counter(), Counter(), Counter(), Counter()
    projected, offsets = {}, Counter()
    usd, ds_micro = Decimal(0), Decimal(0)
    # Answers were appended in completion order. Verify their offsets in that order.
    for (model, ticket), r in replies.items():
        if model != k:
            continue
        frame = f"{k}-frames-{(int(ticket[3:])-1)//32:02d}.gz"
        require(r["frame"] == frame and r["offset"] == offsets[frame] and r["size"] > 0,
                f"Invalid frame range {k} {ticket}")
        with (collector.RAW / frame).open("rb") as src:
            src.seek(r["offset"])
            raw = gzip.decompress(src.read(r["size"]))
        offsets[frame] += r["size"]
        require(collector.sha(raw) == r["raw_sha256"], f"Damaged response {k} {ticket}")
        require(type(r["sent"]) is bool, f"Invalid sent flag {k} {ticket}")
        if r.get("error"):
            require(r["micro_cny"] == collector.HOLD[k], "Under-reserved failed request")
            counts["unknown_micro"] += r["micro_cny"]
        else:
            require(r["sent"] and r["http"] == 200, "Incomplete transport")
            rebuilt = {"begin": r["begin"], "end": r["end"]}
            collector.parse(k, rebuilt, raw)
            require(all(r.get(name) == rebuilt[name] for name in
                        ("answer", "finish", "usage", "models", "providers", "response_ids", "done", "micro_cny")),
                    f"Response disagrees with ledger {k} {ticket}")
            u = r["usage"]
            counts["input"] += u["prompt_tokens"]
            counts["cache_hit"] += (u.get("prompt_cache_hit_tokens") or
                                    (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
            counts["output"] += u["completion_tokens"]
            counts["reason_tokens"] += (u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
            models.update(r["models"])
            providers.update(r["providers"])
            if k == "Q":
                usd += Decimal(str(u["cost"]))
            else:
                h = u.get("prompt_cache_hit_tokens") or 0
                factor = 1 if all(collector.allowed(k, r[x]) for x in ("begin", "end")) else 2
                ds_micro += factor * (u["prompt_tokens"] - h + h * Decimal(".02") + 4 * u["completion_tokens"])
                counts["peak_rate"] += int(factor == 2)
        ids = r.get("response_ids", [])
        require(not seen_ids.intersection(ids), f"Duplicate response ID {k} {ticket}")
        seen_ids.update(ids)
        counts["n_responses"] += len(ids)
        finishes[r.get("error") or r.get("finish") or "unknown"] += 1
    require({p.name: p.stat().st_size for p in collector.RAW.glob(f"{k}-frames-*.gz")} == dict(offsets),
            "Unreferenced frame data")
    for ticket in plan:
        x = k, ticket
        if x not in holds:
            continue
        require(holds[x]["micro_cny"] == collector.HOLD[k], "Invalid dispatch reservation")
        r = replies.get(x, holds[x])
        counts["reserved_micro"] += r["micro_cny"]
        if x not in replies:
            counts["unknown_micro"] += collector.HOLD[k]
            finishes["unsettled"] += 1
        # A hold alone cannot establish successful dispatch. Keep it distinct in the audit.
        projected[ticket] = dict(configuration=k, run_id=RUN, ticket=ticket, sha256=r["sha256"],
                                 sent=r.get("sent", False), finish=None if r.get("error") else r.get("finish"),
                                 answer=r.get("answer", ""))
    bill = dict(counts, n_holds=len(projected), n_archived=sum(offset_k == k for offset_k, _ in replies),
                n_sent=sum(r["sent"] for r in projected.values()), n_planned=len(plan),
                unknown_micro=counts["unknown_micro"], reserved_micro=counts["reserved_micro"],
                usd=str(usd), cny_estimate=float(ds_micro / 1_000_000 + usd * FX),
                model=dict(models), provider=dict(providers), finish_or_error=dict(finishes))
    return projected, bill


def extended(plan, answers, fit_models=True):
    """Use the registered estimators. Reconstruct all reported cells from trial-level labels."""
    frozen = e.analyze(plan, answers, fit_models=False)
    by_id = {q["id"]: e.classify(answers.get(t)) for t, q in plan.items()}
    independent = score.score({q["id"]: answers[t] for t, q in plan.items() if t in answers})[2]
    require(independent == frozen["free"]["T2"], "T2 disagreement between registered scorers")
    if fit_models:
        try:
            frozen["challenge"] = e.evaluate(by_id)
        except (RuntimeError, FloatingPointError) as exc:
            frozen["challenge"] = {"skip": f"fit failed: {exc}"}
        frozen["evidence_beyond_baselines"] = bool(
            frozen["role_pattern_within_config"] and frozen["challenge"].get("predictive_screen_only"))
    menus = {m["id"]: m for m in e.read("menus.jsonl") if m["study"] == 2}
    items, cells, pairs, layout = [], defaultdict(Counter), defaultdict(dict), defaultdict(Counter)
    core = defaultdict(list)
    controls = {q["menu"] for q in plan.values() if q["module"] == "core" and q["source"] == "random"}
    for t, q in plan.items():
        r = answers.get(t, {})
        y = by_id[q["id"]]
        ok = y in LETTERS
        g, role, src, h = (q[f] for f in ("menu", "role", "source", "history"))
        m = menus[g]
        item = dict(ticket=t, id=q["id"], group=g, role=role, source=src, history=h,
                    module=q["module"], condition=q["condition"], cell=q["cell"],
                    answer=r.get("answer"), result=y, correct=q.get("correct"), finish=r.get("finish"),
                    sent=r.get("sent", False), repeat_of=q.get("repeat_of"))
        items.append(item)
        if q["module"] != "core":
            continue
        s, ev, v = score.keys(m, q)
        first = m["A"] if m["order"] == 0 else m["B"]
        sign = ("+" if v == s else "-") + ("+" if v == ev else "-")
        item.update(leader=s, mean_leader=ev, variance_leader=v, first=first, signs=sign,
                    agreement="same" if s == ev else "split", size=len(m["cells"][q["cell"]][0]),
                    higher_variance=int(y == v) if ok else None, higher_success=int(y == s) if ok else None,
                    higher_mean=int(y == ev) if ok else None, match_variance=int((y == v) == (h == "H")) if ok else None)
        layout[role + "_" + src].update(n=int(ok), jia=int(y == "甲"), first=int(y == first))
        for scope in ([src, "matched_free"] if src == "free" and g in controls else [src]):
            core[scope].append((q, (s, ev, v), y))
            c = cells[scope, role, sign, h]
            c.update(planned=1, valid=int(ok), higher_variance=int(y == v), higher_success=int(y == s),
                     higher_mean=int(y == ev), jia=int(y == "甲"), first=int(y == first))
            if not ok:
                c[y] += 1
            pairs[scope, role, sign, g][h] = (t, item["higher_variance"])
    cell_rows, pair_rows = [], []
    for (scope, role, sign, h), counts in sorted(cells.items()):
        ref = frozen[scope]["cells"][f"{role}_{sign}_{h}"]
        require(all(counts[f] == ref.get(f, 0) for f in ("planned", "valid", "higher_variance", "higher_success")),
                "Cell totals disagree")
        cell_rows.append(dict(scope=scope, role=role, signs=sign, history=h,
                              **{f: counts[f] for f in ("planned", "valid", "higher_variance", "higher_success",
                                                         "higher_mean", "jia", "first", "unsent", "format", "length", "error")}))
    for (scope, role, sign, g), p in sorted(pairs.items()):
        (lt, low), (ht, high) = p["L"], p["H"]
        w = high - low if None not in (low, high) else None
        pair_rows.append(dict(scope=scope, role=role, signs=sign, group=g, L_ticket=lt, H_ticket=ht,
                              L_variance=low, H_variance=high, W=w,
                              direction={None: "missing", 0: "same", 1: "matches", -1: "opposite"}[w]))
    blocks = {scope: e.contrast(rows)[1] for scope, rows in core.items()}
    groups = []
    for g, m in sorted(menus.items()):
        row = dict(group=g, matched=int(g in controls), size=len(m["cells"]["++"][0]),
                   **{f: m[f] for f in ("story", "wording", "format", "order", "A", "reverse")})
        for scope in ("free", "random"):
            if g not in blocks[scope]["T2"]:
                continue
            for f in METRICS:
                lo, hi = blocks[scope][f][g]
                row[f"{scope}_{f}"] = lo if lo == hi else None
                row[f"{scope}_{f}_lo"], row[f"{scope}_{f}_hi"] = lo, hi
        groups.append(row)
    clean = [row["free_T2"] for row in groups if row["free_T2"] is not None]
    require(len(clean) == independent["complete"], "Complete-group count differs")
    require(not clean or mean(clean) == independent["complete_only"], "Complete-group estimate differs")
    missing = [row["group"] for row in groups if row["free_T2"] is None]
    if "complete" in frozen["challenge"]:
        require(frozen["challenge"]["complete"] == len(clean), "Prediction and scoring samples disagree")
    summary = dict(frozen=frozen, layout=layout, incomplete_free_groups=missing,
                   complete_group_stats=dict(n=len(clean), mean=mean(clean) if clean else None,
                                             sd=stdev(clean) if len(clean) > 1 else None,
                                             positive=sum(x > 0 for x in clean), zero=clean.count(0),
                                             negative=sum(x < 0 for x in clean)))
    return summary, {"items": items, "groups": groups, "cells": cell_rows, "pairs": pair_rows}


def sequence(results):
    chain, gate = {}, True
    for k in MODELS:
        z = results[k]["frozen"]
        t = z["free"]["T2"]
        tested = gate and not z["descriptive_only"]
        passed = tested and t["sensitivity_interval"][0] > 0
        source_ok = z["source_quality_ok"] and all(
            z["source_delta"][f"{r}_pooled"]["mean_bounds"][0] > 0 for r in "PD")
        chain[k + "_T2"] = dict(tested=tested, passed=passed, bounds=t["mean_bounds"],
                                 ci=t["sensitivity_interval"], source_diagnostic=source_ok,
                                 role_pattern=passed and z["role_pattern_within_config"],
                                 baseline_advantage=passed and z["evidence_beyond_baselines"])
        gate = passed
    return chain


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run():
    if not __debug__ or not sys.flags.utf8_mode:
        raise RuntimeError("Run with python -B -X utf8 and assertions enabled")
    inventory = archive_inventory(BASE)
    import collect_e2 as c
    require(c.BASE == BASE and c.RUN == RUN and c.RAW == BASE / "e2-data", "Wrong collector")
    frozen = c.verify()
    plan = e.schedule(2)
    require(frozen == list(e.packets(plan)), "Frozen prompts differ from the registered schedule")
    holds, replies, total = c.recover(c.RAW, frozen)
    seen_ids, results, outputs = set(), {}, {}
    verified = {k: audit(k, plan, holds, replies, seen_ids, c) for k in MODELS}
    require(sum(b["reserved_micro"] for _, b in verified.values()) == total <= c.LIMIT, "Ledger mismatch")
    del holds, replies
    for k, (answers, bill) in verified.items():
        results[k], outputs[k] = extended(plan, answers)
        results[k].update(billing=bill, configuration=k, run_id=RUN, archive_sha256=inventory[k],
                          schedule_sha256=c.DIGEST)
    chain = sequence(results)
    # Do not produce a partial results directory when a source fails validation.
    OUT.mkdir(exist_ok=True, parents=True)
    for k, (answers, _) in verified.items():
        path = OUT / f"{k}-scoring.jsonl"
        path.write_bytes(b"".join(c.encode(record) + b"\n" for record in answers.values()))
        if answers:
            identity, checked = e.verified_responses(path, plan)
            require(identity == (k, RUN) and checked == answers, "Projection failed round trip")
        write(OUT / f"{k}-summary.json", results[k])
        for name, rows in outputs[k].items():
            table(OUT / f"{k}-{name}.csv", rows)
    write(OUT / "sequence.json", chain)
    write(OUT / "billing.json", dict(run_id=RUN, reserved_micro=total, limit_micro=c.LIMIT,
                                    usd_to_cny=str(FX), cny_estimate=sum(b["cny_estimate"] for _, b in verified.values()),
                                    unknown_micro=sum(b["unknown_micro"] for _, b in verified.values()),
                                    configurations={k: b for k, (_, b) in verified.items()}))
    return plan, {k: ans for k, (ans, _) in verified.items()}


if __name__ == "__main__":
    run()
