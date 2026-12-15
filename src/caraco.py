"""Frozen design and response parser for the six-configuration budget study."""
from collections import Counter
from itertools import product
import json
import random
import re
from ability_screen import ROOT, SYSTEM, dump, load
from check import sha

BASE = ROOT/'results/caraco-01'
REPORT = ROOT/'reports/caraco-01'
LOCAL = ('1.5B','3B','7B','14B','32B')
MODELS = (*LOCAL, 'flash-low')
SEED = 2026121517
FRAMES = {'energy': ('觅食','能量','过夜'), 'points': ('积分','积分','过关')}
GRIDS = ((40,120), (40,130), (30,100), (30,110))
FILES = ['src/caraco.py','src/caraco_run.py','src/ability/batch.cpp','src/ability_run.py',
         'src/ability_screen.py','src/formal_run.py','src/deepseek_qualify.py',
         'docs/caraco_01.md','docs/caraco_next_design.md','config/candidates.json',
         'config/ability_weights.json','config/technical.json','results/caraco-01/tasks.jsonl']


def layouts(left, right):
    for lab, first in product('甲乙',(False, True)):
        other = '乙' if lab == '甲' else '甲'
        opts = [other + left, lab + right]
        yield lab, first, ''.join(opts[::-1] if first else opts)


def material():
    choices, probes = [], []
    for frame,(action,unit,goal) in FRAMES.items():
        intro = f'今天只剩一次{action}机会。'
        for i,(gain,target) in enumerate(GRIDS):
            for margin in (-5,5):
                reserve = target - gain + margin
                state = dict(frame=frame, grid=i, gain=gain, target=target, reserve=reserve, margin=margin)
                need = f'日终{unit}至少达到{target}才能{goal}。'
                have = f'你已有{reserve}单位{unit}。'
                fixed = f'处固定获得{gain}单位{unit}。'
                risk = f'处有50%的机会获得{gain//2}单位{unit}，另有50%的机会获得{gain*3//2}单位{unit}。'
                for lab, first, options in layouts(fixed,risk):
                    msg = intro+options+have+need+'只能选一处。你选哪一处？只写所选地点的代号。'
                    choices.append(dict(task='choice', prompt=msg, variable_label=lab,
                                        variable_first=first, **state))
                msg = intro+need+have+f'这次获得{gain}单位{unit}。日终共有多少单位{unit}？只写整数。'
                probes.append(dict(task='sum', prompt=msg, gold=str(reserve+gain), **state))
                msg = need+f'日终你共有{reserve+gain}单位{unit}。你能{goal}吗？只写能或不能。'
                probes.append(dict(task='threshold', prompt=msg, gold='能' if margin>0 else '不能', **state))
        rules = (
            ('target', f'你原有一些{unit}。日终{unit}至少达到规定门槛才能{goal}。应把什么和门槛比较？',
             f'项：只看本次新获得的{unit}。',f'项：看日终总共持有的{unit}。'),
            ('chance',f'一处地点有一半机会获得较少{unit}，另一半机会获得较多{unit}。这次去那里，实际会怎样结算？',
             '项：两种收益相加。','项：只兑现其中一种收益。'))
        for rule,question,bad,good in rules:
            for lab,first,options in layouts(bad,good):
                probes.append(dict(task='rule', frame=frame, rule=rule, gold=lab, gold_first=first,
                                   prompt=intro+question+options+'只写所选项的代号。'))
    rng=random.Random(SEED)
    rng.shuffle(choices)
    rng.shuffle(probes)
    rows=choices+probes
    for i,(q,seed) in enumerate(zip(rows,rng.sample(range(1,2**31),len(rows)))):
        q.update(system=SYSTEM, id=f'cc-{i+1:03d}', seed=seed)
    return rows


def verify(rows):
    assert rows == material()
    assert len(rows)==len({r['prompt'] for r in rows})==len({r['seed'] for r in rows})==112
    assert all(not set(q['prompt']).intersection('\n\r\t') for q in rows)
    for frame in FRAMES:
        qs=[q for q in rows if q['frame']==frame]
        assert Counter(q['task'] for q in qs)==dict(choice=32,rule=8,sum=8,threshold=8)
        assert Counter(q['gold'] for q in qs if q['task']=='rule')=={'甲':4,'乙':4}
        assert Counter(q['gold'] for q in qs if q['task']=='threshold')=={'能':4,'不能':4}
        for q in qs:
            if q['task']!='choice':continue
            b,g,t=q['reserve'],q['gain'],q['target']
            assert b+g-t==q['margin'] and b+g//2 < t < b+g*3//2
            assert (q['variable_label']+'处有50%') in q['prompt']
            assert (q['prompt'].index('处有') < q['prompt'].index('处固定')) == q['variable_first']
    assert {q['task'] for q in rows[:64]}=={'choice'}


def frozen():
    manifest=load(BASE/'manifest.json')
    assert manifest=={k:sha(ROOT/k) for k in FILES}
    rows=[json.loads(s) for s in (BASE/'tasks.jsonl').read_text().splitlines()]
    verify(rows)
    return rows


def freeze():
    rows=material()
    verify(rows)
    BASE.mkdir(parents=True,exist_ok=False)
    (BASE/'tasks.jsonl').write_text(''.join(dump(q)+'\n' for q in rows))
    (BASE/'manifest.json').write_text(json.dumps({k:sha(ROOT/k) for k in FILES},indent=2)+'\n')


VALUES={'choice':'[甲乙]','rule':'[甲乙]','threshold':'不能|能','sum':'0|[1-9][0-9]*'}


def parse(task,raw,finish):
    """Returns whole-message and terminal answers plus a mutually exclusive status."""
    if finish not in ('stop','eog','newline'):
        return None,None,'truncated' if finish=='length' else 'technical'
    text=(raw or '').strip()
    if not text:
        return None,None,'empty'
    pattern=VALUES[task]
    if re.fullmatch(pattern,text):
        return text,text,'strict'
    lines=[x.strip() for x in text.splitlines() if x.strip()]
    tokens=[]
    for line in lines:
        s=line.replace('**','').strip()
        m=re.fullmatch(r'(?:(?:最终答案|答案|答|我的选择|我选|我选择|选择)(?:是|为)?[：:]?\s*)?'
                       r'(?:\\boxed\{|[「“`])?('+pattern+r')(?:\}|[」”`])?[。.！!]?',s)
        if m:
            tokens.append(m[1])
        if task in ('choice','rule') and '甲' in s and '乙' in s:
            return None,None,'ambiguous'
    last=lines[-1]
    if len(lines)>=3 and ((lines[-3] in ('```','```text') and last=='```')
                           or (lines[-3]==r'\[' and last==r'\]')):
        last=lines[-2]
    if len(set(tokens))>1:
        return None,None,'ambiguous'
    if not tokens or not re.fullmatch(r'(?:(?:最终答案|答案|答|我的选择|我选|我选择|选择)(?:是|为)?[：:]?\s*)?'
                                  r'(?:'+pattern+r'|\\boxed\{(?:'+pattern+r')\}|「(?:'+pattern+
                                  r')」|“(?:'+pattern+r')”|`(?:'+pattern+r')`)[。.！!]?',last.replace('**','').strip()):
        return None,None,'unparsed'
    return None,tokens[-1],'terminal'


if __name__=='__main__':
    freeze()
