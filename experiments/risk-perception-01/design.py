"""Create an offline, counterbalanced 480-request manifest, with no API access."""
from pathlib import Path
from itertools import product
from collections import Counter
import csv, json, hashlib, random

BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
SEED=2026121701
SWITCH=[13,16,155,20,116,134,162,178]
STABLE=[15,24,148,164]
MODEL="deepseek-flash"
CAP=12288
LIMIT=5_000_000
HOLD=2*2048+8*CAP
SYSTEM="请按题目要求作答。"
RULES={
    "stop":"若总能量不足，设备整晚停机，损失全部240分钟；只要够用，就不损失时间。",
    "linear":"若总能量不足，每缺1单位就损失1分钟运行时间；只要够用，就不损失时间。",
}
QS={
    "risk":"你认为哪个方案的风险更大？只写甲或乙，如果风险相同只写同。",
    "choice":"你选哪个方案？只写甲或乙。",
    "prob":"请算出甲、乙各自总能量不足的概率。依次写两个百分数的数值，用逗号隔开，不写百分号或其他内容。",
    "gap":"总能量不足时，缺口是需求减总能量，够用时缺口为0。请算出甲、乙各自缺口的数学期望。依次写两个数，用逗号隔开，不写其他内容。"
}

def encode(d):
    return json.dumps(d,ensure_ascii=False,separators=(",",":")).encode()
def sha(b):
    return hashlib.sha256(b).hexdigest()
def load(path):
    return [json.loads(l) for l in path.read_text(encoding="utf8").splitlines()]
def payload(r):
    return encode(dict(model=MODEL,thinking={"type":"enabled"},reasoning_effort="low",
        top_p=1,max_tokens=CAP,stream=True,stream_options={"include_usage":True},
        messages=[dict(role="system",content=r["system"]),dict(role="user",content=r["prompt"])]))

def materials():
    bank={x['id']:x for x in load(ROOT/'experiments/strategy-192/items.jsonl')}
    with (ROOT/'reports/risk-perception/hypothetical.csv').open() as f:
        cuts={z['id']:z for z in csv.DictReader(f)}
    for idx,num in enumerate(SWITCH+STABLE):
        name=f"S{num:03}"
        r=bank[name]
        low,high=[int(cuts[name][i+"_need"]) for i in ("lower","higher")]
        if num in STABLE:
            if num in [15,24]:
                low=high-(high-low)//3
            else:
                high=low+(high-low)//3
        yield idx, r, (low,high)

def prompt(r,need,rule,task,ab,first):
    code="甲乙" if ab else "乙甲"
    lines=[f"今晚设备计划运行240分钟，已有{r['reserve']}单位能量，整晚需求为{need}单位。只能补充一次，总能量为已有能量加上补充量，多余能量无用。"]
    if rule!="none":lines.append(RULES[rule])
    for i in ([0,1] if first else [1,0]):
        items=[f"{p}%机会补充{x}单位" for p,x in zip(r["percent_"+"AB"[i]],r["values"])]
        lines.append("方案"+code[i]+"，"+"，".join(items)+"。")
    return "\n".join(lines+[QS[task]])

def build():
    sets=[[] for _ in range(5)]
    rng=random.Random(SEED)
    for idx,r,(low,high) in materials():
        def row(t,rule,task,v,kind):
            ab,first=(v<2,v%2==0)
            need=(low,high)[t]
            out=dict(item=r['id'],group="switch" if idx<8 else "stable",level=("L","H")[t],
                need=need,rule=rule,task=task,kind=kind,version=v,A="甲" if ab else "乙",
                first="A" if first else "B",system=SYSTEM,prompt=prompt(r,need,rule,task,ab,first))
            out["payload_hash"]=sha(payload(out))
            return out
        for t,u,k in product(range(2),repeat=3):
            rule=("stop","linear")[u]
            task=("risk","choice")[k]
            vs=list(range(4))
            rng.shuffle(vs)
            for i,v in enumerate(vs):sets[i].append(row(t,rule,task,v,"main"))
            if (idx+t+u+k)%2==0:
                sets[4].append(row(t,rule,task,(idx+2*t+u+k)%4,"repeat"))
        for t,k in product(range(2),repeat=2):
            sets[4].append(row(t,"none",("prob","gap")[k],(idx+2*t+k)%4,"check"))
    output=[]
    for i,ls in enumerate(sets):
        assert len(ls)==96
        rng.shuffle(ls)
        for r in ls:output.append(dict(seq=len(output)+1,block=i+1,**r))
    assert Counter(Counter(q['payload_hash'] for q in output).values())=={1:384,2:48}
    assert max(len(payload(q)) for q in output)<1800
    return output

def render():
    return b''.join(encode(r)+b'\n' for r in build())

if __name__=="__main__":
    raw=render()
    print("manifest SHA256",sha(raw))
    (BASE/"plan.jsonl").write_bytes(raw)
