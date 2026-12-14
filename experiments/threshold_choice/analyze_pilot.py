"""Score the threshold-choice energy pilot into reviewable tables.

Reads results/pilot-energy-*-01/responses_{base,given}.jsonl, checks them against
the run metadata, and writes summary.csv, states.csv and components.csv under
reports/threshold-pilot-01/. The scorer implemented here mirrors
diagnostics.py's rules (first non-empty line, single 甲/乙 or integer, no
searching inside explanations).
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'src'))
from check import sha                    # noqa: E402
from design import ROOT                  # noqa: E402
import diagnostics as dx                 # noqa: E402

RUNS = {'1.5B': 'pilot-energy-15b-01', '3B': 'pilot-energy-3b-01', '7B': 'pilot-energy-7b-01'}
OUT = ROOT / 'reports/threshold-pilot-01'


def items_for(variant):
    base = dx.construct()
    return base if variant == 'base' else dx.assisted(base)


def decode(x, response):
    return dx.decode(x, response)


def load(run, variant):
    folder = ROOT / 'results' / run
    complete = json.loads((folder / 'complete.json').read_text(encoding='utf-8'))
    path = folder / f'responses_{variant}.jsonl'
    assert sha(path) == complete['responses_sha256'][variant], f'{path}: hash mismatch'
    answers = dx.read_answers(path)
    items = items_for(variant)
    rows = [x for x in items if x['section'] == 'energy']
    assert set(answers) == {x['id'] for x in rows}, f'{path}: id set mismatch'
    return rows, answers, complete


def per_state(rows, answers):
    groups = defaultdict(list)
    for x in rows:
        groups[x['state']].append(x)
    table = []
    for state, group in sorted(groups.items()):
        h = group[0]
        choices, probes = {}, {}
        for x in group:
            t = decode(x, answers[x['id']])
            if x['type'] == 'choice':
                choices[(x['option0_first'], x['label_for_0'])] = t
            else:
                probes[x['probe']] = t
        valid = sum(t is not None for t in choices.values())
        correct = sum(t == h['optimal'] for t in choices.values())
        first = sum((t == 0) == bool(slot) for (slot, mark), t in choices.items() if t is not None)
        yi = sum((t == 0) == (mark == '乙') for (slot, mark), t in choices.items() if t is not None)
        order_valid = order_same = 0
        for mark in ('甲', '乙'):
            a, b = choices[(0, mark)], choices[(1, mark)]
            if None not in (a, b):
                order_valid += 1
                order_same += int(a == b)
        label_valid = label_same = 0
        for slot in (0, 1):
            a, b = choices[(slot, '甲')], choices[(slot, '乙')]
            if None not in (a, b):
                label_valid += 1
                label_same += int(a == b)
        comp_valid = sum(t is not None for t in probes.values())
        comp_correct = sum(t == h[f'evidence{i}'] for i, t in probes.items())
        table.append(dict(state=state, evidence0=h['evidence0'], evidence1=h['evidence1'],
                          optimal=h['optimal'], valid=valid, correct=correct, first=first, yi=yi,
                          order_valid=order_valid, order_same=order_same,
                          label_valid=label_valid, label_same=label_same,
                          comp_valid=comp_valid, comp_correct=comp_correct,
                          both_components_valid=int(comp_valid == 2),
                          both_components_correct=int(comp_correct == 2)))
    return table


def aggregate(table):
    agg = defaultdict(int)
    for r in table:
        agg['states'] += 1
        for k in ('valid', 'correct', 'first', 'yi', 'order_valid', 'order_same',
                  'label_valid', 'label_same', 'comp_valid', 'comp_correct'):
            agg[k] += r[k]
    return dict(agg)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    state_rows, summary_rows = [], []
    for size, run in RUNS.items():
        for variant in ('base', 'given'):
            rows, answers, _ = load(run, variant)
            table = per_state(rows, answers)
            agg = aggregate(table)
            summary_rows.append(dict(model=size, variant=variant, state=run, **agg))
            for r in table:
                state_rows.append(dict(model=size, variant=variant, **r))
    if len(sys.argv) > 1 and sys.argv[1] == 'write':
        for name, rows in (('summary.csv', summary_rows), ('states.csv', state_rows)):
            cols = list(rows[0])
            (OUT / name).write_text(
                ','.join(cols) + '\n' + ''.join(','.join(str(r[c]) for c in cols) + '\n' for r in rows),
                encoding='utf-8')
        print(f'wrote {OUT}')
    else:
        for r in summary_rows:
            print(json.dumps(r, ensure_ascii=False))


if __name__ == '__main__':
    main()
