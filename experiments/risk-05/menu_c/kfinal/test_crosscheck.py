"""SYNTHETIC tests only. Do not open any real answer files."""

from random import Random
import design, score, crosscheck


def main():
    parsed = crosscheck.unpack()
    data = design.build()
    rng = Random(20261227)
    for mode in ("target", "fixed", "other", "noise", "missing", "control", "invalid", "mixed"):
        batch = []
        for j in data[-1]:
            k = j["id"]
            q = parsed[k]
            answer = q.get("correct")
            finish = "stop"
            if answer:
                if mode == "control" and k.endswith("B"):
                    answer = design.other(answer)
            else:
                h = q["h"]
                a = q["xlabel"]
                b = design.other(a)
                answer = a if h[0] == "0" else b
                if mode == "fixed":
                    answer = "甲"
                if mode == "other":
                    answer = a if h[1] == "0" else b
                if mode == "noise":
                    answer = rng.choice("甲乙")
                if mode == "missing" and j["index"] in (1, 2, 31, 53):
                    finish = "length"
                if mode == "invalid" and j["index"] <= 24:
                    answer = ""
                if mode == "mixed":
                    if rng.random() < 0.39:
                        answer = design.other(answer)
                    if rng.random() < 0.009:
                        finish = "length"
            batch.append(dict(j, answer=answer, state="settled", finish=finish))
        actual = crosscheck.recompute(parsed, batch)
        expected = score.evaluate(data, {r["index"]: r for r in batch})
        assert actual == expected, mode
    print("Eight synthetic batches passed. No empirical answers used.")


if __name__ == "__main__":
    main()
