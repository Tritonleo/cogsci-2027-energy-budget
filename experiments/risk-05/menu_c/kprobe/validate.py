"""Audit from the actual printed Chinese, without calling the generator."""

import csv
import json
import re
from collections import Counter
from itertools import permutations
from math import log
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "reports/risk-05-k-probe"


def read(name):
    with (OUT / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def audit():
    keys = {r["id"]: r for r in read("checks.csv")}
    pred = {r["id"]: r for r in read("predictions.csv")}
    raw = {
        q["id"]: q["question"]
        for q in map(json.loads, (OUT / "questions.jsonl").read_text().splitlines())
    }
    sched = read("schedule.csv")
    assert Counter(t["id"] for t in sched) == Counter(list(keys) + list(pred) * 2)
    assert len(raw) == 152 and len(pred) == 144 and len(keys) == 8
    assert all(
        "## " + k + "\n\n~~~text\n" + v + "\n~~~" in (OUT / "questions.md").read_text()
        for k, v in raw.items()
    )
    data = {}
    for uid, q in raw.items():
        c = {
            a: tuple(map(int, s.split("、")))
            for a, s in re.findall(r"(.)可得(\d+、\d+、\d+)份", q)
        }
        assert len(c) == 14
        people = {"小林": {}, "小沈": {}}
        for row in [r for r in q.splitlines() if "两人都选了" in r]:
            pick = re.search("两人都选了(.)。", row)[1]
            for who, i, j in re.findall(r"(小[林沈])可选(.)和(.)", row):
                assert pick in (i, j)
                people[who][pick] = i if j == pick else j
        assert all(len(m) == len(set(m.values())) == 6 for m in people.values())
        target = re.search("[由，](小[林沈])(?:自己|当时)", q)[1]
        other = next(person for person in people if person != target)
        m = people[target]
        if uid in keys:
            pos = "一二三四五六".index(re.search(r"第(.)次，" + target + "当时", q)[1])
            pick = list(m)[pos]
            assert c[keys[uid]["answer"]] == c[m[pick]] != c[people[other][pick]]
            continue
        x, y = sorted("甲乙", key=lambda a: -sum(c[a]))
        p = pred[uid]
        assert x == p["X_label"]

        def beats(i, j, c=c):
            return c[i] != c[j] and min(a - b for a, b in zip(c[i], c[j])) >= 0

        assert all(not beats(a, b) and not beats(b, a) for a, b in m.items())

        def direction(m, x=x, y=y, c=c, beats=beats):
            assert not any(
                beats(i, a) and beats(b, j)
                for a, b in m.items()
                for i, j in [(x, y), (y, x)]
            )
            edge = {(a, b) for a, b in permutations(c, 2) if beats(a, b)} | set(
                m.items()
            )
            while True:
                ext = {(a, d) for a, b in edge for u, d in edge if b == u}
                if ext <= edge:
                    break
                edge |= ext
            assert not any(a == b for a, b in edge)
            assert ((x, y) in edge) != ((y, x) in edge)
            return "X" if (x, y) in edge else "Y"

        assert (
            direction(m) == p["reference"]
            and direction(people[other]) == p["bystander"]
        )
        assert (
            "Y"
            if any(beats(b, x) and sum(c[a]) < sum(c[x]) for a, b in m.items())
            else "X"
        ) == p["local"]
        assert (
            "Y" if any(sum(c[b]) > sum(c[x]) > sum(c[a]) for a, b in m.items()) else "X"
        ) == p["threshold"]
        assert all(
            (x if p[col] == "X" else y) == p[col + "_label"]
            for col in ["reference", "local", "threshold", "near"]
        )
        for f, k in [(lambda t: t, "near"), (log, "near_log")]:

            def dist(i, j, c=c, f=f):
                return sum(abs(f(a) - f(b)) for a, b in zip(c[i], c[j]))

            def best(i, j, m=m, dist=dist):
                return min(dist(a, i) + dist(b, j) for a, b in m.items())

            assert ("X" if best(x, y) < best(y, x) else "Y") == p[k]
        data[uid] = (c, target, people[other], list(m), set(m.values()), m)
    for uid, (c, w, oth, chosen, rej, m) in data.items():
        if uid.endswith("R"):
            base = uid[:-1]
            assert raw[uid].rsplit("\n", 1)[0] == raw[base].rsplit("\n", 1)[0]
            assert data[base][1] != w and data[base][2] == m and data[base][-1] == oth
            assert pred[base]["reference"] != pred[uid]["reference"]
            continue
        for j in [-1, -2, -3, -4]:
            swap = list(uid)
            swap[j] = str(1 - int(swap[j]))
            z = data["".join(swap)]
            assert (z[1], z[3], z[4], set(z[2].values())) == (w, chosen, rej, rej)
            changes = [t - s for key in c for s, t in zip(c[key], z[0][key]) if s != t]
            assert sorted(changes) == ([-4, 4] if j == -4 else [])
            assert (
                sum(m[a] != z[5][a] for a in chosen) == {-1: 0, -2: 5, -3: 2, -4: 0}[j]
            )
            assert (
                sum(oth[a] != z[2][a] for a in chosen)
                == {-1: 5, -2: 0, -3: 2, -4: 0}[j]
            )
        p = pred[uid]
        assert (
            p["reference"] == "XY"[int(uid[-2])]
            and p["bystander"] == "XY"[int(uid[-1])]
        )
        assert p["local"] == "XY"[int(uid[-2]) ^ int(uid[-4])]
        assert p["near"] == p["near_log"] == "XY"[int(uid[-2]) ^ int(uid[-3])]
        assert p["threshold"] == ("Y" if uid[-4] == "1" else p["reference"])
        x, y = sorted("甲乙", key=lambda a: -sum(c[a]))
        # Check the remaining mirror cue on the rendered labels.
        mirror = any(
            all(i >= j for i, j in zip(c[y], c[a])) and sum(c[b]) > sum(c[x])
            for a, b in m.items()
        )
        assert ("Y" if mirror else "X") == p["reference"] == p["mirror"]
    assert [int(r["index"]) for r in sched] == list(range(1, 297))
    assert all(
        int(r["repeat"]) == (0 if r["id"] in keys else 1 + i // 148)
        for i, r in enumerate(sched)
    )
    for block in (sched[:148], sched[148:]):
        assert {r["id"] for r in block if r["id"] in pred} == set(pred)
    print(
        "Validated 128 core prompts, 16 name switches, 8 checks, both histories, rule directions, a residual cue and 296 positions from rendered text."
    )


if __name__ == "__main__":
    audit()
