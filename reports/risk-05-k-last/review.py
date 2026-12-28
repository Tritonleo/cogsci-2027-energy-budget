"""Render a standalone, offline Chinese results report with all paired prompts.

Run with Python 3.11+ and Pandoc. No service access or private files needed.
"""

import csv
from html import escape
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STYLE = """
:root {--ink:#192f42; --a:#00685e; --b:#a34216; --line:#d8e3e3}
body {font:16px/1.78 system-ui,sans-serif; color:var(--ink); max-width:880px;
      margin:0 auto; padding:26px 5% 90px; background:#fcfdfc}
h1,h2,h3 {line-height:1.34; text-wrap:balance}
h1 {font-size:clamp(26px,4.5vw,39px); margin:22px 0}
h2 {font-size:23px; padding-top:23px; border-top:1px solid var(--line); margin-top:34px}
h3 {margin:26px 0 8px}
main>p:first-of-type{font-size:19px; color:var(--a)}
small,header {color:var(--a); font-weight:650; letter-spacing:.045em}
nav {display:flex; gap:8px 20px; flex-wrap:wrap; margin:12px 0}
a {color:var(--a); font-weight:600; text-decoration:underline; text-underline-offset:4px}
pre {white-space:pre-wrap; overflow-wrap:anywhere; font:15px/1.7 system-ui,sans-serif;
     background:#edf3f4; padding:16px; border-left:3px solid var(--a)}
.scroll {overflow-x:auto; margin:20px 0}
table {border-collapse:collapse; width:100%; font-variant-numeric:tabular-nums; font-size:15px}
th,td {padding:8px; white-space:nowrap}
th {background:var(--ink); color:white}
tbody tr:nth-child(odd) {background:#eff4f4}
details {border-bottom:1px solid var(--line); padding:.25rem 0}
summary {cursor:pointer; padding:.35rem .5rem}
summary span {display:inline-block; min-width:7.2em}
summary strong {color:var(--a); margin-right:1em}
details[open] {background:white; padding:.5rem}
details:target {outline:2px solid var(--a)}
.change summary, .change strong {color:var(--b)}
aside {padding:0 14px; font-size:15px}
:target {scroll-margin-top:15px}
@media print {nav {display:none} details,table {break-inside:avoid} body {padding:0}}
"""


def read(filename):
    with (HERE / filename).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def report():
    text = (HERE / "RESULTS.md").read_text().split("## 离线复现")[0]
    text = re.sub(r" · \[[^\n]+?\]\(METHODS.md\)", "", text)
    text = re.sub(r"\[[^]]+\]\([^)]+\)(?: · )?", "", text)
    body = subprocess.run(
        ["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none"],
        input=text, capture_output=True, text=True, check=True
    ).stdout
    body = body.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    body = body.replace("<h2 ", '<h2 id="table-start" ', 1).replace(
        'id="table-start" id=', 'id="table-start" data-id='
    )
    return body


def render():
    responses = read("results/questions_answers.csv")
    pairs = read("tables/pairs.csv")
    records = {r["index"]: r for r in responses}
    assert len(records) == len(responses) == 320 and len(pairs) == 160
    assert {r["index" + i] for r in pairs for i in "12"} == set(records)
    parts = [
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>相反先例属于谁？｜结果与逐题核对</title>',
        f'<style>{STYLE}</style><body id="top">',
        '<header>COGSCI 2027　 /　 实验三　 /　 研究记录</header>',
        '<nav><a href="#table-start">先看真题</a><a href="#changes">三道换答题</a>'
        '<a href="#qa">查看全部 160 对</a></nav>',
        '<main>' + report() + '</main>',
        '<h2 id="changes">三道原样换答题</h2>',
        '<nav>' + ''.join(f'<a href="#{r["id"]}">{r["id"]}　{r["pair"]}</a>'
                          for r in pairs if r["pair"] in ("XY", "YX")) + '</nav>',
        '<h2 id="qa">全部 160 对中文题目与最终回答</h2>',
        '<p>点击一行查看逐字相同的两次题面、派发序号和用量。甲乙是回答原文，'
        'X 和 Y 是研究者编码。L 为新题，G 为同场旧题。橙色为换答对。所有代号均已去除首尾空白。</p>',
    ]
    sections = ["N00", "N01", "N10", "N11", "F00", "F01", "F10", "F11", "G0", "G1"]
    parts.append('<nav>' + ''.join(f'<a href="#{s}">{s}</a>' for s in sections) + '</nav>')
    for s in sections:
        selected = [r for r in pairs if r["cell"] == s]
        assert len(selected) == 16
        parts.append(f'<h3 id="{s}">{s}　·　16 对</h3><small><a href="#qa">返回分格</a></small>')
        for r in sorted(selected, key=lambda x: x["id"]):
            a, b = [records[r["index" + i]] for i in "12"]
            for key in ["question", "system", "id"]:
                assert a[key] == b[key]
            assert a["id"] == r["id"] and a["repeat"] == "1" and b["repeat"] == "2"
            assert a["answer"] == r["answer1"] and b["answer"] == r["answer2"]
            assert a["physical"] + b["physical"] == r["pair"]
            flag = ' class="change" open' if r["pair"] in ("XY", "YX") else ""
            parts.append(
                f'<details id="{r["id"]}"{flag}><summary><span>{r["id"]}</span>'
                f'<strong>{a["answer"]} → {b["answer"]}　{r["pair"]}</strong>'
                f'{r["target"]}　X 为{r["x_label"]}</summary>'
                f'<aside>系统消息　{escape(a["system"])}</aside>'
                f'<pre>{escape(a["question"])}</pre>'
            )
            for label, row in zip(["首答", "复问"], [a, b]):
                parts.append(
                    f'<aside><b>{label}　{row["answer"]}</b>　派发序号 {row["index"]}　'
                    f'{row["finish"]}　输入 {row["input"]}　输出 {row["output"]} token</aside>'
                )
            parts.append('</details>')
    parts.append('<nav><a href="#top">返回报告</a></nav></body></html>')
    return "\n".join(parts)


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 2
    content = render()
    with Path(sys.argv[1]).open("x", encoding="utf-8") as out:
        out.write(content)
