"""Offline only. Seal separate inventories before running the original analysis.
Run with -B -X utf8 after all three stages. Never modify original answers."""
import hashlib
import json
import sys

import collect_e2 as c
import resume_e2 as r
import retry_e2 as retry
import analyze_e2 as report


def inventory(files):
    rows=[]
    for file in sorted(files):
        r.require(file.is_file() and not file.is_symlink(), "Invalid archive file.")
        with file.open("rb") as src:
            digest=hashlib.file_digest(src,"sha256").hexdigest()
        rows.append(f"{digest}  {file.relative_to(c.BASE).as_posix()}\n")
    return "".join(rows).encode()


def seal():
    plan=c.verify()
    pending,total=r.inspect(c.RAW,plan)
    r.require(not pending, "Unfinished collection. No report.")
    holds,replies,base=c.recover(c.RAW,plan)
    r.check_handoff(c.RAW,holds,replies)
    r.require(len(holds)==6016 and len(replies)==5992, "Incomplete primary ledger.")
    retry_dir=c.BASE/retry.DATA
    sets={k:list(c.RAW.glob(k+"-*")) for k in c.MODEL}
    sets["DS"].append(c.RAW/"events.jsonl")
    sets["R1"]=list(retry_dir.iterdir())
    for k,files in sets.items():
        contents=inventory(files)
        dest=c.BASE/f"archive-{k}.sha256"
        if not dest.exists():
            with dest.open("xb") as f:f.write(contents)
        r.require(not dest.is_symlink() and dest.read_bytes()==contents, "Archive changed.")
    report.archive_inventory(c.BASE)
    print("Three inventories sealed. Combined exposure CNY",total/1e6)


def augmented(primary,extra):
    merged=dict(primary)
    for alias,t in retry.MAPPING.items():
        r.require(not primary[t]["sent"] and primary[t]["sha256"]==extra[alias]["sha256"],
                  "Supplemental mapping or original status mismatch.")
        merged[t]=dict(extra[alias],ticket=t)
    return merged


def summarize():
    plan=c.verify()
    report.archive_inventory(c.BASE)
    digest=(c.BASE/"archive-R1.sha256").read_bytes()
    r.require(inventory((c.BASE/retry.DATA).iterdir())==digest, "Supplement changed since seal.")
    holds,replies,base=c.recover(c.RAW,plan)
    r.check_handoff(c.RAW,holds,replies)
    r.require(len(holds)==6016 and len(replies)==5992, "Primary stages unfinished.")
    extra,bill,_=retry.audit(c.RAW,plan,holds,replies,base)
    # Same prespecified estimators, with an additional descriptive sensitivity analysis only.
    schedule,primary=report.run()
    combined=augmented(primary["DS"],extra)
    sensitivity=report.e.analyze(schedule,combined,fit_models=False)
    r.require(sensitivity["descriptive_only"],"Unexpected eligibility after supplementation.")
    totals=json.loads((report.OUT/"billing.json").read_text())
    r.require(totals["reserved_micro"]==base, "Primary accounting differs.")
    totals["configurations"]["DS_reissue"]=bill
    totals["reserved_micro"]+=bill["reserved_micro"]
    totals["cny_estimate"]+=bill["cny_estimate"]
    totals["unknown_micro"]+=bill["unknown_micro"]
    r.require(totals["reserved_micro"]<=c.LIMIT,"Combined budget exceeded.")
    report.write(report.OUT/"billing-with-reissues.json",totals)
    report.write(report.OUT/"DS-reissue-sensitivity.json",
                 dict(descriptive_only=True,archive_sha256=hashlib.sha256(digest).hexdigest(),
                      T2=sensitivity["free"]["T2"],quality=sensitivity["quality"],
                      attempts=[dict(original=t,attempt=a,outcome=report.e.classify(extra[a]))
                                for a,t in retry.MAPPING.items()]))


if __name__=="__main__":
    r.require(__debug__ and sys.flags.utf8_mode,"Run python -B -X utf8.")
    r.require(sys.argv[1:] in (["seal"],["report"]), "Specify seal or report.")
    with c.exclusive(c.BASE):
        if sys.argv[1]=="seal":
            seal()
        else:
            summarize()
