"""独立复核项目中已归档的响应，无网络请求，无需模型或第三方库。
用法 python recompute_energy.py <仓库根目录>
读取 Git 导出后的 UTF-8 文件。只检查复核所需字段，保持项目原状。
"""
import hashlib
import json
import re
import sys
from collections import Counter,defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
if not __debug__:
    raise RuntimeError("复核需要启用断言，请去掉 -O 或 PYTHONOPTIMIZE")
if len(sys.argv)!=2:
    raise SystemExit(__doc__)
project=Path(sys.argv[1])
results=project/"results"
def read(p):
    return p.read_text(encoding="utf-8-sig")
def lines(p):
    return [json.loads(s) for s in read(p).splitlines() if s.strip()]
def emit(*parts):
    print("  ".join(map(str,parts)))
def get(name,items):
    p=results/name
    checksum=json.loads(read(p/"complete.json"))
    data=read(p/"responses.jsonl")
    assert hashlib.sha256(data.encode()).hexdigest()==checksum["responses_sha256"]
    responses=[json.loads(s) for s in data.splitlines() if s.strip()]
    assert len(items)==len(responses)==checksum["n"]
    d={x["id"]:x for x in responses}
    assert len(d)==len(items)
    for q in items:
        a=d[q["id"]]
        assert q["seed"]==a["seed"]
        text=(a["raw"]["choices"][0]["message"]["content"] or "").strip() if "raw" in a else ""
        yield q,text
def counts(b):
    return str(sum(b))+"/"+str(len(b))
def check_design():
    design=json.loads(read(project/"config/design.json"))
    R,g=design["target"],design["fixed"]
    eq=nom=total=matched=win_matched=win=0
    branches=set()
    for pair in design["pairs"]:
        c,sigma=pair["cost"],pair["sigma"]
        for s in pair["s"]:
            B=R-g-s
            if -c<s<0:win+=1
            if s+c in pair["s"]:
                matched+=1
                if -c<s<0:win_matched+=1
            for k in [0,c]:
                pFixed=int(B+g-k>=R)
                pVar=sum(B+v-k>=R for v in (g-sigma,g+sigma))/2
                branches.add(pVar)
                assert pFixed!=pVar
                pickVar=pVar>pFixed
                eq+=pickVar==(B+g-k<R)
                nom+=pickVar==(B+g<R)
                total+=1
    emit("设计",total,"格，波动达标概率",sorted(branches),"只看固定是否结算达标的策略命中",eq,"忽略成本的策略命中",nom)
    emit("结算配对",matched,"/",total//2,"窗口内",win_matched,"/",win)
def pre():
    qs=lines(results/"design-v1.3/pilot.jsonl")
    for code,m in [("15b","1.5B"),("3b","3B"),("7b","7B")]:
        name="pre-20261214-"+code+"-01"
        rows=list(get(name,qs))
        for first in (False,True):
            a=[];c=[];error=Counter()
            for q,text in rows:
                ans=(text.splitlines() or [""])[0].strip() if first else text
                if q["kind"]=="choice" and ans in {"甲","乙"}:
                    variable=ans==q["variable_label"]
                    opt=q["B"]+40-q["cost"]<120
                    c.append((variable==opt,variable==q["variable_first"],ans=="乙",variable))
                elif q["kind"]=="A" and ans in {"能","不能"}:
                    a.append((ans=="能")== (q["B"]+q["gain"]-q["cost"]>=120))
                else:error[q["condition"]]+=1
            emit(m,"首行" if first else "严格","选择正确/首项/乙/波动",*[counts(x) for x in zip(*c)],"算术校准",counts(a),"无效",dict(error))
def pairs(rows,fac):
    groups=defaultdict(list)
    fields="sigma s condition variable_first variable_label cue".split()
    for x in rows:
        groups[tuple(x.get(k) for k in fields if k!=fac)].append(x)
    assert all(len(g)==2 and g[0][fac]!=g[1][fac] and g[0]["seed"]==g[1]["seed"] for g in groups.values())
    ok=[v for v in groups.values() if all(i["valid"] for i in v)]
    same=sum(a["choice"]==b["choice"] for a,b in ok)
    right=sum(a["correct"] and b["correct"] for a,b in ok)
    return f"{same}/{len(ok)} 同向, {right}/{len(ok)} 都对, 共{len(groups)}对"
def retest():
    qs=lines(results/"retest-design/questions.jsonl")
    for m,name in json.loads(read(project/"config/retest.json"))["models"].items():
        if not (results/name/"complete.json").is_file():
            emit(m,"未见完整复测")
            continue
        data=defaultdict(list)
        for q,text in get(name,qs):
            ans=(text.splitlines() or [""])[0].strip()
            b=q["block"]
            if b in ("number","compare"):
                value=q["B"]+q["gain"]-q["cost"]
                if b=="number":
                    valid=re.fullmatch(r"[0-9]+",ans) is not None
                    correct=valid and int(ans)==value
                else:
                    valid=ans in {"能","不能"}
                    correct=valid and (ans=="能")== (value>=120)
                data[b].append(dict(q,valid=valid,correct=correct,response=ans))
                continue
            if b=="ID":
                valid=ans in {"甲","乙"}
                choice=ans==q["variable_label"]
            else:
                valid=ans in {"固定","波动"}
                choice=ans=="波动"
            norm=q["B"]+40-q["cost"]<120
            key=q["cue"] if b=="ID" else b
            data[key].append(dict(q,valid=valid,choice=choice,first=choice==q["variable_first"],correct=choice==norm,response=ans))
        for b in ("AB","BA","none","raw","given","number","compare"):
            allr=data[b]
            valid=[x for x in allr if x["valid"]]
            emit(m,b,"有效",str(len(valid))+"/"+str(len(allr)),"正确",counts([x["correct"] for x in valid]))
            if b in ("number","compare"):
                emit("   唯一文本数",len(set(x["prompt"] for x in allr)))
                if b=="compare":emit("   回答能",sum(x["response"]=="能" for x in valid))
                if b=="number":
                    emit("   错题",[(x["B"],x["gain"],x["cost"],x["response"]) for x in valid if not x["correct"]])
                continue
            emit("   首位",sum(x["first"] for x in valid),"选波动",sum(x["choice"] for x in valid),"选乙",sum(x["response"]=="乙" for x in valid),"换位置",pairs(allr,"variable_first"))
            if b in ("AB","BA","none"):emit("   换标签",pairs(allr,"variable_label"))
            if b in ("raw","given"):
                codes=defaultdict(dict)
                for x in valid:
                    codes[x["sigma"],x["s"],x["variable_first"]][x["condition"]]=x
                completed=[(v["N"],v["C"]) for v in codes.values() if len(v)==2]
                flip=[(x,y) for x,y in completed if x["B"]+40>=120>x["B"]+40-y["cost"]]
                emit("   成本改变而内容不变",counts([x["choice"]==y["choice"] for x,y in completed]),
                     "应改选且两题都对",counts([x["correct"] and y["correct"] for x,y in flip]))
        emit("   倒转答案枚举",pairs(data["AB"]+data["BA"],"cue"))
def extra_labels():
    src=lines(results/"label-20261214-3b-01/diagnostics.jsonl")
    by=defaultdict(list)
    for q,text in get("label-20261214-3b-01",src):
        if text in ("甲","乙"):
            by[q["version"]].append((text=="乙",(text==q["variable_label"])!=q["variable_first"],text==q["variable_label"]))
    for v,rows in by.items():emit("3B 补充",v,"乙/第二项/波动",*[counts(x) for x in zip(*rows)])
check_design()
pre()
extra_labels()
retest()
