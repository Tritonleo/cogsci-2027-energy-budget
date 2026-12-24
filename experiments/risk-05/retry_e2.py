"""One supplemental DeepSeek attempt for each of the 24 signed-off unresolved slots.

The original holds, their full reserves and the original scoring data are immutable.
The caller owns the common run lock. No model can run concurrently with this stage.
"""
from types import SimpleNamespace

import collect_e2 as c

UNSETTLED = frozenset([2179, 2191, 2202, 2212, 2213, 2221, 2222, 2223, *range(2227,2243)])
ORIGINAL = tuple(f"E2-{i:04d}" for i in sorted(UNSETTLED))
GAP = {("DS", t) for t in ORIGINAL}
MAPPING = {f"R1-{j:04d}":t for j,t in enumerate(ORIGINAL,1)}
DATA = "e2-reissues"


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def packets(plan, holds, answers):
    require(set(holds)-set(answers)==GAP, "The 24 approved unresolved slots have changed.")
    require(len(plan)==3008 and c.sha("".join(p["sha256"] for p in plan).encode())==c.DIGEST,
            "Wrong source schedule.")
    result=[]
    for alias,t in MAPPING.items():
        source=plan[int(t[3:])-1]
        h=holds["DS",t]
        require(source["ticket"]==t and h["sha256"]==source["sha256"]==c.sha(c.encode(source["messages"])),
                "Wrong original ticket or message.")
        packet=dict(source,ticket=alias)
        require(c.sha(c.payload("DS",packet))==h["body_sha256"], "Request differs from the original.")
        result.append(packet)
    return result


def ids(answers):
    return {i for r in answers.values() for i in r.get("response_ids",[])}


def audit(root, plan, holds, answers, base_cost):
    """Check separate ledger and frames, keeping original ID and cost reservations."""
    batch=packets(plan,holds,answers)
    path=root.parent/DATA
    require(not path.is_symlink(), "Unsafe supplemental directory.")
    if not path.exists():
        require(not any(k=="Q" for k,_ in holds), "Missing retry data after Qwen start.")
        return None
    require(path.is_dir() and all(a.is_file() and not a.is_symlink() for a in path.iterdir()),
            "Unsafe supplemental files.")
    require(sum(k=="DS" for k,_ in holds)==len(plan), "DS phase not complete.")
    require({f.name for f in path.iterdir()}=={"mapping.jsonl","DS-answers.jsonl","DS-holds.jsonl",
            "DS-frames-00.gz","events.jsonl"}, "Incomplete supplemental data. Stop, never reissue again.")
    require(c.read(path/"mapping.jsonl")==mapping_rows(batch), "Source mapping mismatch.")
    rh,ra,extra=c.recover(path,batch)
    require(base_cost+extra<=c.LIMIT, "Combined exposure over original cap.")
    require(set(rh)==set(ra)=={("DS",i) for i in MAPPING} and
            all(r.get("sent") and not r.get("error") for r in ra.values()),
            "Retry attempt interrupted. Preserve all holds and stop.")
    events=c.read(path/"events.jsonl")
    require(len(events)==2 and events[0]["kind"]=="start" and events[0]["run"]==c.RUN and
            events[0]["from_index"]==0 and events[-1]["kind"]=="end" and
            events[-1]["stop"]=="complete" and events[-1]["spent_micro"]==extra and
            events[-1]["sent"]==events[-1]["archived"]==24, "Retry event mismatch.")
    from analyze_e2 import audit as replay
    reader=SimpleNamespace(RAW=path, sha=c.sha, parse=c.parse, HOLD=c.HOLD, allowed=c.allowed)
    projected,bill=replay("DS",list(MAPPING),rh,ra,ids(answers),reader)
    require(bill["reserved_micro"]==extra, "Supplemental cost mismatch.")
    return projected,bill,ids(ra)


def mapping_rows(batch):
    return [dict(attempt=p["ticket"],original=MAPPING[p["ticket"]],sha256=p["sha256"],
                 run_id=c.RUN,configuration="DS",attempt_number=2) for p in batch]


def dispatch(root, plan, key, *, request=None):
    """Called once between DS and Q, after checking the primary state under the run lock."""
    holds,answers,spent=c.recover(root,plan)
    batch=packets(plan,holds,answers)
    require(set(holds)=={("DS",p["ticket"]) for p in plan}, "Wrong stage for reissue.")
    require(not any(r.get("error") and int(t[3:])>1177 for (_,t),r in answers.items()),
            "New errors must be reviewed first.")
    require(spent+c.HOLD["DS"]<=c.LIMIT,"No room under the shared ceiling.")
    path=root.parent/DATA
    require(not path.exists() and not path.is_symlink(), "Supplemental attempt already started.")
    # Exclusive directory creation is a durable latch. Never recreate on a partial run.
    path.mkdir(mode=0o700)
    for row in mapping_rows(batch):
        c.append(path/"mapping.jsonl",row)
    result=c.collect("DS",key,batch,root=path,workers=24,limit=c.LIMIT-spent,
                     prior_ids=ids(answers),**({} if request is None else {"request":request}))
    print("Supplemental stage",result["stop"],"archived",result["archived"],
          "combined exposure CNY", (spent+result["spent_micro"])/1e6,flush=True)
    require(result["stop"]=="complete","Supplemental attempt stopped. No additional retries.")
    return audit(root,plan,holds,answers,spent)
