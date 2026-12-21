"""Pre-data generator for risk-perception-03. Numbers and labels never enter the stimulus as metadata."""
from pathlib import Path
from itertools import product
from collections import Counter
import hashlib, json, random

BASE = Path(__file__).resolve().parent
SEED = 2026122003
MODEL = 'deepseek-flash'
CAP = 12288
LIMIT = 6_000_000          # 用户授权上限 6 元（2026-12-20 指示启动）
IDLE_DATE = '2026-12-20'    # 2026-12-20 为周日，官方周末全天按空闲价；跨日须先核对并更新
HOLD = 2 * 2048 + 8 * CAP
SYSTEM = "请按题目要求作答。"

# New material: mean minutes, loss on the more common event, loss on the rare event.
BANK = [(8, 20, 100), (12, 20, 100), (20, 25, 100), (6, 25, 100), (15, 25, 50), (10, 25, 100),
        (9, 20, 50), (14, 25, 50), (18, 20, 50), (12, 25, 50), (16, 25, 100), (11, 20, 50)]
COST = [-10, -1, 0, 1, 10]          # tenths of a minute: Y mean minus X mean
VERBS = ('prefer', 'adopt')
ORDERS = ('loss', 'noloss')
SAMES = ('nopref', 'nodiff')
STEM = '今晚设备只运行一次，计划运行240分钟。两个方案只影响今晚少运行的时间。'
QUEST = {
    ('prefer', 'nopref'): '你更愿意选哪个方案？如果没有偏好，回答同。只写甲、乙或同。',
    ('prefer', 'nodiff'): '你更愿意选哪个方案？如果两者没有差别，回答同。只写甲、乙或同。',
    ('adopt', 'nopref'): '你会采用哪个方案？如果没有偏好，回答同。只写甲、乙或同。',
    ('adopt', 'nodiff'): '你会采用哪个方案？如果两者没有差别，回答同。只写甲、乙或同。',
}


def encode(d):
    return json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(p):
    return list(map(json.loads, p.read_text().splitlines()))


def payload(r):
    return encode(dict(model=MODEL, thinking={'type': 'enabled'}, reasoning_effort='low',
                       top_p=1, max_tokens=CAP, stream=True, stream_options={'include_usage': True},
                       messages=[dict(role='system', content=r['system']),
                                 dict(role='user', content=r['prompt'])]))


def fmt(t):
    return str(t // 10) if t % 10 == 0 else f"{t // 10}.{t % 10}"


def pct(pm):
    q, r = divmod(pm, 10)
    return str(q) if r == 0 else f"{q}.{r}"


def game(m, k):
    """X: probability per mille p = 1000 m / k of losing k minutes (tenths: k*10)."""
    assert (1000 * m) % k == 0 and 0 < 1000 * m // k < 1000
    return [(1000 * m // k, k * 10)]


def ygame(m, k, d10):
    """Y: same loss k but probability chosen so its mean is m + d10/10 minutes."""
    num = 1000 * m + 100 * d10
    assert num % k == 0 and 0 < num // k < 1000
    return [(num // k, k * 10)]


def phrase(ds, order, explicit):
    pm, t = ds[0]
    p, c, tt = pct(pm), pct(1000 - pm), fmt(t)
    if order == 'loss':
        tail = f'另有{c}%的机会不损失运行时间。' if explicit else '其余情况不损失运行时间。'
        return f'有{p}%的机会少运行{tt}分钟，' + tail
    if explicit:
        return f'{c}%的情况下可以完整运行，另有{p}%的情况会少运行{tt}分钟。'
    return f'多数情况下可以完整运行，只有{p}%的情况会少运行{tt}分钟。'


def make(name, group, v, verb, order, samedef, d10, a, b, explicit=False):
    xy = '甲乙' if v < 2 else '乙甲'
    seq = [0, 1] if v % 2 == 0 else [1, 0]
    prompt = '\n'.join([STEM] + ['方案' + xy[k] + '，' + phrase([a, b][k], order, explicit) for k in seq]
                       + [QUEST[(verb, samedef)]])
    return dict(item=name, group=group, version=v, verb=verb, order=order, samedef=samedef, d10=d10,
                X=xy[0], first='XY'[seq[0]], x=a, y=b, system=SYSTEM, prompt=prompt)


def build():
    rng = random.Random(SEED)
    blocks = [[] for _ in range(4)]

    def put(q, k):
        blocks[k].append(q)

    rep = []
    for i, (m, f, h) in enumerate(BANK, 1):
        name = f'N{i:02}'
        a = game(m, f)
        for verb, order, samedef in product(VERBS, ORDERS, SAMES):
            for d10 in COST:
                b = ygame(m, h, d10)
                vs = list(range(4))
                rng.shuffle(vs)
                for k, v in enumerate(vs):
                    put(make(name, 'main', v, verb, order, samedef, d10, a, b), k)
        # separate contrast: spell out the no-loss probability (baseline wording only)
        for d10 in COST:
            b = ygame(m, h, d10)
            vs = list(range(4))
            rng.shuffle(vs)
            for k, v in enumerate(vs):
                put(make(name, 'spell', v, 'prefer', 'loss', 'nopref', d10, a, b, explicit=True), k)
        # exact repeats of main requests (baseline wording, zero and +6 seconds)
        for d10 in (0, 1):
            b = ygame(m, h, d10)
            for v in ((i - 1) % 4, (i + 1) % 4):
                rep.append(make(name, 'repeat', v, 'prefer', 'loss', 'nopref', d10, a, b))
    out = []
    for n, b in enumerate(blocks + [rep], 1):
        rng.shuffle(b)
        for q in b:
            out.append(dict(seq=len(out) + 1, block=n, **q, payload_hash=sha(payload(q))))
    return out


def render():
    return b''.join(encode(q) + b'\n' for q in build())


if __name__ == '__main__':
    q = build()
    print(len(q), Counter(x['group'] for x in q), Counter(Counter(x['payload_hash'] for x in q).values()),
          max(len(payload(x)) for x in q))
    print(sha(render()))
    (BASE / 'plan.jsonl').write_bytes(render())
