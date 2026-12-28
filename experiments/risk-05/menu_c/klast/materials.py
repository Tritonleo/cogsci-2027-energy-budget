"""Build the final study without reading response data."""

import json, csv
from itertools import product
from random import Random
from importlib.util import spec_from_file_location, module_from_spec
from payoffs import HERE, OLD, OUT, ANCHORS


def module(name, path):
    spec = spec_from_file_location(name, path)
    v = module_from_spec(spec)
    spec.loader.exec_module(v)
    return v


p = module("probe", HERE.parent / "kprobe/design.py")


def table(fn, data):
    with (OUT / fn).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def profile(n):
    rnd = Random(270711 + n)
    cfg = dict(
        code=dict(zip(rnd.sample(list("USQPDHVFTJWZ"), 12), p.CODE, strict=True)),
        order=rnd.sample(list(p.ROW), 6),
    )
    fmt = "ABCD"[n % 4]
    name = "小林" if (n // 4 + n % 2) % 2 == 0 else "小沈"
    other = "小沈" if name == "小林" else "小林"
    cfg.update(
        fmt=fmt,
        target=name,
        other=other,
        people=[name, other] if (n // 8 + n // 2) % 2 == 0 else [other, name],
    )
    r = Random(270650 + n)
    for _ in range(1000):
        cfg["left"] = r.sample(list(p.ROW), 3)
        if ("S" in cfg["left"]) == bool((n % 2 + n // 4 + n // 8) % 2):
            break
    return cfg


def combine(c, cfg, u, v):
    a, b = [p.prompt(c, cfg, 0, 0, j) for j in (0, 1)]
    rows = []
    for s, t in zip(a.splitlines(), b.splitlines(), strict=True):
        if s == t:
            rows.append(s)
            continue
        assert "都选了" in s
        parts = []
        for i, j in zip(s.split("，"), t.split("，"), strict=True):
            if i == j:
                parts.append(i)
                continue
            assert i[:2] == j[:2] and i[:2] in cfg["people"]
            parts.append((i, j)[u if i[:2] == cfg["target"] else v])
        rows.append("，".join(parts))
    return "\n".join(rows)


def build():
    bank = json.loads((OUT / "sets.json").read_text())
    assert len(bank) == 16
    old = {
        row["id"]: row["messages"]
        for row in map(json.loads, (OLD / "messages.jsonl").read_text().splitlines())
    }
    rows = []
    pred = []
    layout = []
    for n, (g, a) in enumerate(zip(bank, ANCHORS, strict=True)):
        group = f"L{n + 1:02}"
        cfg = profile(n)
        assert a["group"] == g["source"]
        layout.append(dict(group=group, **cfg))
        for dist, u, v in product(["N", "F"], (0, 1), (0, 1)):
            c = g["near"] if dist == "N" else dict(g["near"], F=g["far_F"])
            m = combine(c, cfg, u, v)
            key = f"{group}-{dist}{u}{v}"
            row = dict(
                id=key,
                group=group,
                arm=dist,
                cell=f"{u}{v}",
                x_label=p.FORM[cfg["fmt"]][0],
            )
            rows.append(dict(**row, system=p.SYSTEM, question=m))
            pred.append(
                dict(
                    **row,
                    order="X",
                    target="XY"[u],
                    anyone="XY"[u or v],
                    nearest="XY"[u if dist == "N" else 0],
                    other="XY"[v if dist == "N" else 0],
                )
            )
        for h in (0, 1):
            fmt = cfg["fmt"]
            hist = f"{h}{(n // 4 + n // 8 + n % 2) % 2}"
            key = f"{a['group']}-{hist}{fmt}"
            sys, user = old[key]
            assert sys["content"] == p.SYSTEM and user["role"] == "user"
            rows.append(
                dict(
                    id=key,
                    group=a["group"],
                    arm="G",
                    cell=hist,
                    x_label=p.FORM[fmt][0],
                    system=p.SYSTEM,
                    question=user["content"],
                )
            )
    assert len(rows) == len({r["question"] for r in rows}) == 160
    (OUT / "questions.jsonl").write_text(
        "".join(json.dumps(q, ensure_ascii=False) + "\n" for q in rows)
    )
    (OUT / "questions.md").write_text(
        "# 最后一批完整题面\n\n系统消息为“"
        + p.SYSTEM
        + "” 每个题面分两轮原样发出。题号不发送。\n\n"
        + "\n\n".join(
            "## " + q["id"] + "\n\n~~~text\n" + q["question"] + "\n~~~" for q in rows
        )
        + "\n"
    )
    (OUT / "layout.json").write_text(
        json.dumps(layout, ensure_ascii=False, indent=2) + "\n"
    )
    table("predictions.csv", pred)
    # Each 10-position block has all eight cells plus two anchors from ten distinct sets.
    plan = []
    for rep in (1, 2):
        rnd = Random(202612280500 + rep)
        perms = list(range(16))
        rnd.shuffle(perms)
        shifts = rnd.sample(range(16), 10)
        for b in range(16):
            block = [
                rows[perms[(b + off) % 16] * 10 + j]["id"]
                for j, off in enumerate(shifts)
            ]
            rnd.shuffle(block)
            for uid in block:
                plan.append(dict(index=len(plan) + 1, id=uid, repeat=rep, block=b + 1))
    assert (
        min(
            next(i for i, y in enumerate(plan[160:], 161) if y["id"] == x["id"])
            - x["index"]
            for x in plan[:160]
        )
        >= 10
    )
    table("schedule.csv", plan)
    print(len(rows), "prompts", len(plan), "positions")


if __name__ == "__main__":
    build()
