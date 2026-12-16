"""Create a portable offline review of W&D human aggregates and final replies.

Run python -B view.py PATH.html. Inputs are read relative to this file.
"""
import argparse
import csv
import json
import sys
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
COMMON = ("05", "08", "18", "19")
ALL = COMMON + ("06", "07", "17", "20")
ARMS = {"off": "关闭思考", "low": "低强度", "high": "高强度"}
FRAMES = {"gain": "保留", "loss": "损失"}
TASKS = {"self": "自己选哪项", "predict": "预测多少人会冒险"}
ORDERS = {"sure": "确定在前", "gamble": "冒险在前"}

STYLE = """
:root{--ink:#142f36;--teal:#006c65;--soft:#e1f1eb;--amber:#9b500b;--muted:#50676c;--line:#d5dfdd;--bg:#f3f6f4}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:var(--bg);font:15px/1.6 "Segoe UI","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
h1,h2,h3,h4,p{margin:0}a{color:inherit;text-decoration:none}b,strong{font-weight:650}
.wrap{width:min(1240px,94%);margin:auto}
header{color:white;background:#123c40;padding:32px 0}
header .wrap,.split{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
header p{color:#d8ebe8;margin-top:6px}h1{font-size:clamp(24px,3.9vw,38px);font-weight:650;letter-spacing:.03em}
.eyebrow{font:bold 12px/1.5 "Segoe UI",sans-serif;letter-spacing:.13em;color:#96dbca}
.status{padding:12px 18px;border:1px solid #508580;border-radius:9px;max-width:380px}
.status b{display:block;font-size:18px;color:#bdeedf}.status small{color:white}
small,.note{font-size:13px;color:var(--muted)}
nav{position:sticky;top:0;z-index:5;border-bottom:1px solid var(--line);background:white}
nav .wrap{display:flex;gap:8px;overflow:auto;align-items:center;white-space:nowrap;padding:10px 0}
nav a,button{font:inherit;border-radius:6px;border:1px solid var(--line);padding:4px 10px;background:white;color:var(--ink);cursor:pointer}
nav a:hover,button:hover,summary:hover{background:var(--soft)}
nav a:last-of-type{background:var(--teal);color:white;border-color:var(--teal)}
button{margin-left:auto}button[hidden]{display:none}
:focus-visible{outline:3px solid #288b9b;outline-offset:2px}
.intro{margin:22px 0 12px}.intro p{margin-top:5px}
article,#summary{scroll-margin-top:80px}
article{margin:22px 0 32px}h2{font-size:21px}h3{font-size:18px}
.offer-title{margin-bottom:10px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.offer-title p{margin-left:auto;color:var(--muted);font-size:14px}
.number{color:white;background:var(--ink);padding:2px 11px;border-radius:7px;font-weight:700}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.frame,.panel{min-width:0;background:white;border:1px solid var(--line);border-radius:12px;overflow:hidden}
.frame{--tone:var(--teal);--tint:var(--soft)}.loss{--tone:var(--amber);--tint:#fcf0dd}
.frame-top{padding:14px 16px 12px;background:var(--tint)}
.frame-top .split{gap:6px}
.frame-top h3,.pct{color:var(--tone)}
.pct{font-weight:700;font-size:21px;margin-left:5px}
.bar{height:6px;border-radius:4px;background:#ffffffb0;margin:8px 0}
.bar i{display:block;background:var(--tone);height:100%;border-radius:4px}
.frame-top .note{color:var(--ink)}
.grid{display:grid;grid-template-columns:1.1fr repeat(3,minmax(0,1fr));align-items:center;gap:6px}
.grid>*:not(:first-child){text-align:center}
.grid.two{grid-template-columns:1.1fr repeat(2,minmax(0,1fr))}
.grid.head{padding:10px 12px 3px;color:var(--muted);font-size:13px}
h4{padding:6px 12px;background:#f5f8f7;border-top:1px solid var(--line);font-size:14px}
details+details{border-top:1px solid #edf1ef}
summary{padding:10px 12px;cursor:pointer;list-style:none;font-size:14px;line-height:1.4}
summary::-webkit-details-marker{display:none}
summary>span:first-child:before{content:"＋";color:var(--teal);font-weight:bold;margin-right:3px}
details[open] summary>span:first-child:before{content:"−"}
details[open] summary{background:#eff6f3}
.missing{color:#64777b;font-size:13px}.invalid{color:#a43822;font-size:13px}
.tag{font-weight:650}.risk{color:var(--teal)}
.original{padding:15px;background:#fcfdfd;border-top:1px solid var(--line)}
code,pre{font:13px/1.6 Consolas,monospace;overflow-wrap:anywhere;white-space:pre-wrap}
pre{background:#edf3f1;border-radius:6px;padding:8px 10px;margin:4px 0 12px}
.reply{border-top:1px dashed var(--line);padding:8px 0;overflow-wrap:anywhere}
.reply pre{background:#f4f2e9;margin-bottom:4px}
.panel{margin:14px 0 18px;padding:18px}.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:right;font-size:14px;margin:12px 0}
th,td{padding:9px 11px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-size:13px;background:#f3f8f6;font-weight:600}
th:first-child,td:first-child{text-align:left}
tr:last-child td{border-bottom:0}
footer{padding:20px 0 42px;color:var(--muted);font-size:13px}
footer a{text-decoration:underline}
@media(max-width:970px){.pair{grid-template-columns:1fr}.offer-title p{margin-left:0;width:100%}.grid{gap:3px}}
@media(max-width:520px){.wrap{width:95%}header{padding:20px 0}header .wrap{gap:10px}
nav .wrap{gap:5px}nav a,button{padding:4px 8px}
.intro p{font-size:14px}.offer-title{gap:6px}h2{font-size:18px}h3{font-size:16px}
.frame-top{padding:10px}.grid.head,summary{padding:9px 6px;font-size:13px}
.grid{grid-template-columns:1.3fr repeat(3,minmax(0,1fr))}
.tag,.missing,.invalid{font-size:12px}.panel{padding:12px}.pct{font-size:18px}}
@media print{nav,button{display:none}header{background:white;color:var(--ink);padding:10px 0}
header p,.eyebrow,.status b,.status small{color:var(--ink)}.wrap{width:100%}
.pair{grid-template-columns:1fr 1fr}.frame,.panel,details{break-inside:avoid}
.scroll{overflow:visible}th,td{padding:3px;font-size:10px}body{background:white}}
"""


def text(value):
    return escape(str(value))


def read_jsonl(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines() if s.strip()]


def planned(offer):
    return tuple(ARMS) if offer in COMMON else ("off", "low")


def indexed(rows, names):
    result = {tuple(r[k] for k in names): r for r in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate key in {names}")
    return result


def reply(row, question, parser, empty):
    if row is None:
        status = "未发送" if empty else "暂无记录"
        return f'<span class="missing">{status}</span>', status
    value = parser(row, question)
    if value is None:
        status = "截断" if row["finish"] == "length" else "不可判"
        short = f'<span class="invalid">{status}</span>'
    elif question["task"] == "self":
        letter = str(row["answer"]).strip()
        status = "冒险" if value == 100 else "确定"
        css = "risk" if value == 100 else ""
        short = f'<strong class="tag {css}">{text(letter)} · {status}</strong>'
    else:
        status = f"预测冒险率 {value:g}%"
        short = f'<strong class="tag">{value:g}%</strong>'
    answer = row.get("answer")
    raw = (f'<pre lang="en">{text(answer)}</pre>' if answer not in (None, "")
           else '<p class="note">没有最终文字</p>')
    info = (f'{status}{raw}<small>结束状态 {text(row["finish"])}　'
            f'输出 {text(row.get("completion_tokens") or 0)} tokens　'
            f'其中推理 {text(row.get("reasoning_tokens") if row.get("reasoning_tokens") is not None else "未记录")}</small>')
    return short, info


def question_html(q, answers, parser):
    short, full = [], []
    for arm in planned(q["offer"]):
        label, body = reply(answers.get((arm, q["id"])), q, parser, not answers)
        short.append(label)
        full.append(f'<div class="reply"><b>{ARMS[arm]}</b>　{body}</div>')
    two = " two" if len(short) == 2 else ""
    return (
        f'<details><summary class="grid{two}"><span>{ORDERS[q["first"]]}</span>{"".join(short)}</summary>'
        f'<div class="original"><small>题号　{text(q["id"])}</small>'
        f'<p>系统消息</p><pre lang="en">{text(q["system"])}</pre>'
        f'<p>英文问题全文</p><pre lang="en">{text(q["prompt"])}</pre>'
        f'<p>最终回答原文</p>{"".join(full)}</div></details>'
    )


def frame_html(offer, frame, qmap, hmap, answers, parser):
    human = hmap[offer, frame]
    q = qmap[offer, frame, "self", "sure"]
    amount, pct = q["amount"], q["percent"]
    if (amount, pct) != (int(human["amount"]), int(human["percent"])):
        raise ValueError("Offer does not match human data")
    sure = amount * pct // 100
    action = f"保留 {sure} 点" if frame == "gain" else f"只损失 {amount - sure} 点"
    rate = float(human["people_pct"])
    arms = planned(offer)
    two = " two" if len(arms) == 2 else ""
    parts = [
        f'<section class="frame {frame}"><div class="frame-top">'
        f'<div class="split"><h3>{FRAMES[frame]}框架 · {q["sure"]} {action}</h3>'
        f'<div>人类冒险率 <span class="pct">{rate:.2f}%</span></div></div>'
        f'<div class="bar" aria-hidden="true"><i style="width:{rate:.6f}%"></i></div>'
        f'<p class="note">{int(human["n_people"])} 人等权　合并 {int(human["risk"])}/{int(human["valid"])} 次冒险'
        f'　1 秒 {int(human["one_risk"])}/{int(human["one_valid"])}'
        f'　3 秒 {int(human["three_risk"])}/{int(human["three_valid"])}</p></div>'
    ]
    heads = "".join(f"<b>{ARMS[a]}</b>" for a in arms)
    for task, heading in TASKS.items():
        parts.append(f'<h4>{heading}</h4><div class="grid head{two}"><span>选项顺序</span>{heads}</div>')
        for first in ORDERS:
            parts.append(question_html(qmap[offer, frame, task, first], answers, parser))
    return "".join(parts) + "</section>"


def offer_html(offer, qmap, hmap, answers, parser):
    q = qmap[offer, "gain", "self", "sure"]
    amount, pct = q["amount"], q["percent"]
    gamble = "A" if q["sure"] == "B" else "B"
    frames = "".join(frame_html(offer, f, qmap, hmap, answers, parser) for f in FRAMES)
    return (
        f'<article id="w{offer}"><div class="offer-title"><span class="number">{offer}</span>'
        f'<h2>{amount} 点 · {pct}% 机会不损失</h2>'
        f'<p>{q["sure"]} 为确定项　{gamble} 为冒险项，有 {100-pct}% 机会损失全部 {amount} 点</p>'
        f'</div><div class="pair">{frames}</div></article>'
    )


def summary_html(offers, rows, questions, humans, score):
    arms = planned(offers[-1])
    heading = "三档共同的 4 组" if offers == COMMON else "关闭思考和低强度的 8 组"
    fields = (
        ("self_n", "自选有效"), ("self_risk", "自选冒险率"), ("self_f", "自选框架差"),
        ("switch", "换框架改选"), ("order_switch", "换序改选"), ("pred_n", "预测有效"),
        ("pred_risk", "平均预测"), ("pred_f", "预测框架差"), ("mae", "平均绝对误差"),
        ("rmse", "均方根误差"), ("f_error", "框架差误差"),
    )
    heads = "".join(f"<th>{name}</th>" for _, name in fields)
    table = []
    for arm in arms:
        data = score(rows, questions, humans, offers, arm)
        cells = []
        for key, _ in fields:
            value = data[key]
            if value is None or not rows:
                display = "—"
            elif key.endswith("_n"):
                display = f"{value}/{len(offers)*4}"
            elif key in ("self_risk", "pred_risk", "switch", "order_switch"):
                display = f"{value:.1f}%"
            elif key in ("self_f", "pred_f"):
                display = f"{value:+.2f}"
            else:
                display = f"{value:.2f}"
            cells.append(f"<td>{display}</td>")
        table.append(f'<tr><td>{ARMS[arm]}</td>{"".join(cells)}</tr>')
    return (
        f'<section class="panel"><h3>{heading}</h3>'
        f'<p class="note">报价 {"、".join(offers)}　人类框架差 {data["human_f"]:+.2f} 个百分点</p>'
        f'<div class="scroll" tabindex="0"><table><thead><tr><th>思考配置</th>{heads}</tr></thead>'
        f'<tbody>{"".join(table)}</tbody></table></div>'
        f'<p class="note">人类数据参考值　每题固定预测 50% 的平均绝对误差为 {data["base50"]:.2f} 个百分点。'
        f'每题使用本组人类总均值时为 {data["base_mean"]:.2f} 个百分点，后者使用了本组实测数据。</p></section>'
    )


def observations(rows, questions, humans, score):
    if len(rows) != 160:
        return ""
    parts = {a: score(rows, questions, humans, COMMON, a) for a in ARMS}
    low, high = parts["low"], parts["high"]
    if any(x["mae"] is None or x["switch"] is None for x in (low, high)):
        return ""
    cells = [(o, score(rows, questions, humans, (o,), "high")) for o in COMMON]
    match = sum(x["human_f"] * x["pred_f"] > 0 for _, x in cells)
    body = "".join(
        f'<tr><td><a href="#w{o}">W{o} ↓</a></td><td>{x["human_f"]:+.2f}</td>'
        f'<td>{x["pred_f"]:+.2f}</td><td>{x["self_f"]:+.2f}</td>'
        f'<td>{x["switch"]:.0f}%</td></tr>' for o, x in cells)
    bounds = parts["off"]["mae_bounds"]
    return f"""<section class="panel"><h2>三档共同 4 组 · 低思考到高思考</h2>
<p>预测人类冒险率的平均绝对误差从 <b>{low['mae']:.2f}</b> 到 <b>{high['mae']:.2f}</b> 个百分点。
自选时只换措辞就改选的次数从 <b>{low['switch']*8/100:.0f}/8</b> 到 <b>{high['switch']*8/100:.0f}/8</b>。
非思考有 {16-parts['off']['pred_n']} 条预测格式无效，误差范围为 {bounds[0]:.2f}–{bounds[1]:.2f}。</p>
<p>高思考预测的总体框架差为 {high['pred_f']:+.2f} 个百分点，人类为 {high['human_f']:+.2f}。
逐组看，方向相同的有 {match}/4 组。表内各差值均为损失版减保留版，单位为百分点。</p>
<div class="scroll"><table><thead><tr><th>报价</th><th>人类框架差</th><th>高思考预测差</th>
<th>高思考自选差</th><th>高思考换框架改选率</th></tr></thead><tbody>{body}</tbody></table></div>
<p class="note">逐组方向是事后复核。27 人同题框架差有抽样波动，两种顺序也不能视作两位独立参与者。仅作小样本观察。</p></section>"""


def render():
    from score import parse, score

    questions = read_jsonl(HERE / "questions.jsonl")
    with (HERE / "human.csv").open(encoding="utf-8-sig", newline="") as stream:
        humans = list(csv.DictReader(stream))
    path = HERE / "raw" / "answers.jsonl"
    rows = read_jsonl(path) if path.exists() else []
    answers = indexed(rows, ("arm", "id"))
    qmap = indexed(questions, ("offer", "frame", "task", "first"))
    hmap = indexed(humans, ("offer", "frame"))
    expected = {(arm, q["id"]) for q in questions for arm in planned(q["offer"])}
    if len(expected) != 160 or len(qmap) != 64 or len(hmap) != 16 or answers.keys() - expected:
        raise ValueError("Input grid or response keys do not match the planned trial")
    if rows:
        status = f"已归档 {len(rows)} / {len(expected)} 条模型记录"
        sub = "记录数包含截断与不可判的回答。展开题目可查看最终原文。"
    else:
        status = "未发送 · 暂无模型数据"
        sub = "下方仅展示计划题面和人类实测数据。"
    links = "".join(f'<a href="#w{o}">{o}</a>' for o in ALL)
    cards = "".join(offer_html(o, qmap, hmap, answers, parse) for o in ALL)
    summaries = "".join(summary_html(s, rows, questions, humans, score) for s in (COMMON, ALL))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>保留与损失 · 逐题查看模型自选和人类选择预测</title><style>{STYLE}</style></head>
<body><header id="top"><div class="wrap"><div>
<div class="eyebrow">W&amp;D　/　DEEPSEEK FLASH　·　英语预试</div>
<h1>保留与损失，逐题看选择</h1><p>同一报价，两种说法。分别查看模型会怎么选、它估计多少人会冒险。</p></div>
<div class="status"><b>{status}</b><small>{sub}</small></div></div></header>
<nav aria-label="跳转到报价"><div class="wrap"><b>报价</b>{links}<a href="#summary">汇总</a>
<button type="button" id="expand" hidden>展开所有原题</button></div></nav>
<main class="wrap"><section class="intro"><h2>如何读这 8 组报价</h2>
<p>初始 5,600 点，共 104 轮，按最终余额计酬，无最低要求。每次独立提问。换框架只改确定项的说法，换顺序只移动选项，字母含义不变。</p>
<p>点开“确定在前”或“冒险在前”可看英文原题和对应回答。前 4 组计划比较三档思考，后 4 组只比较关闭思考与低强度。</p>
<p class="note">人类冒险率先合并同一人有效的 1 秒和 3 秒选择，再按人等权。下方次数为冒险次数 / 有效次数，直接相除可能与等权百分比不同。人类任务有图形、限时和反馈，模型读的是文字版。</p>
</section>{observations(rows, questions, humans, score)}{cards}
<section id="summary"><div class="split"><h2>按相同报价比较</h2><a href="#top">回到页首 ↑</a></div>
<p class="note">两张表有 4 组重叠。框架差是损失版减保留版，正值表示损失版更常冒险。框架差和误差的单位均为百分点。</p>
{summaries}
<p class="note">有效数以计划调用为分母。自选与预测分别要求全部有效才报告对应指标，缺失显示为“—”。同一报价、框架下先平均两个顺序，再按报价等权。换框架改选和换序改选均统计自选时改选的配对比例。</p>
<p class="note">预测误差逐个报价和框架对照人类冒险率。框架差误差是预测与人类框架差之差的绝对值。预试只用于描述这些固定题目。</p></section>
</main><footer class="wrap">人类数据取自 Wyszynski 与 Diederich（2022）公开的 27 人样本。
<a href="https://doi.org/10.1371/journal.pone.0265822">论文</a> · <a href="https://osf.io/37myc/">公开数据</a>　
页面可离线使用，外部参考链接需要网络。</footer>
<script>
const button = document.getElementById('expand');
const details = Array.from(document.querySelectorAll('details'));
button.hidden = false;
function sync() {{
  button.textContent = details.every(d => d.open) ? '收起所有原题' : '展开所有原题';
}}
button.addEventListener('click', () => {{
  const open = !details.every(d => d.open);
  details.forEach(d => d.open = open);
  sync();
}});
details.forEach(d => d.addEventListener('toggle', sync));
</script></body></html>
"""


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("target", type=Path, help="Output HTML path")
    target = args.parse_args().target
    target.write_text(render(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
