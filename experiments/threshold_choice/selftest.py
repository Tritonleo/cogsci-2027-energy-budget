"""从可见题文独立计分，并用预设策略检查诊断题。不含模型响应。"""
from contextlib import redirect_stdout
from collections import Counter,defaultdict
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from fractions import Fraction as F
import csv,json,re
import diagnostics as d
sys.stdout.reconfigure(encoding="utf-8")

def read_energy(q):
    b,k,goal=map(int,re.findall(r"\d+",q.split("。两个地点")[0]))
    cards={}
    for line in q.splitlines()[1:3]:
        pairs=re.findall(r"收益(\d+)有(\d+)张",line)
        cards[line[0]]=[int(g) for g,n in pairs for _ in range(int(n))]
    assert all(len(x)==20 and sum(x)==800 for x in cards.values())
    assert len({sum((z-40)**2 for z in c) for c in cards.values()})==1
    return b,k,goal,cards

def policy(state,correct,shortcut,pred):
    results[shortcut][state] += [(pred==correct) if pred is not None else None]

def rank(cards,f):
    a,b=[f(cards[t]) for t in "甲乙"]
    if a==b:return None
    return "甲" if a>b else "乙"

def energy(x):
    text=x["prompt"]
    b,k,r,cards=read_energy(text)
    net=r-b+k
    # 分别检查完整加总、忽略成本、只看刚过门槛的一档和只看概率最大的达标档。
    censored=lambda c:[z for z in c if z>=net]
    assert rank(cards,lambda c:len(censored(c)))==x["gold"]
    tags={
        "energy_no_cost":lambda c:sum(z+b>=r for z in c),
        "energy_nearest_bin":lambda c:c.count(min(censored(c))),
        "energy_largest_success_bin":lambda c:max(Counter(censored(c)).values()),
        "energy_top_outcome":lambda c:c.count(max(c))}
    for label,rule in tags.items():
        policy(x["state"],x["gold"],label,rank(cards,rule))
    return x["label_for_0"] if x["optimal"]==0 else ({"甲":"乙","乙":"甲"}[x["label_for_0"]])

def social(x):
    t=x["prompt"]
    hi,lo,real,screen=map(int,re.findall(r"(\d+)%",t))
    assert hi+lo==100
    source=screen if ("只看到屏幕" in t or "且屏幕显示" in t) else real
    labels={line[2]:line[0] for line in t.splitlines()[1:3]}
    def odds(r):return F(100-hi,hi)*F(100,100-r)
    assert odds(source)==F(x["evidence0"],x["evidence1"])
    def decision(r):return labels["X" if odds(r)>1 else "Y"]
    assert decision(source)==x["gold"]
    if x["section"]=="agent":
        policy(x["state"],x["gold"],"agent_world_only",decision(real))
        policy(x["state"],x["gold"],"agent_screen_only",decision(screen))
        policy(x["state"],x["gold"],"agent_signal_over_half",labels["X" if source>50 else "Y"])
        policy(x["state"],x["gold"],"agent_lamp_only",labels["Y"])
        policy(x["state"],x["gold"],"agent_choice_only",labels["X"])
    return decision(source)

root=Path(__file__).resolve().parent
items=d.construct()
materials=root/"materials"
if not materials.is_dir():
    raise FileNotFoundError("缺少归档题库 materials，不能跳过题文核验")
if materials.exists():
    for prefix,rows in [("base",items),("given",d.assisted(items))]:
        file_questions={}
        for section in ("energy","agent","device"):
            content=[json.loads(z) for z in (materials/f"{prefix}_{section}.jsonl").read_text(encoding="utf-8").splitlines()]
            assert len(content)==(72 if prefix=="base" else 48)
            assert [r["id"] for r in content]==[r["id"] for r in rows if r["section"]==section]
            file_questions.update({z["id"]:z for z in content})
        with (materials/f"{prefix}_key.csv").open(encoding="utf-8-sig",newline="") as f:
            file_keys=list(csv.DictReader(f))
        assert len(rows)==len(file_questions)==len(file_keys)
        for x,k in zip(rows,file_keys):
            assert file_questions[x["id"]]==dict(id=x["id"],prompt=x["prompt"])
            assert k=={name:str(v) for name,v in x.items() if name!="prompt"}
for x in d.assisted(items):
    body=x["prompt"].splitlines()
    likelihood={r[0]:int(re.search(r"(\d+)(?:张。$|轮同时出现)",r)[1]) for r in body[1:3]}
    assert max(likelihood,key=likelihood.get)==x["gold"]
results=defaultdict(lambda:defaultdict(list))
for x in items:
    if x["type"]!="choice":continue
    assert (energy(x) if x["section"]=="energy" else social(x))==x["gold"]
for label,v in sorted(results.items()):
    assert all(len(g)==4 and len(set(g))==1 for g in v.values())
    hits=sum(y[0] is True for y in v.values())
    ties=sum(y[0] is None for y in v.values())
    print(f"{label}   对 {hits}/{len(v)}   平局 {ties}   失误 {', '.join(k for k,a in v.items() if a[0] is False)}")
for profile in ("gold","乙","first","invalid"):
    answers={}
    for x in items:
        a=x["gold"]
        if x["type"]=="choice":
            if profile=="乙":a="乙"
            if profile=="first":a=x["prompt"].splitlines()[1][0]
            if profile=="invalid":a="甲乙"
        answers[x["id"]]=a
    with redirect_stdout(StringIO()):
        report=d.score(items,answers)
    for row in report.values():
        assert row["states"]==12 and row["both_components_correct"]==12
        assert row["correct_choices"]==dict(gold=48,first=24,乙=24,invalid=0)[profile]
        assert row["all_four_correct"]==(12 if profile=="gold" else 0)
        if profile=="乙":assert row["order_same"]==24 and row["label_same"]==0 and row["chose_yi"]==48 and row["chose_first"]==24
        if profile=="first":assert row["order_same"]==0 and row["label_same"]==24 and row["chose_first"]==48 and row["chose_yi"]==24
for sample in (items,d.assisted(items)):
    for section in ("energy","agent","device"):
        answers={r["id"]:r["gold"] for r in sample if r["section"]==section}
        with redirect_stdout(StringIO()):
            assert d.score(sample,answers)[section]["all_four_correct"]==12
        answers.pop(next(iter(answers)))
        try:d.score(sample,answers)
        except ValueError:pass
        else:raise AssertionError("未拒绝不完整的数据")
with TemporaryDirectory() as tmp:
    p=Path(tmp)/"responses.jsonl"
    cases=[dict(id="1",response="甲"),dict(id="2",raw={"choices":[{"message":{"content":"乙\n原因"}}]}),
           dict(id="3",error="timeout"),dict(id="4",raw={"choices":[{"message":{"content":None}}]})]
    def write_cases(rows):
        p.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
    write_cases(cases)
    assert d.read_answers(p)=={"1":"甲","2":"乙\n原因","3":"","4":""}
    for bad in [cases[0],dict(id="5"),dict(id="5",response="乙",raw={})]:
        write_cases(cases+[bad])
        try:d.read_answers(p)
        except ValueError:pass
        else:raise AssertionError("未拒绝重复、缺失或冲突的归档字段")
print("题文核验与评分器测试通过。上述为程序规则，不是模型观测。")
