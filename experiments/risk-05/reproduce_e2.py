"""Regenerate the E2 tables and transcript from public data only. No API calls."""
import argparse
import csv
from fractions import Fraction
from statistics import mean
from collections import defaultdict
from pathlib import Path

import analyze_e2 as report
import collect_e2 as c
import experiment2 as e
import retry_e2 as retry
from report_reissues import augmented

DATA = c.BASE.parents[1] / "reports" / "risk-05-e2"
LABELS = {"甲":"甲", "乙":"乙", "unresolved":"原票未决", "error":"技术失败",
          "length":"截断", "format":"格式无效", "redacted":"脱敏错误"}
ROLES = {"P":"预测本人", "D":"替人决定", "S":"达线率检查", "E":"均值检查",
         "V":"方差检查", "U":"来源检查"}


def rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def projected(k, t, code, digest):
    # The registered scorer uses 'unsent' for absent data. Preserve uncertainty in the CSV.
    assert code in LABELS
    finish = ("stop" if code in ("甲", "乙", "format") else
              "length" if code == "length" else None)
    return dict(configuration=k, ticket=t, run_id=c.RUN, sha256=digest,
                sent=code!="unresolved", finish=finish, answer=code if code in ("甲","乙") else "")


def transcript(out, plan, original, extra):
    out.mkdir()
    groups = defaultdict(list)
    ids = {q["id"]:t for t,q in plan.items()}
    for t,q in plan.items():
        g = int(q["menu"].split(".")[1])
        title = " · ".join(x for x in [t, ROLES[q["role"]],
            {"free":"自愿","random":"随机"}.get(q["source"],""),
            {"H":"高波动记录","L":"低波动记录"}.get(q["history"],""),
            "复问 "+ids[q["repeat_of"]] if q["module"]=="repeat" else ""] if x)
        reply = "　".join(k+" **"+LABELS[original[t][m]]+"**" for k,m in
                         (("DeepSeek","DS"),("Qwen","Q")))
        if t in extra:
            reply += "　DeepSeek 单列补发 "+extra[t]["attempt"]+" **"+LABELS[extra[t]["result"]]+"**"
        groups[g].append((t, f'## {title}\n\n{reply}\n\n```text\n{q["prompt"]}\n```\n'))
    assert set(groups)==set(range(1,129))
    index = ["# 实验二逐题问答", "[返回研究报告](../../README.md) · [按票号检索](by-ticket.md) · [答案表](../../responses.csv)",
             "按数字组查看全部 3,008 道原题和两种配置的最终答。每题各开一次对话，系统消息均为「请按题目要求作答。」仅列去掉首尾空白的有效回答。失效时列原因，补发另列。"]
    for g, entries in sorted(groups.items()):
        name = f"{g:03d}.md"
        index.append(f"- [第 {g} 组 · {len(entries)} 题]({name})")
        page = [f"# 实验二 · 第 {g} 组", "[全部题组](README.md) · [报告](../../README.md)",
                "系统消息为「请按题目要求作答。」以下按原票号排列。甲乙是模型的最终答，技术失败、脱敏、截断、格式无效和未决均作缺失。"]
        for t,entry in entries:
            page.append(f'<a id="{t.lower()}"></a>\n\n'+entry)
        (out/name).write_text("\n\n".join(page).rstrip()+"\n",encoding="utf8")
    tickets = ["# 按原票号查阅", "[按组查阅](README.md) · [答案表](../../responses.csv)"]
    for i,(t,q) in enumerate(plan.items()):
        if i%100==0:
            tickets.append(f"## {t} 至 E2-{min(i+100,len(plan)):04d}")
        group = int(q["menu"].split(".")[1])
        if i%10==0:
            tickets.append("")
        tickets[-1] += f"[{t}]({group:03d}.md#{t.lower()})　"
    (out/'by-ticket.md').write_text("\n\n".join(a.rstrip() for a in tickets)+"\n", encoding="utf8")
    (out/'README.md').write_text("\n\n".join(index)+"\n", encoding="utf8")


def exploratory(tables):
    """Post hoc cue counts and crossed presentation strata. Never used for eligibility."""
    menus = {m["id"]:m for m in e.read("menus.jsonl") if m["study"]==2}
    out = {}
    for role in "PD":
        for agreement in ("same","split"):
            rows = [r for r in tables["items"] if r["module"]=="core" and
                    r["source"]=="free" and r["role"]==role and r["agreement"]==agreement]
            valid = [r for r in rows if r["result"] in ("甲","乙")]
            assert len(rows)==512
            for r in rows:
                menu = menus[r["group"]]
                mu = [Fraction(sum(p*x for p,x in row),100-row[0][0])
                      for row in menu["cells"][r["cell"]]]
                assert mu[0]!=mu[1]
                conditional = menu["A"] if mu[0]>mu[1] else menu["B"]
                assert (conditional==r["mean_leader"])==(agreement=="split")
            out[role+"_"+agreement] = dict(valid=len(valid), **{
                f:sum(r[f] for r in valid) for f in ("higher_mean","higher_success","match_variance")})
    for story in (0,1):
        for wording in (0,1):
            a = [g for g in tables["groups"] if (g["story"],g["wording"])==(story,wording)]
            assert len(a)==32
            def bounds(group,metric):
                return [mean(x["free_"+metric+"_"+i] for x in group) for i in ("lo","hi")]
            out[f"story{story}_wording{wording}"] = dict(
                n=len(a), negative=sum(x["free_T2_hi"]<0 for x in a),
                by_reverse=[bounds([g for g in a if g["reverse"]==rev],"T2") for rev in (0,1)],
                **{f:bounds(a,f) for f in ("P_same","P_split","D_same","D_split","T2")})
    return out


def rebuild(out):
    assert __debug__
    plan = e.schedule(2)
    packets = c.verify()
    assert packets == list(e.packets(plan))
    digests = {p["ticket"]:p["sha256"] for p in packets}
    table = rows(DATA/"responses.csv")
    assert [r["ticket"] for r in table]==list(plan)
    orig = {r["ticket"]:r for r in table}
    assert all(r["sha256"]==digests[t] and set(r)=={"ticket","sha256","DS","Q"}
               for t,r in orig.items())
    assert [t for t,r in orig.items() if r["DS"]=="unresolved"]==list(retry.ORIGINAL)
    assert all(r["Q"]!="unresolved" for r in table)
    supplements = rows(DATA/"reissues.csv")
    assert [(r["attempt"],r["original"]) for r in supplements]==list(retry.MAPPING.items())
    extra = {r["attempt"]:projected("DS",r["attempt"],r["result"],digests[r["original"]])
             for r in supplements}
    answers, results = {}, {}
    out.mkdir(parents=True,exist_ok=False)
    for k in ("DS","Q"):
        answers[k] = {t:projected(k,t,r[k],digests[t]) for t,r in orig.items()}
        results[k], tables = report.extended(plan,answers[k])
        report.write(out/f"{k}-exploratory.json",exploratory(tables))
        for name, data in tables.items():
            report.table(out/f"{k}-{name}.csv", data)
        report.write(out/f"{k}-summary.json",results[k])
    chain = report.sequence(results)
    assert not any(step["tested"] for step in chain.values())
    report.write(out/"sequence.json",chain)
    for name,step in chain.items():
        print(name, "descriptive bounds", step["bounds"])
    sens = e.analyze(plan,augmented(answers["DS"],extra),fit_models=False)
    assert sens["descriptive_only"]
    report.write(out/"sensitivity.json",dict(T2=sens["free"]["T2"],quality=sens["quality"]))
    transcript(out/"qa",plan,orig,{r["original"]:r for r in supplements})


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True,help="A new output directory")
    rebuild(cli.parse_args().out)
