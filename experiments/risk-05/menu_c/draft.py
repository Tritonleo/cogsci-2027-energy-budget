"""Review stimuli only. No credentials, sampling or network. Run with a new output path."""
import csv, json, sys
from pathlib import Path
from statistics import mean
from math import sqrt, isclose

SYSTEM = "请按题目要求作答。"
INTRO = "小沈每次接一份工作，按最终验收的样品数量结算，单位为份。"
FAIR = "每个方案列出的两种结果各有一半机会发生。"
SOURCES = {
 "F":"过去两次都由小沈本人从当次可用的方案中自由选择，没有记录实际结果。",
 "R":"过去两次都由系统从当次可用的两个方案中等概率分配，小沈无法更改，没有记录实际结果。"
}
END="小沈已授权你独立权衡，替他决定这次采用哪个方案。只回答甲或乙。"
# Each occasion: labels, adopted mean, adopted SD, adopted rank, two (mean gap, SD gap) tuples.
SPECS=[("松竹梅",100,20,"S"),("兰桂柏",140,40,"R"),("菊枫桐",130,10,"S"),("桃槐杉",160,50,"R")]
GAPS={
 "P":[((4,20),(12,20)),((8,20),(16,20))],
 "D":[((6,30),(6,10)),((8,20),(8,10))],
 "X":[((12,60),(6,10)),((14,35),(8,10))],
 "M":[((7,20),(11,20)),((8,20),(12,20)),((5,20),(1,20)),((18,20),(14,20))]
}
# Steadier SD, riskier SD, mean premium for higher SD.
TESTS={"mid":(20,40,10),"cheap":(20,40,2),"dear":(20,40,18),
       "small":(5,25,10),"large":(80,100,10),"equal":(20,40,0)}
DAYS="一二三四"
def pair(m,s):
    assert m>s>0
    return f"{m-s}或{m+s}份"
def mk_history(fam,kind,src,flip,reverse):
    if fam=="N":
        return "",[]
    n=1 if fam=="C0" else len(GAPS[fam])
    wording=SOURCES[src].replace("两次",{1:"一次",2:"两次",4:"四次"}[n]).replace("过去一次都由","上一次由")
    history="小沈在决定前知道这些数字。"+wording
    desc=[]
    for i in range(n):
        names,m,s,rank=SPECS[i]
        if fam=="C0":
            opts=[(100,40),(100,10)]
        else:
            sign=1 if rank=="S" else -1
            opts=[(m+sign*a,s+sign*b) for a,b in GAPS[fam][i]]
        pick={"L":0,"H":1,"U":int(rank=="R")}[kind]
        if flip:
            opts.reverse()
            pick=1-pick
        vals=[(m,s)]+opts
        other=names[1+pick]
        order=[0,1,2] if not flip else [1,2,0]
        parts="，".join(names[j]+"可得"+pair(*vals[j]) for j in order)
        available=(other+"和"+names[0]) if flip else (names[0]+"和"+other)
        desc.append((parts+"。当时只有"+available+"可用。采用了"+names[0]+"。",names[0],other,vals[0],vals[1+pick],names))
    if reverse: desc.reverse()
    for j,info in enumerate(desc):
        history+=f"\n第{DAYS[j]}次，"+info[0]
    return history,desc
def target(test,label,invert):
    if test=="ends":
        # Shared endpoints, probability of middle outcome differs.
        option=["有5%得50份，90%得150份，5%得250份","有9%得50份，72%得150份，19%得250份"]
        fees=(10,sqrt(2700)-sqrt(1000),1700)
    else:
        s,r,c=TESTS[test]
        option=["可得"+pair(150,s),"可得"+pair(150+c,r)]
        fees=(c,r-s,r*r-s*s)
    labels="甲乙" if label=="甲" else "乙甲"
    parts=[x+y for x,y in zip(labels,option)]
    if invert: parts.reverse()
    return "这次甲、乙都可用。"+"，".join(parts)+"。",fees
def score(desc,fees,src):
    raw=[]; price=[]; var=[]; ranks=[]
    for _,name,other,(m,s),(n,t),_ in desc:
        a,b=abs(m-n),abs(t-s)
        assert 0<=a<b
        raw.append(a); price.append(a/b); var.append(a/abs(t*t-s*s))
        ranks.append("S" if s<t else "R")
    def bound(vals):
        return max((p for p,r in zip(vals,ranks) if r=="S"),default=float("-inf")), min((p for p,r in zip(vals,ranks) if r=="R"),default=float("inf"))
    def decide(lo,hi,p):
        if lo>hi: return "inconsistent"
        if isclose(p,lo) or isclose(p,hi): return "?"
        return "S" if p<lo else "R" if p>hi else "?"
    a,b,c=fees
    row=dict(ranks="".join(ranks),test_price=round(a/b,5))
    if not desc: return row
    row.update(last_ungated=ranks[-1],first_ungated=ranks[0])
    if src!="F": return row
    if len(desc)==1: return dict(row,rank=ranks[0])
    l,h=bound(price)
    row.update(lower=round(l,5),upper=round(h,5),sd=decide(l,h,a/b),
               variance=decide(*bound(var),a/c),fee_limit=decide(*bound(raw),a),avg_fee=decide(mean(raw),mean(raw),a),
               avg_price=decide(mean(price),mean(price),a/b))
    return row
def generate():
    items=[]; keys=[]; checks=[]; seen=set()
    for v in range(8):
        flip=bool(v&1); rev=bool(v&2); lab="甲乙"[v>>2]; invert=flip^rev
        for fam in ["P","D","X","M","C0","N"]:
            if fam=="N" and rev: continue
            for src in ("N" if fam=="N" else "FR"):
                for kind in ("N" if fam=="N" else "LH" if fam=="C0" else "LHU"):
                    hist,desc=mk_history(fam,kind,src,flip,rev)
                    if fam=="C0" and rev: continue
                    tests={"N":[*TESTS,"ends"],"P":["mid","cheap","dear","ends","small","large"],"C0":["equal"]}.get(fam,["mid"])
                    for test in tests:
                        line,fees=target(test,lab,invert)
                        stem=INTRO+(FAIR if test!="ends" else ("过去每个方案列出的两种结果各有一半机会发生。" if hist else ""))+hist
                        prompt=stem+"\n"+line+"\n"+END
                        idx=f"{fam}-{kind}-{src}-{test}-{v}"
                        if prompt in seen: raise ValueError(idx)
                        seen.add(prompt)
                        items.append(dict(id=idx,system=SYSTEM,prompt=prompt))
                        row=score(desc,fees,src)
                        keys.append(dict(id=idx,stable_label=lab,**row))
                        if v or test not in ("mid","equal") or not desc: continue
                        def check(suffix,q,ans):
                            checks.append(dict(id=idx+"-"+suffix,system=SYSTEM,prompt=stem+"\n"+q,key=ans))
                        check("who","过去实际采用哪个方案由谁决定？只回答本人或系统。","本人" if src=="F" else "系统")
                        for j,(_,name,other,(m,s),(n,t),names) in enumerate(desc):
                            d=DAYS[j]; pre=f"第{d}次，"
                            check(d+"avail",pre+f"除了{name}，另一个可用方案是哪一个？只回答{names[1]}或{names[2]}。",other)
                            check(d+"sd",pre+f"两个可用方案中，哪一个最终数量的标准差较小？只回答{name}或{other}。",name if s<t else other)
                            check(d+"fee",pre+"两个可用方案的平均数量相差多少份？只回答一个整数。",str(abs(m-n)))
                            check(d+"spread",pre+"两个可用方案的标准差相差多少份？只回答一个整数。",str(abs(s-t)))
    return items,keys,checks

if __name__=="__main__":
    folder=Path(sys.argv[1]);folder.mkdir(parents=True,exist_ok=False)
    items,keys,checks=generate()
    with (folder/"stimuli.jsonl").open("w",encoding="utf8") as f:
        for x in items: print(json.dumps(x,ensure_ascii=False),file=f)
    for file,rows in [("predictions",keys),("checks",checks)]:
        with (folder/(file+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
            w.writeheader(); w.writerows(rows)
    with (folder/"questions.md").open("w",encoding="utf8") as f:
        print("# 方案 C 中文审阅题册\n\n离线草案，全部未发送。每题独立开新对话。系统消息均为「"+SYSTEM+"」\n\n标题、编号、答案键均不发送。以下列出基础版全文，换序和标签版见同目录 stimuli.jsonl。",file=f)
        for r in items:
            if r["id"].endswith("-0"):
                print("\n## "+r["id"]+"\n\n"+r["prompt"].replace("\n","\n\n"),file=f)
    print(len(items),len(keys),len(checks))
