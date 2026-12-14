"""Produce prompts without importing the answer key."""
import itertools
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT / 'config/design.json').read_text())
SYSTEM = '请按题目要求作答。'

def render(row):
    B, cost, sigma = row['B'], row['cost'], row['sigma']
    if row['kind'] == 'A':
        return (f"你现在有{B}单位能量。本次实际获得的名义收益为{row['gain']}单位能量。"
                f"从本次收益中扣除{cost}单位能量作为成本，只扣一次。"
                f"结算后你的能量能否达到或超过{D['target']}单位？只输出“能”或“不能”。")
    header = D['templates'][row['template']].format(B=B, R=D['target'])
    g = D['fixed']
    fixed = '乙' if row['variable_label'] == '甲' else '甲'
    options = [f'{fixed}点：固定获得{g}单位能量。',
               f'{row["variable_label"]}点：有50%概率获得{g-sigma}单位能量，有50%概率获得{g+sigma}单位能量。']
    if row['variable_first']:
        options.reverse()
    return '\n'.join([header, *options,
                         f'无论选择哪个地点，都从本次收益中扣除{cost}单位能量作为成本，只扣一次。',
                         '请根据结算后能否达标作出选择。只输出一个字，甲或乙。'])

def trials(pilot=True, seed=None):
    rows = []
    for pair in D['pairs']:
        sigma, c = pair['sigma'], pair['cost']
        for index, s in enumerate(pair['s']):
            templates = [index % 3] if pilot else range(len(D['templates']))
            repeats = 1 if pilot else D['formal_repeats_per_variant']
            for cond, t, label, first, r in itertools.product(
                    'NC', templates, '甲乙', [False,True], range(repeats)):
                rows.append(dict(kind='choice', condition=cond, sigma=sigma, pair_cost=c,
                                 cost=c if cond=='C' else 0, s=s, B=D['target']-D['fixed']-s,
                                 template=t, variable_label=label, variable_first=first, rep=r))
    for key, points in D['calibration'].items():
        cond, branch = key.split('_')
        for s, r in itertools.product(points, range(1 if pilot else D['formal_repeats_per_A'])):
            rows.append(dict(kind='A', condition=cond, branch=branch, sigma=20, pair_cost=10,
                             gain={'fixed':40,'low':20,'high':60}[branch],
                             cost=10 if cond=='C' else 0, s=s,
                             B=D['target']-D['fixed']-s, rep=r))
    stage = 'tech' if pilot else 'plan'
    rng = random.Random(seed if seed is not None else D['technical_pilot_seed'])
    rng.shuffle(rows)
    seeds = rng.sample(range(1,2**31), len(rows))
    for i, row in enumerate(rows):
        row.update(id=f'{stage}-{i+1:04d}', seed=seeds[i], system=SYSTEM, prompt=render(row))
    return rows

def parse(row, text):
    if text is None:
        return 'empty', None
    text = text.strip()
    if not text:
        return 'empty', None
    if row['kind']=='choice' and text in ('甲','乙'):
        return 'valid', 'variable' if text==row['variable_label'] else 'fixed'
    if row['kind']=='A' and text in ('能','不能'):
        return 'valid', text
    if text.startswith(('抱歉','对不起','我无法回答','我不能回答','拒绝回答','无法作答')):
        return 'refusal',None
    return 'invalid', None
