"""Private, read-only stream inventory. No text, identifiers or paths are exported.

Arguments in order: four private directories for DeepSeek E1, Kimi E1,
DeepSeek E2 and DeepSeek E3. Uses the first non-empty reasoning delta,
the final answer near the end of the stream and the public answer table.
"""

import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

from audit import BASE, read


def inventory(directory, report):
    public = BASE / ("risk-05-k-" + report)
    public /= "tables" if report.startswith("final") else "results"
    data = read(public / "questions_answers.csv")
    rows = {int(r["index"]): r for r in data}
    assert len(rows) == len(data) == len(list(directory.glob("*.sse.gz")))
    totals = Counter()
    for i, row in rows.items():
        buf = gzip.decompress((directory / f"{i:04d}.sse.gz").read_bytes())
        first = re.search(rb'"reasoning_content"\s*:\s*"[^"]', buf)
        assert first
        left = buf.rfind(b"data:", 0, first.start())
        right = buf.find(b"\n", first.end())
        assert 0 <= left < right
        chunk = json.loads(buf[left + 5 : right])
        assert any(c["delta"].get("reasoning_content") for c in chunk["choices"])
        done = b"[DONE]" in buf[-4500:]
        text = ""
        for line in buf[-14000:].splitlines():
            if not line.startswith(b"data:") or b"[DONE]" in line:
                continue
            if not re.search(rb'"content"\s*:\s*"', line):
                continue
            for choice in json.loads(line[5:])["choices"]:
                text += choice["delta"].get("content") or ""
        assert text.strip() == row["answer"].strip()
        assert (done and row["finish"] == "stop" and text.strip() in ("甲", "乙")) or (
            not done and row["finish"] == "unknown" and not text
        )
        totals["ended" if done else "fragment"] += 1
    print(report, "with nonempty field", len(data), dict(totals), flush=True)


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 5
    for directory, name in zip(
        sys.argv[1:], ("final", "final-kimi", "probe", "last"), strict=True
    ):
        inventory(Path(directory), name)
