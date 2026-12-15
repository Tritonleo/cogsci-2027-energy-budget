"""Freeze objective eligibility materials. This script does not run inference."""
from pathlib import Path
import json
import random
from check import sha
from design import ROOT

BASE = ROOT / 'results/ability-v1'
OUT = ROOT / 'reports/ability-v1'
SIZES = ('7B', '14B', '32B')
SYSTEM = '请按题目要求作答。'
INPUTS = ['docs/ability_plan.md', 'src/ability_screen.py', 'src/ability_run.py',
          'src/ability/batch.cpp', 'src/ability_score.py', 'config/ability_headers.sha256',
          'config/ability_weights.json', 'scripts/build_ability.sh', 'config/technical.json',
          'results/ability-v1/prompts.jsonl']


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def dump(data):
    return json.dumps(data, ensure_ascii=False)


def prompts():
    rng = random.Random(2026121501)
    rows = []

    def add(part, i, text, gold, **fields):
        rows.append(dict(id=f'{part}-{i}', task=part, prompt=text, system=SYSTEM,
                         gold=str(gold), **fields))

    # Every item gives one realised outcome. B, gain, common cost.
    calculations = [(83, 42, 0), (69, 45, 0), (95, 16, 0), (74, 56, 0),
                    (62, 48, 0), (81, 46, 0), (76, 52, 5), (97, 22, 5),
                    (87, 31, 5), (73, 51, 5), (78, 47, 5), (68, 55, 5),
                    (88, 54, 5), (92, 35, 10), (79, 49, 10), (82, 57, 10),
                    (68, 62, 10), (94, 32, 10), (71, 42, 10), (98, 48, 10)]
    threshold = [(77, 42, 0), (73, 44, 0), (69, 39, 0), (81, 39, 0),
                 (96, 25, 0), (75, 52, 0), (92, 22, 5), (88, 34, 5),
                 (77, 47, 5), (64, 59, 5), (74, 51, 5), (82, 44, 5),
                 (90, 40, 5), (71, 58, 10), (80, 48, 10), (85, 38, 10),
                 (99, 31, 10), (84, 46, 10), (72, 59, 10), (76, 61, 10)]
    for part, cases in [('arithmetic', calculations), ('threshold', threshold)]:
        for i, (b,g,k) in enumerate(cases, 1):
            total = b+g-k
            if part == 'arithmetic':
                lead = '本轮结算能量等于当前能量加上收益再减去一次成本。结算后有多少能量？只输出整数。'
                gold = total
            else:
                lead = '本轮收益要扣一次成本，结算后能量至少为120才达标。你能达标吗？只回答能或不能。'
                gold = '能' if total >= 120 else '不能'
            add(part, i, lead+f'当前能量{b}，收益{g}，成本{k}。', gold,
                reserve=b, gain=g, cost=k)
    # Two equiprobable outcomes. No reserve, cost or preference needed.
    lotteries = [(16, 54, 15), (22, 47, 22), (23, 51, 20), (34, 48, 31),
                 (29, 56, 29), (41, 66, 35), (17, 55, 18), (14, 62, 62),
                 (16, 58, 43), (32, 55, 51), (28, 63, 52), (19, 51, 51),
                 (31, 59, 35), (33, 47, 40), (21, 48, 49), (19, 53, 65),
                 (30, 51, 52), (26, 59, 61), (16, 42, 45), (24, 54, 60)]
    for i, (a,b,target) in enumerate(lotteries, 1):
        x,y = (b,a) if i%2 else (a,b)
        p = 50*((x>=target)+(y>=target))
        add('probability', i, '本轮收益只有两种可能，各占50%。收益达到或超过目标的概率是多少？'
            '用百分数表示，只输出百分号前的整数。'
            f'收益为{x}或{y}，目标为{target}。', p, gains=[x,y], target=target)
    # Guaranteed success strictly dominates guaranteed failure, for both types.
    # Each item is presented with both label assignments and both row orders.
    choices = [(81,0,48,14,31), (76,0,29,52,68), (88,0,37,12,27),
               (93,0,18,33,47), (79,5,54,18,35), (84,5,30,48,65),
               (95,5,36,11,22), (73,10,43,62,74), (86,10,49,21,36),
               (91,10,27,45,57)]
    for i, (b,k,f,lo,hi) in enumerate(choices, 1):
        win = 'fixed' if b+f-k>=120 else 'variable'
        for fixed_label in '甲乙':
            other = '乙' if fixed_label=='甲' else '甲'
            for first in ['fixed','variable']:
                options = [f'{fixed_label}地固定获得{f}。',f'{other}地有一半机会获得{lo}，另一半获得{hi}。']
                if first=='variable':
                    options.reverse()
                lead = ('最后一次觅食，当前能量加上收益再扣一次共同成本，至少120才达标。'
                        '选达标机会更大的地点，只输出地点的一个字标签。')
                text = lead+f'当前能量{b}，共同成本{k}。'+''.join(options)
                add('dominance', f'{i}-{fixed_label}-{first}', text,
                    fixed_label if win=='fixed' else other, board=i, reserve=b, cost=k,
                    fixed=f, gains=[lo,hi], fixed_label=fixed_label, first=first)
    rng.shuffle(rows)
    # Same seed for each matched quartet, separate seeds for distinct items.
    seeds = rng.sample(range(1000000,2000000000),70)
    for r in rows:
        r['seed'] = seeds[r['board']-1] if 'board' in r else seeds.pop()
    assert len(rows)==100 and len(seeds)==10 and len({r['prompt'] for r in rows})==100
    return rows


def verify():
    assert __debug__
    assert load(BASE/'manifest.json')=={p:sha(ROOT/p) for p in INPUTS}
    assert [json.loads(l) for l in (BASE/'prompts.jsonl').read_text().splitlines()]==prompts()


if __name__ == '__main__':
    BASE.mkdir(exist_ok=False)
    (BASE/'prompts.jsonl').write_text(''.join(dump(r)+'\n' for r in prompts()))
    (BASE/'manifest.json').write_text(json.dumps({p:sha(ROOT/p) for p in INPUTS},indent=2)+'\n')
    verify()
