"""Offline design only. No HTTP, model client, credential reader or dispatch."""
import hashlib
import json
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INPUT = ROOT / "K568/protocol/input"
PARAMS = dict(model="deepseek-flash", temperature=1.0, top_p=.95,
              max_tokens=65536, thinking={"type":"enabled"}, reasoning_effort="low",
              stream=True, stream_options={"include_usage":True})


def encode(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, rows):
    path.write_bytes(b"".join(encode(row)+b"\n" for row in rows))


def make_prompts():
    src=[json.loads(t) for t in (INPUT/"braid_prompts.jsonl").read_text().splitlines()]
    bank=[]
    for g in sorted({z["group"] for z in src}):
        idx=int(g[1:])-1
        items=[z for z in src if z["group"]==g]
        target=items[0]["target"]
        other="小沈" if target=="小林" else "小林"
        names=[target,other] if items[0]["first"] else [other,target]
        base={r["form"]:r["messages"][1]["content"] for r in items if r["kind"]=="baseline"}
        sys=items[0]["messages"][0]
        def add(arm,form,text,key=""):
            msgs=[sys,dict(role="user",content=text)]
            bank.append(dict(id=f"{g}-{arm}-{form}",group=g,arm=arm,form=form,
                             key=key,messages=msgs,sha256_messages=sha(encode(msgs))))
        for form,t in base.items():
            add("N",form,t)
        for h in (0,1):
            src_h,=[r for r in items if r["kind"]=="prediction" and
                    (r["h"],r["A"],r["B"])==(h,0,0)]
            orig=src_h["messages"][1]["content"]
            header=orig.split("第一次，")[0]
            header=header.replace("没有记录实际结果。","没有记录实际结果。方框表示没有提供该次的选择。")
            history=[]
            for i,row in enumerate([line for line in orig.splitlines() if "两人都选了" in line]):
                both=re.search(target+"可选(.)和(.)",row)
                a,b=sorted(both.groups())
                # Orientation uses only the unordered pair and row metadata.
                if int(sha(f"270102/{g}/{i}/{a}{b}".encode())[:2],16)%2:
                    a,b=b,a
                history.append((a,b,row[-2]))
            for mask in (False,True):
                arm=("M" if mask else "H")+str(h)
                lines=[]
                for label,(a,b,c) in zip("一二三四五六",history,strict=True):
                    chosen="□" if mask else c
                    lines.append(f"第{label}次，{names[0]}可选{a}和{b}，{names[1]}可选{b}和{a}。{target}所选为{chosen}。")
                past=header+"\n".join(lines)+"\n\n"
                for form,t in base.items():
                    add(arm,form,past+t[t.index("今天有两项工作可选。"):])
                # One check per H/M per set, half from each menu history.
                if h==idx%2:
                    j=(idx//2+int(mask)*3)%6
                    a,b,_=history[j]
                    foil=next(k for k in "松兰竹梅茶柳桂柏桃杏杉荷" if k not in (a,b))
                    key="甲乙"[(idx//2+int(mask))%2]
                    opts=[a,foil] if key=="甲" else [foil,a]
                    check=(f"第{'一二三四五六'[j]}次，{target}当时可以选下面的哪项工作？\n"
                           f"甲为{opts[0]}。\n乙为{opts[1]}。\n请只回答对应的一个代号。")
                    add("C"+arm,"Q",past+check,key)
    return bank


def plan(bank):
    # One appearance of each set per block. Within-set order and block order randomized.
    rng=random.Random(270102)
    out=[]
    groups=sorted({r["group"] for r in bank})
    for rnd in (1,2):
        cols=[]
        for g in groups:
            col=[r for r in bank if r["group"]==g and (not r["key"] or
                   r["arm"][1]==("M" if (rnd+int(g[1:])//2)%2 else "H"))]
            rng.shuffle(col)
            cols.append(col)
        for block in zip(*cols, strict=True):
            batch=list(block)
            rng.shuffle(batch)
            for r in batch:
                msg=r["messages"]
                out.append(dict(index=len(out)+1,id=r["id"],round=rnd,
                                body_sha256=sha(encode(dict(model=PARAMS["model"],messages=msg,
                                    **{k:v for k,v in sorted(PARAMS.items()) if k!="model"})))))
    return out


if __name__=="__main__":
    bank=make_prompts()
    jobs=plan(bank)
    write(HERE/"prompts.jsonl",bank)
    write(HERE/"plan.jsonl",jobs)
    (HERE/"params.json").write_bytes(encode(PARAMS)+b"\n")
    print(len(bank),"distinct prompts,",len(jobs),"positions")
