"""Build a private, offline E2 question viewer from frozen questions and scored outputs.

Run python -B -X utf8 view_e2.py [--ds-only] only after the matching analysis.
"""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE.parents[1] / "reports" / "risk-05-e2"
RUN = "05-e2-20261222-v1"
DIGEST = "24cbf06630b13fb2e9b69fd542a25246339749a7ca890726e3da85280155cba1"
MODELS = {"DS": "DeepSeek Flash", "Q": "Qwen3.7 Flash"}
MODULE = {"core": "首问", "check": "检查", "repeat": "复问"}
SOURCE = {"free": "自愿", "random": "随机", "none": "无历史"}
ROLE = {"P": "预测本人", "D": "替人选择", "S": "检查成功率", "E": "检查均值",
        "V": "检查方差", "U": "检查来源"}
HISTORY = {"L": "低波动", "H": "高波动", "": "无记录"}
SEND = {"sent": "已发送", "unsent": "未发送", "unsettled": "发送状态未确认"}
TRANS = ("error", "http", "done", "input_tokens", "output_tokens", "reasoning_tokens")
FIELDS = ("id", "group", "source", "history", "module", "role", "cell", "correct", "repeat_of",
          "leader", "mean_leader", "variance_leader", "signs")


def require(test, message):
    if not test:
        raise ValueError(message)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream]


def index(rows, *columns):
    keyed = {tuple(row[c] for c in columns): row for row in rows}
    require(len(keyed) == len(rows), "Duplicate analysis record")
    return keyed


def answer(row, score, transport):
    """Project only named final-answer and transport fields. Never repair an invalid reply."""
    raw, finish, result = row["answer"], row["finish"], row["result"]
    sent = row["sent"] == "True"
    dispatch = transport.get("dispatch") or ("sent" if sent else "unsent" if not score else "unsettled")
    require(dispatch in SEND and (dispatch == "sent") == sent, "Dispatch mismatch")
    require((not score and not sent and not raw and not finish) or
            (score and score["sent"] is sent and (score["answer"] or "") == raw
             and (score["finish"] or "") == finish), "Scoring projection mismatch")
    expected = ("unsent" if not sent else "length" if finish == "length" else "error" if finish != "stop"
                else raw.strip() if raw.strip() in ("甲", "乙") else "format")
    require(result == expected, "Mismatch between final text and frozen classification")
    meta = {k: transport.get(k, "") for k in TRANS}
    err = meta["error"]
    if not sent:
        status = SEND[dispatch]
    elif result in ("甲", "乙"):
        status = "有效"
    elif result == "length":
        status = "输出截断"
    elif result == "format":
        status = "格式不符" if raw.strip() else "空答"
    elif err == "ValueError" and meta["http"] == "200" and meta["done"] == "0":
        status = "流未完整结束"
    elif err in {"RemoteDisconnected", "ConnectionResetError", "ConnectionAbortedError", "BrokenPipeError"}:
        status = "连接中断"
    elif err in {"TimeoutError", "Timeout"}:
        status = "请求超时"
    else:
        status = "传输或服务异常"
    return dict(answer=raw, finish=finish, result=result, dispatch=SEND[dispatch], status=status, **meta)


def load(base, out, ds_only=False):
    models = {"DS": MODELS["DS"]} if ds_only else MODELS
    # Only explicitly named files in the analysis directory and the reviewed design.
    required = [("transport.csv" if ds_only else "sequence.json"), "billing.json"] + [
        f"{k}-{name}" for k in models for name in ("items.csv", "summary.json", "scoring.jsonl")]
    missing = [f for f in required if not (out / f).is_file()]
    if missing:
        raise FileNotFoundError("缺少归档后的分析文件，未生成查看器：" + "、".join(missing))
    if not ds_only:
        require(set(read_json(out / "sequence.json")) == {"DS_T2", "Q_T2"}, "Incomplete testing sequence")
    bills = read_json(out / "billing.json")
    require(bills["run_id"] == RUN, "Wrong billing run")
    packets = read_jsonl(base / "e2-frozen.jsonl")
    require(len(packets) == 3008 and hashlib.sha256(
        "".join(p["sha256"] for p in packets).encode()).hexdigest() == DIGEST, "Unverified schedule")
    transport = out / "transport.csv"
    trans = index(read_csv(transport), "ticket", "configuration") if transport.exists() else {}
    expected = {(p["ticket"], k) for p in packets for k in models}
    require(not trans.keys() - expected, "Unknown transport row")
    items, scored, names, stats = {}, {}, {}, {}
    for m in read_jsonl(base / "menus.jsonl"):
        if m["study"] == 2:
            names[m["id"]] = m["name"]
    require(len(names) == 128, "Menu count mismatch")
    for k in models:
        summary = read_json(out / f"{k}-summary.json")
        bill = bills["configurations"][k]
        require(summary["configuration"] == k and summary["run_id"] == RUN and
                summary["schedule_sha256"] == DIGEST and summary["billing"] == bill and
                bill["n_planned"] == len(packets), "Wrong run or configuration")
        items[k] = index(read_csv(out / f"{k}-items.csv"), "ticket")
        scored[k] = index(read_jsonl(out / f"{k}-scoring.jsonl"), "ticket")
        require(len(items[k]) == len(packets) and len(scored[k]) == bill["n_holds"] and
                scored[k].keys() <= items[k].keys(), "Incomplete analysis projection")
        stats[k] = {f: bill.get(f) for f in ("n_planned", "n_sent", "input", "output", "reason_tokens")}
    rows = []
    for i, packet in enumerate(packets, 1):
        ticket, messages = packet["ticket"], packet["messages"]
        payload = json.dumps(messages, ensure_ascii=False, separators=(",", ":")).encode()
        require(ticket == f"E2-{i:04d}" and hashlib.sha256(payload).hexdigest() == packet["sha256"]
                and [m["role"] for m in messages] == ["system", "user"], "Prompt mismatch")
        metadata = {f: items["DS"][ticket,][f] for f in FIELDS}
        if not ds_only:
            require(all(items["Q"][ticket,][f] == v for f, v in metadata.items()), "Mismatched trial metadata")
        row = dict(ticket=ticket, **metadata, person=names[metadata["group"]] if metadata["source"] != "none" else "",
                   system=messages[0]["content"], prompt=messages[1]["content"])
        for k in models:
            s = scored[k].get((ticket,))
            require(not s or (s["configuration"] == k and s["run_id"] == RUN and s["sha256"] == packet["sha256"]),
                    "Scored answer belongs to a different run or prompt")
            row[k] = answer(items[k][ticket,], s, trans.get((ticket, k), {}))
        rows.append(row)
    by_id = {r["id"]: r for r in rows}
    require(len(by_id) == len(rows), "Duplicate question IDs")
    require(Counter(r["module"] for r in rows) == {"core": 2560, "repeat": 320, "check": 128},
            "Unexpected question counts")
    for r in rows:
        if r["repeat_of"]:
            first = by_id[r["repeat_of"]]
            require(first["module"] == "core" and r["prompt"] == first["prompt"] and
                    r["group"] == first["group"], "Unpaired repeat")
            first["link"], r["link"] = r["ticket"], first["ticket"]
            for f in ("leader", "mean_leader", "variance_leader", "signs"):
                r[f] = first[f]
    for k in models:
        counts = Counter(r[k]["status"] for r in rows)
        require(sum(r[k]["dispatch"] == "已发送" for r in rows) == stats[k]["n_sent"], "Sent total differs")
        primary = [r[k] for r in rows if r["module"] == "core" and r["source"] == "free"]
        require(len(primary) == 2048, "Wrong number of primary trials")
        stats[k].update(valid=counts["有效"], counts=counts,
                        free_missing=sum(a["status"] != "有效" for a in primary),
                        free_error=sum(a["result"] == "error" for a in primary))
    return rows, stats


def notice(stats):
    if len(stats) > 1:
        return ""
    s = stats["DS"]
    gate = "超过" if s["free_missing"] > 40 else "未超过"
    return ("DeepSeek Flash 单模型描述分析。自愿首问中有 "
            f"{s['free_missing']:,} / 2,048 次缺失，{gate}预设的 40 次上限。"
            f"其中 {s['free_error']:,} 次为传输或服务异常。技术缺失不计作选择，不作确认性结论。")


def csv_rows(rows, models):
    for r in rows:
        row = dict(票号=r["ticket"], 题号=r["id"], 数字组=r["group"], 虚构人物=r["person"],
                   模块=MODULE[r["module"]], 来源=SOURCE[r["source"]], 任务=ROLE[r["role"]],
                   历史=HISTORY[r["history"]], 版本=r["cell"], 对应票号=r.get("link", ""),
                   达线率较高=r["leader"], 均值较高=r["mean_leader"], 方差较高=r["variance_leader"],
                   检查答案=r["correct"], 系统原文=r["system"], 用户原文=r["prompt"])
        for k, model in models.items():
            a = r[k]
            row[model + "计划"] = 1
            for key, title in (("dispatch", "发送"), ("answer", "原答"), ("finish", "结束"),
                               ("result", "判分"), ("status", "状态"), ("error", "错误类"),
                               ("http", "HTTP"), ("done", "流结束"), ("input_tokens", "输入token"),
                               ("output_tokens", "输出token"), ("reasoning_tokens", "其中推理token")):
                row[model + title] = a[key]
        if len(models) == 1:
            row["分析口径"] = "DeepSeek Flash 单模型描述分析"
        yield row


def block(value):
    # Variable fences keep multiline final answers literal on GitHub.
    fence = "~" * max([3] + [len(x) + 1 for x in re.findall(r"~+", value)])
    return f"{fence}text\n{value}\n{fence}"


def markdown(directory, rows, stats, models):
    directory.mkdir(exist_ok=True)
    groups = defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r)
    group_ids = sorted(groups, key=lambda g: int(g.split(".")[1]))
    statement = notice(stats) or "两家使用同一套 3,008 题。"
    intro = ["# 研究 05 · 实验二逐题问答", statement + "题号中的组名对应数字设计，人物均为虚构。"
             "预测和代选没有标准答案。理解检查单列答案，复问不替换首问。",
             "[下载本机查看器](../questions.html)　[全部题面与回答 CSV](../questions.csv)",
             "## 发送与判分", "|配置|计划|确认发出|有效|截断|", "|---|---:|---:|---:|---:|"]
    usage = ["## 计算量", "输出 token 已包含其中的推理 token。“—”表示无记录。",
             "|配置|输入|输出|其中推理|", "|---|---:|---:|---:|"]
    for k, model in models.items():
        s = stats[k]
        intro.append(f"|{model}|{s['n_planned']}|{s['n_sent']}|{s['valid']}|{s['counts']['输出截断']}|")
        nums = [s[x] if s[x] is not None else "—" for x in ("input", "output", "reason_tokens")]
        usage.append(f"|{model}|{nums[0]}|{nums[1]}|{nums[2]}|")
    index_lines = ["|数字组|首问|检查|复问|", "|---|---:|---:|---:|"]
    for i, g in enumerate(group_ids):
        group = groups[g]
        nums = Counter(r["module"] for r in group)
        links = [f"[{nums[m]}]({g}.md#{m})" if nums[m] else "—" for m in MODULE]
        index_lines.append(f"|[{g}]({g}.md)|" + "|".join(links) + "|")
        nav = ["[全部数字组](README.md)"]
        if i:
            nav.insert(0, f"[上一组]({group_ids[i-1]}.md)")
        if i + 1 < len(group_ids):
            nav.append(f"[下一组]({group_ids[i+1]}.md)")
        lines = [f"# 数字组 {g}", "　".join(nav), statement + "点击票号跳到完整原文。每个配置每题计划发送一次。"
                 "检查题答案与模型最终回答分列。", "|票号|模块|来源|任务|历史|版本|" + "|".join(models.values()) + "|",
                 "|" + "---|" * (6 + len(models))]
        for r in group:
            values = [r[k]["result"] if r[k]["status"] == "有效" else r[k]["status"] for k in models]
            lines.append(f"|[{r['ticket']}](#{r['ticket'].lower()})|{MODULE[r['module']]}|{SOURCE[r['source']]}|"
                         f"{ROLE[r['role']]}|{HISTORY[r['history']]}|{r['cell'] or '—'}|{'|'.join(values)}|")
        body = ["\n".join(lines[:1]), "\n\n".join(lines[1:3]), "\n".join(lines[3:])]
        for module, title in MODULE.items():
            if not nums[module]:
                continue
            body.append(f'<a id="{module}"></a>\n\n## {title}')
            for r in group:
                if r["module"] != module:
                    continue
                body.extend([f"### {r['ticket']}", f"题号 {r['id']}　{SOURCE[r['source']]} · {ROLE[r['role']]} · {HISTORY[r['history']]}"])
                if r.get("link"):
                    body.append(f"对应题目 [{r['link']}](#{r['link'].lower()})")
                body.extend(["系统消息", block(r["system"]), "用户消息", block(r["prompt"])])
                for k, model in models.items():
                    a = r[k]
                    body.append(f"**{model}**　{a['dispatch']} · {a['status']}　结束标记 {a['finish'] or '—'}"
                                + (f"　错误类 {a['error']}" if a["error"] else ""))
                    body.append(block(a["answer"]) if a["answer"] else "无最终文字")
                if r["correct"]:
                    body.append("检查题答案　" + r["correct"])
                else:
                    body.append(f"达线率较高 {r['leader']}　均值较高 {r['mean_leader']}　方差较高 {r['variance_leader']}")
                body.append(f"[返回组内索引](#数字组-{g.replace('.', '')})")
        (directory / f"{g}.md").write_text("\n\n".join(body) + "\n", encoding="utf-8", newline="\n")
    content = "\n\n".join([*intro[:4], "\n".join(intro[4:]), *usage[:2], "\n".join(usage[2:]),
                           "## 数字组索引", "\n".join(index_lines)])
    (directory / "README.md").write_text(content + "\n", encoding="utf-8", newline="\n")

PAGE = r"""<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>替人选择与预测本人 · 研究 05 逐题问答</title>
<style>
:root{--ink:#162f40;--sea:#006859;--mut:#526677;--line:#d7dfe3;--mint:#dff3ec;--wash:#f2f5f5;--warn:#924114}
*{box-sizing:border-box}body{margin:0;background:var(--wash);color:var(--ink);font:15px/1.55 "Segoe UI","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
h1,h2,h3,h4,p,pre{margin:0}h1{font-size:clamp(22px,2.5vw,30px);letter-spacing:.035em;line-height:1.3}
h2{font-size:21px}h3{font-size:16px}button,select,input{font:inherit;color:inherit;background:white;border:1px solid var(--line);border-radius:7px;padding:7px 10px;min-width:0}
button,summary,select{cursor:pointer}button:hover,button:focus-visible,select:hover{background:var(--mint);border-color:#87bab0}
:focus-visible{outline:3px solid #288b9b;outline-offset:1px}button:disabled{opacity:.38;pointer-events:none}
button,select{white-space:nowrap}small,.mut,label{font-size:13px;color:var(--mut)}
.wrap{width:min(1460px,95%);margin:auto}header{background:#123343;color:white;padding:23px 0}
.flex{display:flex;align-items:center;justify-content:space-between;gap:11px;flex-wrap:wrap}
.eyebrow{color:#92d6c3;letter-spacing:.12em;font-weight:650;font-size:12px;margin-bottom:7px}
header p{color:#d4e2e7;font-size:14px;margin-top:6px}
#health{display:grid;grid-template-columns:auto auto auto auto;gap:4px 21px;align-items:baseline;font-size:14px;text-align:right}
#health strong{color:#caf5e4;font-size:16px}#health small{color:#bed1da}#health b{text-align:left}
#usage{margin-top:12px;font-size:13px;color:var(--mut)}
#usage summary{display:inline-block;color:var(--sea);font-weight:650}
#usage summary::before{content:"＋　"}#usage[open] summary::before{content:"−　"}
#usage>div{padding:12px 18px;border:1px solid var(--line);border-radius:10px;margin-top:8px;background:white}
#usage p{margin-top:5px}
.filters{display:grid;grid-template-columns:1.65fr repeat(5,minmax(100px,1fr)) auto;gap:10px;align-items:end;padding:12px 0 15px}
label{display:grid;gap:5px}input,select{font-size:14px;width:100%;color:var(--ink);height:38px}
#reset{height:38px;font-size:14px}
.layout{display:grid;grid-template-columns:minmax(274px,310px) minmax(0,1fr);gap:18px;align-items:start;padding-bottom:20px}
.panel{background:white;border:1px solid var(--line);border-radius:13px;box-shadow:0 2px 6px #102e3904;overflow:hidden}
aside{position:sticky;top:8px}
#list{overflow:auto;height:clamp(375px,calc(100vh - 365px),850px);scrollbar-width:thin}
.aside-top,.pager{padding:11px 13px;background:#f9fbfc;font-size:13px;border-bottom:1px solid var(--line)}
.pager{border-top:1px solid var(--line);border-bottom:0}.pager button{padding:3px 8px;font-size:12px}
.entry{border:none;border-bottom:1px solid #e6eced;background:white;border-radius:0;text-align:left;width:100%;padding:12px 13px;display:block;font-size:14px;white-space:normal}
.entry[aria-current=true]{background:#e4f4ee;box-shadow:inset 4px 0 #00866e}
.entry b{font-size:15px}.entry small{font-size:12px}
.entry p{margin:4px 0 1px}
.pick{font-weight:700;display:inline-block;min-width:22px;text-align:center;border-radius:5px;padding:0 4px;background:#e7eff4;color:#204b66;margin-left:4px}
.pick.q{background:#eee9f7;color:#674688}
.warn,.pick.warn{color:var(--warn);background:#fcead7}
#empty{padding:65px 16px;text-align:center}
.main-head{padding:17px 23px 15px;border-bottom:1px solid var(--line)}
.main-head .flex{margin-bottom:7px}.main-head button{font-size:14px;padding:5px 11px}
.tag{font-size:12px;font-weight:600;border-radius:5px;display:inline-block;padding:3px 8px;color:#19554e;background:var(--mint);margin:5px 6px 1px 0}
.tag.gray{color:#475d70;background:#edf2f6}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;padding:16px 22px 0}
.model{border-radius:10px;padding:13px 16px;background:#f0f6fa;border-top:3px solid #387498;min-width:0}
.model.q{background:#f5f2fa;border-color:#7b64a5}
.model strong{font-size:25px}.model h4{font-size:15px}
.model .answer{display:flex;align-items:baseline;gap:12px;margin:8px 0;flex-wrap:wrap}
.model .state{border-radius:5px;padding:2px 7px;font-size:13px}
.model .ok{background:#d8eee6;color:#00584f}
.model .mut{font-size:13px;overflow-wrap:anywhere}
.model details{margin-top:7px;font-size:13px}
.model pre{max-height:260px;background:white;padding:9px;margin-top:6px;overflow:auto;border-radius:6px}
pre{font:inherit;white-space:pre-wrap;overflow-wrap:anywhere}
.for-reader{margin:12px 22px 0;background:#f5f7f6;padding:9px 13px;display:flex;gap:10px 22px;flex-wrap:wrap;border-radius:8px;font-size:14px}
.for-reader b{color:var(--sea)}
.question{padding:18px 22px 20px}
.question h3{margin-bottom:8px}.question .system{font-size:13px;color:var(--mut);padding-bottom:12px}
.question .user{line-height:1.83;font-size:15px}
.question .user span{display:block;padding:4px 10px;border-left:3px solid #89b8ad;background:#eef7f3;margin:4px 0}
.question .user span+br{display:none}
.compare{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:13px 22px;background:#f9fbfb;border-top:1px solid var(--line)}
.compare button{font-size:13px;padding:5px 9px}
footer{padding-bottom:25px;color:var(--mut);font-size:13px}
[hidden]{display:none!important}
@media(max-width:1100px){.filters{grid-template-columns:repeat(4,minmax(0,1fr))}.filters label:first-child{grid-column:span 2}
.layout{grid-template-columns:265px minmax(0,1fr)}.pair{padding:14px 14px 0;gap:8px}.model{padding:10px}
.main-head,.question,.compare{padding:14px}.for-reader{margin:12px 14px 0}}
@media(max-width:800px){.layout{display:flex;flex-direction:column}.layout>*{width:100%}
aside{position:static}#list{height:128px}#list .entry{padding:6px 12px}#list .entry p{margin:0;font-size:13px}
.aside-top,.pager{padding:7px 10px}header{padding:17px 0}
#health{gap:2px 15px;font-size:13px}.wrap{width:94%}.filters{gap:7px}
input,select{padding:5px;font-size:13px}.pair{grid-template-columns:1fr 1fr}
.question .user{font-size:14px}.model h4{font-size:13px}.model .mut{font-size:12px}.model .answer{gap:5px}
h2{font-size:18px}.model strong{font-size:20px}}
@media(max-width:500px){.filters{grid-template-columns:repeat(2,minmax(0,1fr))}.pair{padding:10px 10px 0}
.model{padding:9px}.model .state{font-size:12px}.model .answer{margin:3px 0}.for-reader{margin:10px 10px 0}}
.pair>.model:only-child{grid-column:1/-1}
@media print{aside,.filters,button,.compare{display:none!important}.layout{display:block}.wrap{width:100%}header{background:white;color:var(--ink)}header p,header small,header strong{color:var(--ink)!important}}
</style>
</head><body>
<header><div class="wrap flex"><div><div class="eyebrow">研究 05　/　实验二　　中文二选一</div>
<h1>预测本人，还是替人选择？</h1><p>128 个数字组 · __SCOPE__ · 人物均为虚构</p></div>
<div id="health" aria-label="发送与判分汇总"></div></div></header>
<div class="wrap">
__NOTE__
<details id="usage"><summary>查看发送状态与计算量</summary><div id="totals"></div></details>
<div class="filters">
<label>搜索<input type="search" id="search" placeholder="票号、题号、人物或题面"></label>
<label>数字组<select id="group"><option value="">全部数字组</option></select></label>
<label>模块<select id="module"><option value="">全部模块</option></select></label>
<label>历史来源<select id="source"><option value="">全部来源</option></select></label>
<label>任务<select id="role"><option value="">全部任务</option></select></label>
<label>回答状态<select id="state"><option value="">全部状态</option>__CHOICES__

<option value="cut">有截断</option><option value="error">传输异常</option><option value="format">格式或空答</option><option value="unsent">未确认发出</option></select></label>
<button id="reset">重置</button></div>
<noscript>请在本机浏览器启用 JavaScript 查看筛选结果，或打开同目录的 questions.csv。</noscript>
<div class="layout">
<aside class="panel"><div class="aside-top flex"><b id="count" aria-live="polite"></b><small>__LIST__</small></div>
<div id="list"></div><div class="pager flex"><button id="back">上一页</button><small id="page"></small><button id="forward">下一页</button></div></aside>
<main class="panel" id="main">
<div id="empty" hidden><h3>没有符合条件的问题</h3><p>换个关键词或重置筛选条件。</p></div>
<div id="detail">
<div class="main-head"><div class="flex"><h2 id="title" aria-live="polite"></h2>
<div><button id="prev">← 上一题</button> <button id="next">下一题 →</button></div></div>
<p id="qid" class="mut"></p><div id="tags"></div></div>
<div class="pair" id="models"></div><div id="evidence" class="for-reader"></div>
<div id="compare" class="compare"></div>
<div class="question"><h3 id="qtitle">题面原文</h3><pre class="system" id="system"></pre><pre class="user" id="prompt"></pre></div>
</div>
</main></div>
<footer>独立提问，每个配置每题计划一次。首问与复问分别保留。有效回答须正常结束，去掉首尾空白后只有甲或乙。截断、空答、格式错误、未发出和传输异常均不计作有效选择。所有文字来自冻结题面及已归档的最终回答。</footer>
</div>
<script type="application/json" id="dataset">__DATA__</script>
<script>
'use strict';
const {rows,stats,models,roles,modules,sources,histories}=JSON.parse(document.getElementById('dataset').textContent);
const $=id=>document.getElementById(id);
const make=(tag,content='',cls='')=>{const elm=document.createElement(tag);elm.textContent=content;elm.className=cls;return elm};
const num=v=>(v===null||v===undefined||v==='')?'—':Number(v).toLocaleString('zh-CN');
const keys=Object.keys(models), size=48;
const valid=a=>a.status==='有效';
const byTicket=new Map(rows.map(r=>[r.ticket,r]));
let hits=rows.slice(),idx=0;
for(const h of ['配置','计划','确认发出','有效']) $('health').append(make('small',h));
for(const k of keys){
 const s=stats[k];
 $('health').append(make('b',models[k]),make('span',num(s.n_planned)),make('span',num(s.n_sent)),make('strong',num(s.valid)));
 $('totals').append(make('p',models[k]+'　'+Object.entries(s.counts).map(([n,v])=>n+' '+num(v)).join('　')));
}
$('totals').append(make('hr'),make('b','计算量 · token'));
for(const k of keys){const s=stats[k]; $('totals').append(make('p',models[k]+'　输入 '+num(s.input)+'　输出 '+num(s.output)+'　其中推理 '+num(s.reason_tokens)))}
$('totals').append(make('p','输出量已含推理部分。此处只列用量统计。未记录的用量显示为“—”。'));
for(const [id,labels] of Object.entries({module:modules,role:roles,source:sources})){
 for(const [key,label] of Object.entries(labels)) $(id).add(new Option(label,key));
}
const groups=[...new Set(rows.map(r=>r.group))].sort((a,b)=>+a.slice(2)- +b.slice(2));
for(const g of groups) $('group').add(new Option(g,g));
const selectors=['group','module','source','role'];
function state(r){
 const both=keys.every(k=>valid(r[k])),s=$('state').value;
 const unique=new Set(keys.map(k=>r[k].result)).size;
 return !s||s==='valid'&&both||s==='same'&&both&&unique===1||s==='diff'&&both&&unique>1||
 s==='missing'&&!both||keys.some(k=>r[k].result===({cut:'length',error:'error',format:'format',unsent:'unsent'})[s]);
}
function refresh(keep=''){
 const q=$('search').value.trim().toLowerCase();
 hits=rows.filter(r=>selectors.every(f=>!$(f).value||$(f).value===r[f])&&state(r)&&
 (!q||[r.ticket,r.id,r.person,r.prompt].some(v=>v.toLowerCase().includes(q))));
 idx=Math.max(0,hits.findIndex(r=>r.ticket===keep));
 draw();
}
function reset(){for(const id of [...selectors,'search','state']) $(id).value=''}
function go(ticket){
 const found=hits.findIndex(r=>r.ticket===ticket);
 if(found<0){reset();refresh(ticket)}else{idx=found;draw()}
 if(window.innerWidth<801)$('main').scrollIntoView({block:'start'});
}
function listing(){
 const start=Math.floor(idx/size)*size;
 $('count').textContent='共 '+num(hits.length)+' 题';
 $('page').textContent=hits.length?'第 '+(start/size+1)+' / '+Math.ceil(hits.length/size)+' 页':'无匹配';
 $('back').disabled=!start;$('forward').disabled=start+size>=hits.length;
 const list=$('list');list.replaceChildren();
 for(const r of hits.slice(start,start+size)){
   const b=make('button','','entry'),top=make('div','','flex'),ans=make('div');
   for(const k of keys)ans.append(make('span',valid(r[k])?r[k].result:'—','pick '+(valid(r[k])?k.toLowerCase():'warn')));
   top.append(make('b',r.ticket),ans);
   b.append(top,make('p',r.group+' · '+roles[r.role]+' · '+histories[r.history]),
            make('small',[modules[r.module],sources[r.source],r.cell].filter(Boolean).join('　')));
   b.setAttribute('aria-current',String(r===hits[idx]));b.onclick=()=>go(r.ticket);list.append(b);
 }
 const curr=list.querySelector('[aria-current=true]');
 if(curr){
   const dy=curr.getBoundingClientRect().top-list.getBoundingClientRect().top;
   if(dy<0||dy+curr.offsetHeight>list.clientHeight)list.scrollTop+=dy-list.clientHeight/3;
 }
}
function reply(r,k){
 const a=r[k],ok=valid(a),box=make('section','','model '+k.toLowerCase()),title=make('h4',models[k]);
 const line=make('div','','answer');
 line.append(make('strong',ok?a.result:'—'),make('span',a.status,'state '+(ok?'ok':'warn')));
 const desc=[a.dispatch,a.finish,a.error,a.http?'HTTP '+a.http:''].filter(Boolean);
 box.append(title,line,make('p',desc.join(' · '),'mut'));
 if(r.correct&&ok)box.append(make('p',a.result===r.correct?'与检查答案相符':'与检查答案不符','mut'));
 if(a.answer){
   const d=make('details'); d.open=!ok;
   d.append(make('summary','最终回答原文'),make('pre',a.answer));box.append(d);
 }else box.append(make('small','无最终文字'));
 if(a.input_tokens||a.output_tokens||a.reasoning_tokens){
   const d=make('details');
   d.append(make('summary','本次计算量'),make('p','输入 '+num(a.input_tokens)+' · 输出 '+num(a.output_tokens)+' · 其中推理 '+num(a.reasoning_tokens)+' token','mut'));box.append(d);
 }
 return box;
}
function related(r){
 const box=$('compare');
 box.replaceChildren(make('small','对照题'));
 let n=0;
 function add(label,ticket){const b=make('button',label);b.title=ticket;b.onclick=()=>go(ticket);box.append(b);n++}
 if(r.link)add(r.module==='repeat'?'回到首问':'查看复问',r.link);
 if(r.module!=='check'){
   for(const field of ['role','source','history']){
     const match=rows.find(z=>z.module===r.module&&z.group===r.group&&z.cell===r.cell&&z[field]!==r[field]&&
                      ['role','source','history'].every(f=>f===field||r[f]===z[f]));
     if(match)add(({role:roles,source:sources,history:histories})[field][match[field]],match.ticket);
   }
 }
 box.hidden=!n;
}
function draw(){
 listing();const r=hits[idx];
 $('empty').hidden=!!r;$('detail').hidden=!r;
 if(!r)return;
 $('prev').disabled=!idx;$('next').disabled=idx===hits.length-1;
 $('title').textContent=r.ticket+'　'+roles[r.role];
 $('qid').textContent='数字组 '+r.group+'　题号 '+r.id+'　筛选内 '+(idx+1)+' / '+hits.length;
 const tags=[modules[r.module],sources[r.source],histories[r.history],r.person?'虚构人物 '+r.person:'',r.cell?'版本 '+r.cell:''];
 $('tags').replaceChildren(...tags.filter(Boolean).map((v,i)=>make('span',v,'tag '+(i>2?'gray':''))));
 $('models').replaceChildren(...keys.map(k=>reply(r,k)));
 const facts=r.correct?['检查题答案 '+r.correct]:['达线率较高 '+r.leader,'均值较高 '+r.mean_leader,'方差较高 '+r.variance_leader];
 $('evidence').replaceChildren(make('small',r.correct?'核对':'方案比较'),...facts.map(v=>make('b',v)));
 related(r);
 $('qtitle').textContent=keys.some(k=>r[k].dispatch==='已发送')?'题面原文':'计划题面';
 $('system').textContent='系统消息　'+r.system;
 const prompt=$('prompt');prompt.replaceChildren();
 for(const line of r.prompt.split('\n')){
   prompt.append(line.startsWith('方案')?make('span',line):document.createTextNode(line),make('br'));
 }
 try{history.replaceState(null,'','#'+r.ticket)}catch(e){}
}
for(const id of [...selectors,'state','search']) $(id).addEventListener('input',()=>refresh());
$('reset').onclick=()=>{reset();refresh()};
$('prev').onclick=()=>go(hits[idx-1].ticket);
$('next').onclick=()=>go(hits[idx+1].ticket);
$('back').onclick=()=>{idx=(Math.floor(idx/size)-1)*size;draw()};
$('forward').onclick=()=>{idx=(Math.floor(idx/size)+1)*size;draw()};
window.addEventListener('hashchange',()=>{const key=location.hash.slice(1);if(byTicket.has(key))go(key)});
refresh(location.hash.slice(1));
</script>
</body></html>
"""


def build(base=BASE, out=OUT, ds_only=False):
    rows, stats = load(base, out, ds_only=ds_only)
    models = {k: MODELS[k] for k in stats}
    payload = json.dumps(dict(rows=rows, stats=stats, models=models, modules=MODULE, roles=ROLE,
                              sources=SOURCE, histories=HISTORY), ensure_ascii=False,
                         allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    if ds_only:
        choices = '<option value="valid">有效</option><option value="missing">缺失</option>'
        banner = ('<div style="margin:14px 0 5px;border-left:4px solid #b05414;'
                  'padding:12px;background:#fff1df;color:#73360a">' + notice(stats) + '</div>')
    else:
        choices = ('<option value="diff">有效且不同</option><option value="same">有效且相同</option>'
                   '<option value="missing">至少一方缺失</option>')
        banner = ""
    page = (PAGE.replace("__SCOPE__", "DeepSeek Flash 单模型描述" if ds_only else "两家模型使用相同问题")
            .replace("__LIST__", "DeepSeek Flash" if ds_only else "左 DS　右 Qwen")
            .replace("__CHOICES__", choices).replace("__NOTE__", banner).replace("__DATA__", payload))
    (out / "questions.html").write_text(page, encoding="utf-8", newline="\n")
    with (out / "questions.csv").open("w", encoding="utf-8-sig", newline="") as f:
        records = csv_rows(rows, models)
        first = next(records)
        writer = csv.DictWriter(f, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(records)
    markdown(out / "qa", rows, stats, models)
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ds-only", action="store_true", help="仅生成 DeepSeek 描述分析，须有传输状态表")
    print("已导出题数", build(ds_only=parser.parse_args().ds_only))
