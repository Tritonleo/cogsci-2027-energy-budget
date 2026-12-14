"""Python 3.10+。生成、核验和汇总两个选题的诊断题。不调用模型，不访问网络。
python diagnostics.py check
python diagnostics.py make NEW_FOLDER
python diagnostics.py score my_answers.jsonl
python diagnostics.py score-given my_answers_given.jsonl
每条输入为 {"id":"...","response":"..."}，未回答用空字符串，保留所有 ID。
可仅提交一个完整模块的回答。基础版与给定中间值版分开评分。
"""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import re
import sys

if not __debug__:
    raise RuntimeError("核对材料需要启用断言，请去掉 -O 或 PYTHONOPTIMIZE")
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")


def construct():
    items=[]
    def add(section,state,setup,options,probe,numbers,settings):
        assert numbers[0]!=numbers[1]
        best=int(numbers[1]>numbers[0])
        def put(question,kind,truth,feld="",pos="",probeid=""):
            code=sha256(question.encode("utf-8")).hexdigest()[:14]
            items.append({"id":code,"prompt":question,"section":section,"state":state,
                          "type":kind,"label_for_0":feld,"option0_first":pos,"probe":probeid,
                          "gold":str(truth),"evidence0":numbers[0],"evidence1":numbers[1],
                          "optimal":best,"condition":settings})
        for swap,reverse in product((False,True),repeat=2):
            label="乙甲" if swap else "甲乙"
            entries=[f"{label[i]}　{options[i]}" for i in (0,1)]
            if reverse:entries.reverse()
            put(setup+"\n"+"\n".join(entries)+"\n只输出所选行开头的一个汉字，不写解释。",
                "choice",label[best],label[0],int(not reverse))
        for i in (0,1):
            put(probe(i),"component",numbers[i],probeid=i)

    # 所有卡片等可能。X 和 Y 的支持集、均值、方差、各档概率的多重集相同。
    distributions=[
        ("E4",[10,30,50,70],[4,8,2,6],[6,2,8,4],[95,85,75]),
        ("E6",[15,25,35,45,55,65],[6,1,1,4,5,3],[3,5,4,1,1,6],[100,90,70])]
    for prefix,g,x,y,balances in distributions:
        assert sorted(x)==sorted(y) and min(x)>0 and sum(x)==20
        assert [sum(n*z for n,z in zip(card,g)) for card in (x,y)]==[800,800]
        assert sum(n*z*z for n,z in zip(x,g))==sum(n*z*z for n,z in zip(y,g))
        opts=["，".join(f"收益{v}有{count}张" for v,count in zip(g,card))+"。" for card in (x,y)]
        for b,k in product(balances,(0,10)):
            fixed=f"你现在有{b}点能量。抽到一张收益卡后，先加卡上的收益，再扣除一次{k}点成本。最终能量至少120点算达标。"
            context=fixed+"两个地点各有20张卡。只能挑一个地点，从该地点等概率随机抽一张。请选择达标概率更高的地点。"
            def probe(i):
                return fixed+"下面这个地点有20张收益卡。\n"+opts[i]+"\n其中有多少张能让你达标？只输出一个十进制整数。"
            scores=[sum(count for v,count in zip(g,card) if b+v-k>=120) for card in (x,y)]
            # 交叉核验，逐张展开，独立使用最低收益。
            expanded=[[z for z,times in zip(g,c) for _ in range(times)] for c in (x,y)]
            assert scores==[sum(z>=120+k-b for z in draws) for draws in expanded]
            add("energy",f"{prefix}_{b}_{k}",context,opts,probe,scores,f"初始{b} 成本{k} 门槛{120+k-b}")

    settings=list(product((10,90),(10,90),("sensor","screen"),(80,)))
    settings.extend(product((60,),(60,),("sensor","screen"),(60,90)))
    for social in (True,False):
        for real,shown,via,hi in settings:
            signal="屏幕显示Y可用" if via=="screen" else "传感器测到Y可用"
            base=(f"X和Y恰有一块是高效块。放入高效块时灯亮的概率为{hi}%，放入低效块时为{100-hi}%。"
                  "给定放入的积木后，灯独立随机亮灭。X始终可用。"
                  f"Y实际可用的概率是{real}%，传感器如实报告。另一个屏幕独立随机显示Y是否可用，显示可用的概率为{shown}%。"
                  "两种状态都与积木效能无关，你看不到本轮的传感器和屏幕。")
            if social:
                obs="屏幕" if via=="screen" else "传感器"
                base+=(f"机器人知道哪块高效。它只看到{obs}的信息，确信这一信息准确。"
                      "它知道X始终可用，总会在自己认为可用的积木中尝试点亮概率最高的那一块。")
            else:
                base+=(f"分选器读取积木效能。仅当Y是高效块且{signal}时，分选器才尝试放Y，其他情况一律尝试放X。")
            base+="每轮只尝试一次。尝试的积木若实际不可用，本轮直接结束，不改选。"
            setup=base+"两块积木事前成为高效块的概率相等。事先指定的一轮中，观察到尝试的是X，灯没有亮。哪一种解释更可能？"
            hypotheses=["X是高效块。","Y是高效块。"]
            def probe(i):
                return base+"\n假设"+hypotheses[i]+"独立重复100轮，预计有多少轮同时满足“尝试的是X”和“灯没亮”？只输出期望次数的整数值。"
            usable=shown if via=="screen" else real
            scores=[100-hi,hi*(100-usable)//100]
            # 穷举真实状态、显示状态与灯的独立随机数，每种效能配置各 1,000 个等概率世界。
            freq=[]
            for xhigh in (True,False):
                count=0
                for u,v,w in product(range(10),repeat=3):
                    accepts_y=v*10<shown if via=="screen" else u*10<real
                    attempts_x=xhigh or not accepts_y
                    fail=w*10>=(hi if xhigh else 100-hi)
                    count+=attempts_x and fail
                assert count%10==0
                freq.append(count//10)
            assert scores==freq
            sec="agent" if social else "device"
            add(sec,f"{sec}_{real}_{shown}_{via}_{hi}",setup,hypotheses,probe,scores,f"真实{real} 显示{shown} 依据{via} 高效灯亮{hi}")
    random.Random(14593).shuffle(items)
    assert len(items)==len({x["id"] for x in items})==216
    return items


def assisted(items):
    """给出计算结果，但不明说最优项。作为单独的诊断对照。"""
    out=[]
    for x in items:
        if x["type"]!="choice":continue
        body=x["prompt"].splitlines()
        assert len(body)==4
        for j in (1,2):
            idx=int(body[j][0]!=x["label_for_0"])
            count=x[f"evidence{idx}"]
            if x["section"]=="energy":
                body[j]+=f" 其中能达标的卡有{count}张。"
            else:
                body[j]+=f" 若此解释为真，每100轮预计有{count}轮同时出现尝试X和灯未亮。"
        text="\n".join(body)
        out.append(dict(x,id=sha256(text.encode("utf-8")).hexdigest()[:14],prompt=text,original_id=x["id"]))
    random.Random(95277).shuffle(out)
    assert len({r["id"] for r in out})==144
    assert not ({r["id"] for r in out}&{r["id"] for r in items})
    return out


def generate(folder,items):
    folder.mkdir(parents=True,exist_ok=False)
    for prefix,rows in (("base",items),("given",assisted(items))):
        for section in ("energy","agent","device"):
            with (folder/f"{prefix}_{section}.jsonl").open("w",encoding="utf-8",newline="\n") as f:
                for x in rows:
                    if x["section"]!=section:continue
                    f.write(json.dumps({k:x[k] for k in ("id","prompt")},ensure_ascii=False)+"\n")
        with (folder/f"{prefix}_key.csv").open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.DictWriter(f,[k for k in rows[0] if k!="prompt"],extrasaction="ignore",lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def decode(x,response):
    token=(response.strip().splitlines() or [""])[0].strip()
    if x["type"]=="choice":
        return int(token!=x["label_for_0"]) if token in ("甲","乙") else None
    return int(token) if re.fullmatch(r"[0-9]{1,3}",token) else None


def score(items,answers):
    selected={x["section"] for x in items if x["id"] in answers}
    items=[x for x in items if x["section"] in selected]
    if not selected or set(answers)!={x["id"] for x in items}:
        raise ValueError("请逐模块保留全部预定 ID，缺失时填空字符串。检查是否混合了基础与给定中间值版。")
    groups=defaultdict(list)
    for x in items:
        groups[x["state"]].append((x,decode(x,answers[x["id"]])))
    summaries=defaultdict(Counter)
    for name in sorted(groups):
        group=groups[name]
        h=group[0][0]
        c={};z={}
        for x,t in group:
            if x["type"]=="choice":
                c[(x["option0_first"],x["label_for_0"])]=t
            else:
                z[x["probe"]]=t
        assert len(c)==4 and len(z) in (0,2)
        valid=sum(t is not None for t in c.values())
        n=sum(t==h["optimal"] for t in c.values())
        correct=sum(z[i]==h["evidence"+str(i)] for i in z)
        print(name,f"选择有效{valid}/4，选择正确{n}/4"+(f"，分项正确{correct}/2" if z else ""))
        stats=summaries[h["section"]]
        stats.update(states=1,valid_choices=valid,correct_choices=n,all_four_correct=int(n==4),
                     all_choices_same=int(valid==4 and len(set(c.values()))==1),
                     chose_first=sum((t==0)==bool(slot) for (slot,mark),t in c.items() if t is not None),
                     chose_yi=sum((t==0)==(mark=="乙") for (slot,mark),t in c.items() if t is not None))
        if z:
            stats.update(valid_components=sum(v is not None for v in z.values()),correct_components=correct,
                         both_components_correct=int(correct==2),
                         both_right_not_all_choices_right=int(correct==2 and n<4 and valid==4))
        for a in ("甲","乙"):
            i,j=c[0,a],c[1,a]
            stats["order_valid"]+=int(None not in (i,j))
            stats["order_same"]+=int(i==j and i is not None)
        for a in (0,1):
            i,j=c[a,"甲"],c[a,"乙"]
            stats["label_valid"]+=int(None not in (i,j))
            stats["label_same"]+=int(i==j and i is not None)
    return {k:dict(v) for k,v in summaries.items()}


def read_answers(path):
    """保留空响应。兼容本目录归档格式和主项目的原始响应格式。"""
    answers={}
    for line_no, row in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not row.strip():
            continue
        record=json.loads(row)
        code=record["id"]
        if code in answers:
            raise ValueError(f"第 {line_no} 行重复 id {code}")
        if "response" in record and "raw" in record:
            raise ValueError(f"第 {line_no} 行同时有 response 和 raw，无法唯一确定原文")
        if "response" in record:
            value=record["response"]
        elif record.get("raw") is not None:
            value=record["raw"]["choices"][0]["message"]["content"]
            if value is None:
                value=""
        elif "error" in record:
            value=""
        else:
            raise ValueError(f"第 {line_no} 行没有响应或错误记录")
        if not isinstance(value,str):
            raise TypeError(f"第 {line_no} 行响应必须是字符串")
        answers[code]=value
    return answers


def main():
    items=construct()
    cmd=sys.argv[1] if len(sys.argv)>1 else "check"
    if cmd=="make":
        generate(Path(sys.argv[2]),items)
    elif cmd in ("score","score-given"):
        if cmd=="score-given":
            items=assisted(items)
        answers=read_answers(Path(sys.argv[2]))
        print(json.dumps(score(items,answers),ensure_ascii=False,indent=2))
    elif cmd=="check":
        for x in sorted(items,key=lambda z:z["state"]):
            if x["type"]=="component" and x["probe"]==0:
                print(x["state"],x["evidence0"],x["evidence1"])
        assisted(items)
        print("已核对 216 条基础题和 144 条可选对照题。以上是理论值，没有采集模型回答。")
    else:
        raise SystemExit(__doc__)


if __name__=="__main__":
    main()
