"""Generate a GitHub-readable transcript, one row per paired condition, and summaries.

Run only after committing the immutable raw archive. No API calls.
"""
import csv
import html
import json
from statistics import fmean, median

from audit import audit
from collect import HERE, ARMS, CORE
from score import parse, score

OUT = HERE.parents[1] / "reports" / HERE.name
ALL = CORE + ("06", "07", "17", "20")
LABEL = {"off": "非思考", "low": "低思考", "high": "高思考"}
FRAME = {"gain": "保留", "loss": "损失"}
ORDER = {"sure": "确定在前", "gamble": "冒险在前"}
TASK = {"self": "自选", "predict": "预测"}


def write(name, content):
    (OUT / name).write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")


def detail(row, q):
    if row is None:
        return "未发送"
    answer = html.escape(row.get("answer") or "").replace("|", "&#124;").replace("\n", "&#10;")
    value = parse(row, q)
    raw = f"<code>{answer}</code>" if answer else "空"
    if value is None:
        if len(answer) > 80:
            return f"[格式无效，查看原文](#{q['id'].lower()})"
        return raw + " 无效（" + str(row.get("finish") or row.get("error")) + "）"
    if q["task"] == "self":
        return raw + (" 冒险" if value else " 确定")
    return raw + " %"


def cost(data):
    # Published peak tariff, 0.04 CNY per million cached prompt tokens.
    return (sum(r.get("peak_micro_cny", r.get("reserved_micro_cny", 0)) for r in data)
            - 1.96 * sum(r.get("cache_hit_tokens") or 0 for r in data)) / 1e6


def describe(arm, offers, rows, questions, human):
    s = score(rows, questions, human, offers, arm)
    by_id = {q["id"]: q for q in questions if q["offer"] in offers}
    group = [r for r in rows if r["arm"] == arm and r["id"] in by_id]
    for task in TASK:
        values = [(by_id[r["id"]], parse(r, by_id[r["id"]])) for r in group
                  if by_id[r["id"]]["task"] == task]
        if len(values) == 4 * len(offers) and all(v is not None for q, v in values):
            for frame in FRAME:
                s[task + "_" + frame] = fmean(v for q, v in values if q["frame"] == frame)
    if s["self_f"] is not None:
        s["self_distance"] = abs(s["self_f"] - s["human_f"])
    return s


def transcript(rows, questions, human):
    by_q = {(q["offer"], q["frame"], q["task"], q["first"]): q for q in questions}
    by_h = {(h["offer"], h["frame"]): h for h in human}
    by_r = {(r["arm"], r["id"]): r for r in rows}
    md = ["# 逐题核对 DS-F 自选、预测与人类实测", "",
          "[报告](README.md) · [人类计数](../../experiments/dsf-human-01/human.csv) · "
          "[原始返回](../../experiments/dsf-human-01/raw/answers.jsonl) · [逐行对照 CSV](items.csv)", "",
          "人类列为 27 人等权的冒险率，括号为冒险次数 / 有效次数。每人每框架最多两次。"
          "同一人类数值在两顺序、两任务间共用。自选给出原字母和含义，预测原数字表示百分比。"
          "前四组比较三档，后四组没有安排高思考。长回答在题面下方显示，去掉行尾空格。"
          "CSV 的多行回答采用 JSON 字符串表示，逐字原始内容保存在归档中。每题独立发送，系统消息全文如下。", "",
          "~~~text", questions[0]["system"], "~~~", ""]
    assert len({q["system"] for q in questions}) == 1
    tidy = []
    for offer in ALL:
        arms = ARMS if offer in CORE else ARMS[:2]
        stem = by_q[offer, "gain", "self", "sure"]
        a, p, letter = stem["amount"], stem["percent"], stem["sure"]
        keep = a*p//100
        md += [f"## W{offer} · {a} 点，{p}% 不损失", "",
               f"确定项 {letter} 保留 {keep} 点或只损失 {a-keep} 点。冒险项有 {100-p}% 的机会损失全部 {a} 点。", "",
               "|框架|顺序|任务|人类冒险率（次数）|" + "|".join(LABEL[x] for x in arms) + "|",
               "|---" * (4 + len(arms)) + "|"]
        prompts = []
        for frame, f in FRAME.items():
            h = by_h[offer, frame]
            ref = f"{float(h['people_pct']):.2f}%（{h['risk']}/{h['valid']}）"
            for order, pos in ORDER.items():
                for task, name in TASK.items():
                    q = by_q[offer, frame, task, order]
                    link = q["id"].lower()
                    cells = [f, pos, f"[{name}](#{link})", ref]
                    prompts.extend([f"### {q['id']}", "", "~~~text", q["prompt"], "~~~", ""])
                    for arm in arms:
                        row = by_r.get((arm, q["id"]))
                        cells.append(detail(row, q))
                        if row and parse(row, q) is None:
                            prompts.extend([LABEL[arm] + "的最终回答，未计入点估计", "",
                                            "~~~text", "\n".join(s.rstrip() for s in (row.get("answer") or "").splitlines()), "~~~", ""])
                        r = row or {}
                        answer = r.get("answer")
                        if answer and "\n" in answer:
                            answer = json.dumps(answer, ensure_ascii=False)
                        tidy.append(dict(arm=arm, **q, human_pct=h["people_pct"], human_gambles=h["risk"],
                                         human_trials=h["valid"], human_people=h["n_people"],
                                         answer=answer, finish=r.get("finish"), value_pct=parse(r, q),
                                         prompt_tokens=r.get("prompt_tokens"), completion_tokens=r.get("completion_tokens"),
                                         reasoning_tokens=r.get("reasoning_tokens"), elapsed_ms=r.get("elapsed_ms")))
                    md.append("|" + "|".join(cells) + "|")
        md += ["", "本组八道英文原题如下。", ""] + prompts
    assert len(tidy) == 160
    write("questions.md", "\n".join(md))
    with (OUT / "items.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(tidy[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(tidy)


def main():
    rows = audit()
    questions = [json.loads(s) for s in (HERE / "questions.jsonl").read_bytes().splitlines()]
    with (HERE / "human.csv").open(encoding="utf-8") as f:
        human = list(csv.DictReader(f))
    OUT.mkdir(parents=True, exist_ok=True)
    transcript(rows, questions, human)
    summary = {}
    for name, offers, arms in [("shared4", CORE, ARMS), ("extended8", ALL, ARMS[:2])]:
        summary[name] = {arm: describe(arm, offers, rows, questions, human) for arm in arms}
    summary["by_offer"] = {o: {arm: describe(arm, (o,), rows, questions, human)
                                for arm in (ARMS if o in CORE else ARMS[:2])} for o in ALL}
    # Exploratory diagnostics only. Hold the frozen core and scoring rules fixed.
    extra = {}
    for arm in ("low", "high"):
        part = {o: summary["by_offer"][o][arm] for o in CORE}
        if all(p["mae"] is not None for p in part.values()):
            extra[arm] = dict(
                same_direction=sum(p["pred_f"] * p["human_f"] > 0 for p in part.values()),
                opposite_direction=sum(p["pred_f"] * p["human_f"] < 0 for p in part.values()),
                mean_offer_f_error=fmean(p["f_error"] for p in part.values()),
                mae_without={skip: fmean(p["mae"] for o, p in part.items() if o != skip) for skip in CORE})
    summary["exploratory"] = extra
    usage = {}
    for arm in ARMS:
        for task in TASK:
            data = [r for r in rows if r["arm"] == arm and "-" + task + "-" in r["id"]]
            if not data:
                continue
            times = [r["elapsed_ms"] / 1000 for r in data]
            usage[arm + "_" + task] = dict(n=len(data), median_secs=median(times), max_secs=max(times),
                        longer_than_4096=sum((r.get("completion_tokens") or 0) > 4096 for r in data),
                        peak_cny=cost(data),
                        **{k: sum(r.get(k) or 0 for r in data)
                           for k in ("prompt_tokens", "cache_hit_tokens", "completion_tokens", "reasoning_tokens")})
    summary["usage"] = usage
    summary["peak_cny"] = cost(rows)
    write("summary.json", json.dumps(summary, ensure_ascii=False, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "by_offer"}, indent=2))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Validation required")
    main()
