"""One fixed run. 'check' is offline, 'collect' requires an authorized credential."""
import argparse
import hashlib
import json
import os
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
API = "https://api.deepseek.com"
MODEL = "deepseek-flash"
MAXIMUM = 393216
BUDGET = 30_000_000  # micro-CNY
HOLD = 2 * 1536 + 8 * MAXIMUM
ARMS = ("off", "low", "high")
CORE = ("05", "08", "18", "19")
QUESTIONS_SHA = "87a068d6ce07c68f7374d141517f297199365893e7b87823f2f2ca2c81be56a7"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def append(path, record):
    with path.open("ab") as f:
        f.write(encode(record) + b"\n")
        f.flush()
        os.fsync(f.fileno())


def payload(arm, q):
    assert arm in ARMS
    body = dict(model=MODEL, thinking={"type": "disabled" if arm == "off" else "enabled"},
                top_p=1, stream=True, stream_options={"include_usage": True},
                max_tokens=MAXIMUM,
                messages=[dict(role="system", content=q["system"]), dict(role="user", content=q["prompt"])])
    if arm != "off":
        body["reasoning_effort"] = arm
    data = encode(body)
    assert len(data) < 1280 and data.isascii()
    return data


def schedule():
    data = (HERE / "questions.jsonl").read_bytes()
    assert digest(data) == QUESTIONS_SHA
    questions = [json.loads(line) for line in data.splitlines()]
    plan = {arm: [(q["id"], payload(arm, q)) for q in questions
                  if arm != "high" or q["offer"] in CORE] for arm in ARMS}
    assert [len(dict(p)) for p in plan.values()] == [64, 64, 32]
    assert plan["high"][-1][0].startswith("W19-")
    return plan


def local_secret(prompt):
    value = os.environ.get("DEEPSEEK_API_KEY", "")
    if not value and os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                value = winreg.QueryValueEx(reg, "DEEPSEEK_API_KEY")[0]
        except OSError:
            pass
    if not value and prompt:
        import tkinter as tk
        window = tk.Tk()
        window.title("CogSci 2027 · 本次 DeepSeek 实验")
        window.resizable(False, False)
        window.attributes("-topmost", True)
        box = tk.Frame(window, padx=28, pady=22)
        box.pack()
        tk.Label(box, text="请输入本次实验使用的 DeepSeek API Key",
                 font=("Microsoft YaHei UI", 13, "bold")).pack(anchor="w")
        tk.Label(box, text="仅在本机进程内使用，只发给 https://api.deepseek.com\n"
                 "最多 160 次，费用上限 30 元。不会把密钥保存到文件或 GitHub。\n"
                 "输入后点击「开始实验」。取消或 15 分钟内未输入将退出。",
                 justify="left", pady=12).pack(anchor="w")
        entry = tk.Entry(box, width=52, show="*", exportselection=False, font=("Consolas", 12))
        entry.pack(fill="x", ipady=5)
        notice = tk.Label(box, text="", fg="#a33020")
        notice.pack(anchor="w")

        def submit(event=None):
            nonlocal value
            candidate = entry.get().strip()
            if not re.fullmatch(r"sk-[A-Za-z0-9_-]{12,}", candidate):
                notice.configure(text="请检查密钥格式，应以 sk- 开头。")
                return
            value = candidate
            entry.delete(0, tk.END)
            window.destroy()

        tk.Button(box, text=" 开始实验 ", command=submit).pack(side="right")
        tk.Button(box, text=" 取消 ", command=window.destroy).pack(side="right", padx=10)
        window.bind("<Return>", submit)
        window.bind("<Escape>", lambda e: window.destroy())
        window.after(900000, window.destroy)
        window.update_idletasks()
        x = (window.winfo_screenwidth() - window.winfo_width()) // 2
        y = (window.winfo_screenheight() - window.winfo_height()) // 2
        window.geometry(f"+{x}+{y}")
        window.attributes("-topmost", False)
        entry.focus_set()
        print("Local masked entry ready.", flush=True)
        window.mainloop()
    value = value.strip()
    if not re.fullmatch(r"sk-[A-Za-z0-9_-]{12,}", value):
        raise SystemExit("No usable credential. No requests sent.")
    return value


def connect(secret, data=None):
    path = "/models" if data is None else "/chat/completions"
    headers = {"Authorization": "Bearer " + secret, "Content-Type": "application/json",
               "Accept": "application/json" if data is None else "text/event-stream"}
    req = urllib.request.Request(API + path, data=data, headers=headers)
    return urllib.request.build_opener(NoRedirect).open(req, timeout=90 if data is None else 3600)


def consume(stream, rec):
    rec.update(answer="", finish=None, done=False, model=None)
    for line in stream:
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            rec["done"] = True
            break
        packet = json.loads(data)
        if "error" in packet:
            raise ValueError("API stream error")
        if packet.get("id"):
            rec["response_hash"] = digest(packet["id"].encode())
        if packet.get("model"):
            rec["model"] = packet["model"]
        for part in packet.get("choices") or []:
            rec["answer"] += (part.get("delta") or {}).get("content") or ""
            if part.get("finish_reason"):
                rec["finish"] = part["finish_reason"]
        usage = packet.get("usage")
        if usage:
            rec.update(prompt_tokens=usage.get("prompt_tokens"),
                       completion_tokens=usage.get("completion_tokens"),
                       cache_hit_tokens=usage.get("prompt_cache_hit_tokens"),
                       reasoning_tokens=(usage.get("completion_tokens_details") or {}).get("reasoning_tokens"))
    inp, out = rec.get("prompt_tokens"), rec.get("completion_tokens")
    if not (rec["done"] and rec["model"] == MODEL and rec["finish"] and
            type(inp) is int and 0 < inp <= 1536 and type(out) is int and 0 <= out <= MAXIMUM):
        raise ValueError("Incomplete or unexpected stream")
    rec["peak_micro_cny"] = 2 * inp + 8 * out


def call(secret, data):
    start = time.monotonic()
    rec = dict(start_utc=now(), answer="", finish=None)
    try:
        with connect(secret, data) as stream:
            rec["http"] = stream.status
            consume(stream, rec)
        if secret.encode() in encode(rec) or re.search(rb"sk-[a-zA-Z0-9_-]{12,}", encode(rec)):
            rec = {}
            raise ValueError("Redacted")
    except Exception as exc:
        if secret.encode() in encode(rec) or re.search(rb"sk-[a-zA-Z0-9_-]{12,}", encode(rec)):
            rec = {"answer": ""}
        rec.update(error=type(exc).__name__, http=getattr(exc, "code", rec.get("http")),
                   finish=None, reserved_micro_cny=HOLD)
    rec.update(end_utc=now(), elapsed_ms=round((time.monotonic() - start) * 1000))
    return rec


def run(plan, secret, dest, send=call):
    dest.mkdir(exist_ok=False)
    append(dest / "start.json", dict(start_utc=now(), model=MODEL, api=API, budget_micro_cny=BUDGET,
                                    hold_micro_cny=HOLD, max_tokens=MAXIMUM, questions_sha256=QUESTIONS_SHA))
    spent = count = 0
    reason = "complete"
    with ThreadPoolExecutor(max_workers=8) as pool:
        for arm, requests in plan.items():
            pending = {}
            index = 0
            while pending or index < len(requests):
                while (reason == "complete" and index < len(requests) and len(pending) < 8 and
                       spent + HOLD * (1 + len(pending)) <= BUDGET):
                    item, data = requests[index]
                    meta = dict(arm=arm, id=item, payload_sha256=digest(data))
                    append(dest / "reservations.jsonl", dict(**meta, utc=now(), hold_micro_cny=HOLD))
                    pending[pool.submit(send, secret, data)] = meta
                    index += 1
                if not pending:
                    if reason == "complete":
                        reason = "budget"
                    break
                done, _ = wait(pending, return_when=FIRST_COMPLETED)
                for future in done:
                    record = future.result()
                    append(dest / "answers.jsonl", dict(**pending.pop(future), **record))
                    spent += record.get("peak_micro_cny", HOLD)
                    count += 1
                    if record.get("error"):
                        reason = "stop_after_error"
                    assert spent + HOLD * len(pending) <= BUDGET
                    if count % 8 == 0 or reason != "complete":
                        print(arm, count, "archived. Upper CNY including unresolved requests",
                              (spent + HOLD * len(pending)) / 1e6, flush=True)
            if reason != "complete":
                break
    append(dest / "end.json", dict(end_utc=now(), count=count, stop=reason, upper_micro_cny=spent))
    print(count, reason, "conservative total CNY", spent / 1e6, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "collect"])
    parser.add_argument("--prompt", action="store_true")
    args = parser.parse_args()
    plan = schedule()
    print("Planned requests", {a: len(p) for a, p in plan.items()}, flush=True)
    if args.action == "check":
        return
    if RAW.exists():
        raise SystemExit("Existing reservation or run. No retries.")
    secret = local_secret(args.prompt)
    try:
        with connect(secret) as response:
            aliases = [m["id"] for m in json.load(response)["data"]]
    except Exception as exc:
        raise SystemExit(f"Model preflight failed ({type(exc).__name__}, HTTP {getattr(exc, 'code', '-')}).") from None
    if MODEL not in aliases:
        raise SystemExit("Required model unavailable. Stopping.")
    run(plan, secret, RAW)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Validation required")
    main()
