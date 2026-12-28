"""Render manuscript.md via the unmodified CogSci template. Typst 0.15.2, stock fonts."""

from pathlib import Path
import csv, re, sys

HERE = Path(__file__).resolve().parent
MD = HERE.parent / "manuscript.md"


def graph():
    rows = list(
        csv.DictReader(
            (HERE.parents[1] / "reports/risk-05-k-rebuttal/groups.csv").open(encoding="utf-8-sig")
        )
    )
    assert len(rows) == 48
    el = ['<svg xmlns="http://www.w3.org/2000/svg" width="490" height="302" viewBox="0 0 490 302">']

    def txt(x, y, t, size=16, weight=400, anchor="middle"):
        el.append(
            f'<text x="{x}" y="{y}" fill="#132b40" font-family="TeX Gyre Termes" font-weight="{weight}" font-size="{size}" text-anchor="{anchor}">{t}</text>'
        )

    for j in range(3):
        txt(117 + 147 * j, 17, "Family " + str(j), 18, 700)
    for panel, model in enumerate(["DeepSeek", "Kimi"]):
        y = 52 + panel * 126
        txt(47, y - 9, model, 18, 700, "start")
        for j in (0, 2):
            el.append(f'<rect x="{44+147*j}" y="{y}" width="147" height="85" fill="#eef2f4"/>')
        for value in [0, 50, 100]:
            top = y + 85 * (1 - value / 100)
            txt(37, top + 5, str(value), 16, 400, "end")
            el.append(f'<line x1="44" y1="{top}" x2="485" y2="{top}" stroke="#85939e" stroke-width="1" />')
        for i, r in enumerate([s for s in rows if s["model"] == model]):
            assert int(r["group"][1:]) == i + 1
            x = 44 + 147 * (i + 0.5) / 8
            a = y + 85 * (1 - int(r["T"]) / 16)
            b = y + 85 * (1 - int(r["repeat"]) / 32)
            el.append(f'<circle cx="{x-1.9:.2f}" cy="{a:.2f}" r="4.8" fill="#123b66"/>')
            el.append(
                f'<path d="M{x-2:.2f},{b-4:.2f} l8,8 m-8,0 l8,-8" stroke="#9e3a14" stroke-width="2.7" fill="none"/>'
            )
            if panel:
                txt(x, 283, f"{i+1}", 15)
                if i in (0, 1, 3, 7):
                    txt(x, 297, "*", 18, 700)
    (HERE / "sets.svg").write_text("\n".join(el + ["</svg>"]) + "\n")


def escape(s):
    s = (
        s.replace("#", r"\#")
        .replace("[", r"\[")
        .replace("]", r"\]")
        .replace("@", r"\@")
        .replace("~", r"\~")
    )
    s = re.sub(r"([甲乙请按题目要求作答。]+)", r'#text(font: "Noto Serif CJK SC")[\1]', s)
    s = re.sub(
        r"(https://[^ ]+)",
        lambda m: '#link("'
        + m[1]
        + '")['
        + re.sub(r"([/.]|[a-zA-Z0-9]{12})", r"\1#h(0pt, weak:true)", m[1])
        + "]",
        s,
    )
    return s


def typ():
    parts = MD.read_text().strip().split("\n\n")
    assert parts[1] == "## Abstract" and len(parts[2].split()) <= 150
    chunks = [
        """#import "@preview/cogsci-conference:0.1.4": cogsci
#set document(date: none)
#show: cogsci.with(
  anonymize: true,
  title: ["""
        + re.sub(r"Preference Inference in Large Language Models$", r"#box[\g<0>]", parts[0][2:])
        + """],
  author-info: [],
  abstract: ["""
        + escape(parts[2])
        + """],
  keywords: """
        + str(tuple(parts[3].split("** ")[1].split(", "))).replace("'", '"')
        + """,
  hyphenate: true,
)"""
    ]
    refs = False
    for p in parts[4:]:
        if p.startswith("## "):
            refs = p == "## References"
            if refs:
                chunks.append("#pagebreak()")
            chunks.append("= " + p[3:])
            if refs:
                chunks.append("#set par(hanging-indent: 0.125in,first-line-indent: 0pt)\n#set align(left)")
        elif p.startswith("### "):
            chunks.append("== " + p[4:])
        elif p.startswith("**Table "):
            num = int(p[8])
            cap = p[11:-2]
        elif p.startswith("|"):
            rows = [s.split("|")[1:-1] for s in p.splitlines()]
            aligns = ["right" if a.endswith(":") else "left" for a in rows[1]]
            tab = [
                "#figure(table(columns: "
                + str(len(aligns))
                + ", align: ("
                + ", ".join(aligns)
                + "), inset: (x: 2.7pt, y: 2.2pt),",
                "table.hline(),",
            ]
            for i, row in enumerate(rows):
                if i == 1:
                    continue
                if (num == 1 and i == 6) or (num == 2 and i == 7):
                    tab.append("table.hline(),")
                tab.append(
                    ", ".join(
                        "["
                        + ("*" + escape(x) + "*" if x and (not i or num == 1 and i == 6) else escape(x))
                        + "]"
                        for x in row
                    )
                    + ","
                )
                if not i or num == 1 and i == 6:
                    tab.append("table.hline(),")
            tab.append("table.hline(),), caption: [" + escape(cap) + "], kind: table, placement: auto)")
            chunks.append("\n".join(tab))
        elif p.startswith("!["):
            continue
        elif p.startswith("**Figure "):
            chunks.append(
                '#figure(image("sets.svg", width:100%,alt:"Target effects and exact-repeat disagreements for each payoff set."), caption: ['
                + escape(p[12:-2])
                + "], placement:auto)"
            )
        elif p.startswith("$$"):
            e = p[2:-2]
            for name in ["Pine", "Plum", "Bamboo", "Orchid"]:
                e = e.replace(name, '"' + name + '"')
            e = (
                e.replace("   ", " quad ")
                .replace("L₁", "L_1")
                .replace("L₂", "L_2")
                .replace("⁴", "^4")
                .replace("³", "^3")
                .replace("²", "^2")
                .replace("ε", "epsilon")
                .replace("−", "-")
            )
            chunks.append("$ " + e + " $")
        elif p.startswith(">"):
            quote = "\n\n".join(escape(t.replace("> ", "")) for t in p.split("\n>\n"))
            chunks.append("#quote(block:true)[" + quote + "]")
        elif refs:
            if p.startswith("Karlsson, L."):
                chunks.append("#colbreak()")
            chunks.append(re.sub(r"\*([^*]+)\*", r"_\1_", escape(p)))
        else:
            chunks.append(escape(p))
    (HERE / "main.typ").write_text("\n\n".join(chunks) + "\n")


if __name__ == "__main__":
    graph()
    typ()
    if len(sys.argv) == 3:
        import typst

        b, w = typst.compile_with_warnings(str(HERE / "main.typ"), font_paths=[sys.argv[1]])
        for a in w:
            print(a)
        Path(sys.argv[2]).write_bytes(b)
