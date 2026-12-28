"""Build the Chinese reading guide separately from the anonymous manuscript."""

from pathlib import Path
import re
import sys
import typst

HERE = Path(__file__).resolve().parent
TEXT = (HERE.parent / "cognitive-contribution.md").read_text()
START = r"""
#set document(title: "谁的选择，什么证据？｜CogSci 2027 中文研究导读", date: none)
#let ink=rgb("#182d42")
#let ocean=rgb("#00645f")
#let sans="Noto Sans CJK SC"
#set page(paper:"a4", margin:(x:47pt,top:54pt,bottom:52pt),
  header: [
    #set text(font:sans,size:8.2pt,fill:ocean,weight:"bold")
    COGSCI 2027   /   研究导读 #h(1fr) WHOSE CHOICE WAS IT?    /    V5
    #v(3pt)
    #line(length:100%,stroke:.7pt+ocean)
  ],
  footer: [
    #line(length:100%,stroke:.5pt+rgb("#bccbd4"))
    #v(1pt)
    #set text(font:sans,fill:ink,size:8pt)
    认知科学   /   机器行为与社会推断 #h(1fr) 2026.12.28     #h(12pt) #context counter(page).display("01 / 01",both:true)
  ])
#set text(font:"Noto Serif CJK SC", lang:"zh",size:11pt,fill:ink)
#set par(justify:true, leading:.6em,spacing:.9em)
#show strong: set text(fill:ocean,weight:"bold")
#show link: it => text(fill:ocean,weight:"bold",it)
#let section(body)=block(above:17pt,below:12pt)[#text(font:sans, size:17pt,weight:"bold",fill:ink,body)]
#let prompt(body)=block(fill:rgb("#f1f5f7"),width:100%,inset:(x:10pt,y:7pt),stroke:(left:2pt+ocean),[
  #set text(size:10.2pt,font:sans)
  #set par(leading:5.25pt,spacing:7pt,justify:false)
  #body
])
#let matrix(widths, cells)=block(width:100%,[
  #set text(font:sans, size:11pt)
  #set par(leading:6.6pt,justify:false)
  #table(columns:widths,stroke:none,
    inset:(x:7pt,y:9pt),
    fill:(x,y)=>if y==0 {ink} else if calc.odd(y){rgb("#eff4f6")} else {rgb("#fafbfc")},
    ..cells
  )
])
"""


def inline(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"#strong[\1]", s)
    return re.sub(r"\[([^]]+)\]\((https://[^)]+)\)", r'#link("\2")[\1]', s)


def guide():
    code = [START, "#set text(size:11pt)\n#set par(leading:6pt,spacing:8pt)"]
    section = 0
    tables = iter(
        ["(40%,30%,30%)", "(21%,38%,41%)", "(17%,24%,20%,19%,20%)", "(22%,39%,39%)", "(28%,24%,24%,24%)"]
    )
    for part in re.split(r"(~~~text\n.*?\n~~~)", TEXT, flags=re.S):
        if part.startswith("~~~text"):
            body = (
                part[8:-4]
                .strip()
                .replace("\n\n", "@@")
                .replace("\n", " \\\n")
                .replace("@@", "\n\n")
            )
            code.append("#prompt[" + body + "]")
            continue
        for s in part.strip().split("\n\n"):
            s = s.strip()
            if not s:
                continue
            if s.startswith("# "):
                code.append('#text(font:sans,size:20pt,weight:"bold")[' + s[2:] + "]")
            elif s.startswith("## "):
                section += 1
                if section in (2, 4, 5, 7):
                    code.append("#pagebreak()")
                    code.append(
                        "#set text(size:12.5pt)\n#set par(leading:9pt,spacing:14pt)"
                    )
                if section in (5, 7):
                    code.append(
                        "#set text(size:11.7pt)\n#set par(leading:7pt,spacing:12pt)"
                    )
                code.append("#section[" + s[3:] + "]")
            elif s.startswith("|"):
                cells = []
                for i, row in enumerate(s.splitlines()):
                    if i == 1:
                        continue
                    for c in row.strip("|").split("|"):
                        cells.append(
                            (
                                '[#text(fill:white,weight:"bold")[' + c + "]]"
                                if i == 0
                                else "[" + inline(c) + "]"
                            )
                        )
                code.append(
                    "#matrix(" + next(tables) + ",(" + ",\n".join(cells) + ",))"
                )
            else:
                code.append(inline(s))
    return "\n\n".join(code)


if __name__ == "__main__":
    result, warnings = typst.compile_with_warnings(guide().encode())
    for warning in warnings:
        print(warning)
    Path(sys.argv[1]).write_bytes(result)
