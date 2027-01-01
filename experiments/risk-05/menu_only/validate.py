"""Independent text-level audit against the frozen payoff tables and assignment layout."""
from collections import Counter
from itertools import product
from pathlib import Path
import hashlib
import json
import re

HERE=Path(__file__).resolve().parent
SRC=HERE.parents[2]/"K568/protocol/input"


def load(path):
    return list(map(json.loads,path.read_text(encoding="utf8").splitlines()))


def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def validate(prompts,plan,params):
    if not __debug__:
        raise RuntimeError("Checks require Python without -O")
    assert len(prompts)==352 and len(plan)==672
    bank={r["id"]:r for r in prompts}
    assert len(bank)==len({r["sha256_messages"] for r in prompts})==len(prompts)
    raw=load(SRC/"braid_prompts.jsonl")
    old={r["group"]+r["form"]:r["messages"] for r in raw if r["kind"]=="baseline"}
    layout=json.loads((SRC/"layout.json").read_text())
    sets=json.loads((SRC/"braid.json").read_text())
    for r in prompts:
        g,arm,form=r["group"],r["arm"],r["form"]
        assert r["id"]==f"{g}-{arm}-{form}"
        assert r["sha256_messages"]==digest(r["messages"])
        assert r["messages"][0]==old[g+"A"][0] and r["messages"][1]["role"]=="user"
        q=r["messages"][1]["content"]
        i=int(g[1:])-1
        t=layout[i];u=sets[i];assert u["group"]==g
        x,y=u["B0"]["X"],u["B0"]["Y"]
        assert sum(x)>sum(y) and x[0]<y[0]
        if form!="Q":
            assert arm in ("N","H0","H1","M0","M1") and not r["key"]
            assert q[q.index("今天有两项"):]==old[g+form][1]["content"].split("\n\n")[-2]+"\n\n"+old[g+form][1]["content"].split("\n\n")[-1]
            offered=[(k,list(map(int,v.split("、")))) for k,v in re.findall("([甲乙])可得([0-9、]+)份",q)]
            lab,pos={"A":("甲",0),"B":("乙",0),"C":("甲",1),"D":("乙",1)}[form]
            assert offered[pos]==(lab,x) and offered[1-pos][1]==y and len(offered)==2
        if arm=="N":
            assert r["messages"]==old[g+form]
            continue
        ischeck=form=="Q";condition=arm[1:] if ischeck else arm
        who=t["target"];p1,p2=t["people"]
        code=t["code"]
        h=int(condition[1])
        rejected=dict(zip("USTDHW",u["menus"][2*h],strict=True))
        chosen=t["order"]
        ref=bank[f"{g}-H{h}-A"]["messages"][1]["content"].split("今天有两项")[0]
        head=ref.split("第一次，")[0]
        source,=[s for s in raw if s["group"]==g and s["kind"]=="prediction" and s["h"]==h and s["A"]==s["B"]==0]
        assert head==source["messages"][1]["content"].split("第一次，")[0].replace(
            "没有记录实际结果。","没有记录实际结果。方框表示没有提供该次的选择。")
        jobs={k:list(map(int,v.split("、")))for k,v in re.findall(r"(.)可得([0-9、]+)份",head)}
        assert jobs=={name:u["B0"][k] for k,name in code.items()}
        past=ref
        if condition[0]=="M":
            past,n=re.subn(who+"所选为.。",who+"所选为□。",ref)
            assert n==6 and past.count("□")==6
        assert q.startswith(past) and len(ref)==len(past)
        if ischeck:
            assert arm in ("CM0","CM1","CH0","CH1")
            check=re.fullmatch(f"第(.)次，{who}当时可以选下面的哪项工作？\n甲为(.)。\n乙为(.)。\n请只回答对应的一个代号。",q[len(past):])
            j,a,b=check.groups()
            c=chosen["一二三四五六".index(j)]
            pair={code[c],code[rejected[c]]}
            assert (a in pair)!=(b in pair) and r["key"]==("甲"if a in pair else "乙")
        else:
            assert q[len(past):].startswith("今天有两项")
        lines=past[len(head):].strip().splitlines()
        assert len(lines)==6
        for j,c in enumerate(chosen):
            idx="一二三四五六"[j]
            item=re.fullmatch(f"第{idx}次，{p1}可选(.)和(.)，{p2}可选(.)和(.)。{who}所选为.。",lines[j])
            a,b,d,e=item.groups()
            assert (a,b)==(e,d) and {a,b}=={code[c],code[rejected[c]]}
            assert lines[j][-2]==("□"if condition[0]=="M"else code[c])
            k,l=sorted((a,b))
            expected=hashlib.sha256(f"270102/{g}/{j}/{k}{l}".encode()).digest()[0]%2
            assert a==(k,l)[expected]
        if not ischeck and condition.startswith("M"):
            # Every possible choice vector on these menus yields the identical mask.
            for bits in product((0,1),repeat=6):
                disclosed=[line[:-2]+code[rejected[c] if bit else c]+"。" for line,c,bit in zip(lines,chosen,bits)]
                erased=re.sub(who+"所选为.。",who+"所选为□。","\n".join(disclosed))
                assert erased=="\n".join(lines)
    assert Counter(r["key"]for r in prompts)=={"":320,"甲":16,"乙":16}
    assert Counter(r["arm"]for r in prompts if not r["key"])==dict.fromkeys(("N","H0","M0","H1","M1"),64)
    seen=Counter()
    for i,s in enumerate(plan,1):
        r=bank[s["id"]]
        assert s["index"]==i and s["round"]==1+(i>336)
        body={"model":params["model"],"messages":r["messages"]}
        body.update({k:params[k]for k in sorted(params)if k!="model"})
        assert digest(body)==s["body_sha256"] and len(json.dumps(body,ensure_ascii=False).encode())<4096
        seen[s["id"],s["round"]]+=1
    assert max(seen.values())==1 and len(seen)==672
    for r in prompts:
        assert seen[r["id"],1]+seen[r["id"],2]==(1 if r["key"]else 2)
    for i in range(0,len(plan),16):
        assert len({bank[r["id"]]["group"]for r in plan[i:i+16]})==16
    print("OK: 352 prompts, 672 calls, 128 masks x 64 possible choices, all hashes")


if __name__=="__main__":
    validate(load(HERE/"prompts.jsonl"),load(HERE/"plan.jsonl"),json.loads((HERE/"params.json").read_text()))
