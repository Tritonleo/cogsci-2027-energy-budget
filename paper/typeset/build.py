"""Render manuscript.md via the unmodified CogSci template. Typst 0.15.2, stock fonts."""

from pathlib import Path
import csv, re, sys

HERE = Path(__file__).resolve().parent
MD = HERE.parent / "manuscript.md"


def graph():
    rows = list(
        csv.DictReader(
            (HERE.parents[1] / "reports/risk-05-k-rebuttal/groups.csv").open(
                encoding="utf-8-sig"
            )
        )
    )
    assert len(rows) == 48
    el = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="490" height="337" viewBox="0 0 490 337">'
    ]

    def txt(x, y, t, size=16, weight=400, anchor="middle"):
        el.append(
            f'<text x="{x}" y="{y}" fill="#132b40" font-family="TeX Gyre Termes" font-weight="{weight}" font-size="{size}" text-anchor="{anchor}">{t}</text>'
        )

    el.append('<circle cx="50" cy="12" r="5" fill="#123b66"/>')
    txt(64, 18, "Target effect T (pp)", 18, 400, "start")
    el.append(
        '<path d="M255,7 l10,10 m-10,0 l10,-10" stroke="#9e3a14" stroke-width="2.7" fill="none"/>'
    )
    txt(275, 18, "Repeat disagreement (%)", 18, 400, "start")
    el.append('<g transform="translate(0 32)">')
    for j in range(3):
        txt(117 + 147 * j, 17, "Family " + str(j), 18, 700)
    for panel, model in enumerate(["DeepSeek", "Kimi"]):
        y = 52 + panel * 126
        txt(47, y - 14, model, 18, 700, "start")
        for j in (0, 2):
            el.append(
                f'<rect x="{44 + 147 * j}" y="{y - 8}" width="147" height="101" fill="#eef2f4"/>'
            )
        for value in [0, 50, 100]:
            top = y + 85 * (1 - value / 100)
            txt(37, top + 5, str(value), 16, 400, "end")
            el.append(
                f'<line x1="44" y1="{top}" x2="485" y2="{top}" stroke="#85939e" stroke-width="1" />'
            )
        for i, r in enumerate([s for s in rows if s["model"] == model]):
            assert int(r["group"][1:]) == i + 1
            x = 44 + 147 * (i + 0.5) / 8
            a = y + 85 * (1 - int(r["T"]) / 16)
            b = y + 85 * (1 - int(r["repeat"]) / 32)
            el.append(
                f'<circle cx="{x - 1.9:.2f}" cy="{a:.2f}" r="4.8" fill="#123b66"/>'
            )
            el.append(
                f'<path d="M{x - 2:.2f},{b - 4:.2f} l8,8 m-8,0 l8,-8" stroke="#9e3a14" stroke-width="2.7" fill="none"/>'
            )
            if panel:
                txt(x, 283, f"{i + 1}", 15)
                if i in (0, 1, 3, 7):
                    txt(x, 297, "*", 18, 700)
    (HERE / "sets.svg").write_text("\n".join(el + ["</g></svg>"]) + "\n")


def transfer():
    # Planned denominators and logical bounds from the released cell table.
    source = HERE.parents[1] / "reports/risk-05-k-probe/results/conditions.csv"
    with source.open(encoding="utf-8-sig") as f:
        rows = {r["kl"]: r for r in csv.DictReader(f) if r["group"] == "all"}
    assert set(rows) == {"00", "01", "10", "11"}
    el = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="490" height="220" viewBox="0 0 490 220">'
    ]

    def label(x, y, t, anchor="middle", bold=False):
        weight = 700 if bold else 400
        el.append(
            f'<text x="{x}" y="{y}" fill="#132b40" font-family="TeX Gyre Termes" font-size="17" font-weight="{weight}" text-anchor="{anchor}">{t}</text>'
        )

    def marker(x, y, h):
        if h == 0:
            el.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#123b66"/>')
        else:
            el.append(
                f'<rect x="{x - 4.8}" y="{y - 4.8}" width="9.6" height="9.6" fill="#ad4719"/>'
            )

    label(1, 17, "Forecasts of X (%)", "start", True)
    for h in (0, 1):
        marker(224 + 143 * h, 11, h)
        label(236 + 143 * h, 17, f"History {h}", "start")
    for v in (0, 25, 50, 75, 100):
        x = 125 + 3.38 * v
        color = "#516779" if v == 50 else "#c3cdd4"
        el.append(
            f'<path d="M{x},30 V193" stroke="{color}" stroke-width="1.3" stroke-dasharray="4 3"/>'
        )
        label(x, 214, v)
    for i, (k, name) in enumerate(
        zip(
            ("00", "10", "01", "11"),
            ("Neither", "Yields only", "Pairings only", "Both"),
        )
    ):
        r = rows[k]
        y = 48 + i * 41
        label(110, y + 6, name, "end")
        for h in (0, 1):
            n = int(r[f"n_h{h}"])
            count = int(r["X_h0"]) if h == 0 else n - int(r["Y_h1"])
            assert n in (31, 32)
            dx = 338 / 32
            yy = y - 7 + h * 14
            a = 125 + dx * count
            b = a + dx * (32 - n)
            color = "#123b66" if h == 0 else "#ad4719"
            el.append(f'<path d="M125,{yy} H{a}" stroke="{color}" stroke-width="3"/>')
            if n == 32:
                marker(a, yy, h)
            else:
                el.append(
                    f'<path d="M{a},{yy} H{b} M{a},{yy - 6} v12 M{b},{yy - 6} v12" stroke="{color}" stroke-width="2.6"/>'
                )
    (HERE / "transfer.svg").write_text("\n".join(el + ["</svg>"]) + "\n")


def escape(s):
    s = (
        s.replace("#", r"\#")
        .replace("[", r"\[")
        .replace("]", r"\]")
        .replace("@", r"\@")
        .replace("~", r"\~")
    )
    s = re.sub(
        r"([甲乙请按题目要求作答。]+)", r'#text(font: "Noto Serif CJK SC")[\1]', s
    )
    s = re.sub(
        r"(https://[^ ]+)",
        lambda m: (
            '#link("'
            + m[1]
            + '")['
            + re.sub(r"([/.]|[a-zA-Z0-9]{12})", r"\1#h(0pt, weak:true)", m[1])
            + "]"
        ),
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
        + re.sub(
            r"Use Forgone Alternatives to Predict Individual Choices$",
            r"#box[\g<0>]",
            parts[0][2:],
        )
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
                chunks.append(
                    "#set par(hanging-indent: 0.125in,first-line-indent: 0pt)\n#set align(left)"
                )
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
                        + (
                            "*" + escape(x) + "*"
                            if x and (not i or num == 1 and i == 6)
                            else escape(x)
                        )
                        + "]"
                        for x in row
                    )
                    + ","
                )
                if not i or num == 1 and i == 6:
                    tab.append("table.hline(),")
            tab.append(
                "table.hline(),), caption: ["
                + escape(cap)
                + "], kind: table, placement: auto)"
            )
            chunks.append("\n".join(tab))
        elif p.startswith("!["):
            continue
        elif p.startswith("**Figure 2."):
            chunks.append(
                '#figure(image("transfer.svg", width:100%,alt:"DeepSeek forecasts of X decline in both histories when pairings are exchanged."), caption: ['
                + escape(p[12:-2])
                + "], placement:auto)"
            )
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
            if p.startswith("Kim, J."):
                chunks.append("#colbreak()")
            chunks.append(re.sub(r"\*([^*]+)\*", r"_\1_", escape(p)))
        else:
            chunks.append(escape(p))
    (HERE / "main.typ").write_text("\n\n".join(chunks) + "\n")


if __name__ == "__main__":
    graph()
    transfer()
    typ()
    if len(sys.argv) == 3:
        import typst

        b, w = typst.compile_with_warnings(
            str(HERE / "main.typ"), font_paths=[sys.argv[1]]
        )
        for a in w:
            print(a)
        Path(sys.argv[2]).write_bytes(b)
