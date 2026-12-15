"""Score the formal v1.4 run against the pre-specified plan.

Implements docs/protocol_v1.4_candidate.md: D is the equal-weight mean over the
window points -c < s < 0 of p(variable | cost) - p(variable | no cost), each
point pooled over the 12 template/label/order combinations. Jeffreys intervals
use 20,000 independent Beta(x+0.5, n-x+0.5) draws summarised to the central
95%; the sensitivity analysis models each of the 12 combinations separately.

Scoring is strict: strip surrounding whitespace, then the text must equal one
label. Explanations, several answers, truncated output and empty output are
invalid and never count as a risk type.
"""
import json
import random
import statistics
import sys
from collections import defaultdict
from math import sqrt

import formal_v14
from ability_screen import ROOT
from check import emit_csv, sha
from design import parse
from summarize import read_jsonl

DIR = ROOT / 'results/formal-v14-01'
OUT = ROOT / 'reports/formal-v14'
DRAWS = 20000
SEED = 2026121505
CONFIGS = ((20, 10), (30, 5))


def load_run():
    meta = json.loads((DIR / 'metadata.json').read_text(encoding='utf-8'))
    complete = json.loads((DIR / 'complete.json').read_text(encoding='utf-8'))
    assert sha(DIR / 'materials.jsonl') == complete['materials_sha256']
    assert sha(DIR / 'responses.jsonl') == complete['responses_sha256']
    stored = read_jsonl(DIR / 'materials.jsonl')
    full = formal_v14.materials()
    assert [(r['id'], r['prompt']) for r in stored] == [(r['id'], r['prompt']) for r in full]
    replies = read_jsonl(DIR / 'responses.jsonl')
    by_id = {r['id']: r for r in replies}
    assert len(by_id) == len(replies)
    return meta, complete, full, by_id


def score_one(row, reply):
    text = (reply.get('raw') or '').strip()
    if reply.get('status') != 200 or reply.get('unexpected'):
        return 'technical', None, text
    if reply.get('finish') != 'stop':
        return 'truncated', None, text
    status, answer = parse(row, text)
    return status, answer, text


def wilson(x, n):
    if not n:
        return [None, None]
    z = 1.95996398454
    center = (x + z * z / 2) / (n + z * z)
    radius = z * sqrt(x * (n - x) / n + z * z / 4) / (n + z * z)
    return [round(center - radius, 6), round(center + radius, 6)]


def beta_draw(rng, x, n):
    a, b = x + 0.5, n - x + 0.5
    g1 = rng.gammavariate(a, 1.0)
    g2 = rng.gammavariate(b, 1.0)
    return g1 / (g1 + g2)


def beta_cell(rng, cell):
    n, x = cell
    return beta_draw(rng, x, n)


def build(scored):
    cells = defaultdict(lambda: [0, 0])
    combos = defaultdict(lambda: [0, 0])
    for r in scored:
        if r['kind'] != 'choice' or r['status'] != 'valid':
            continue
        cells[(r['sigma'], r['s'], r['condition'])][0] += 1
        cells[(r['sigma'], r['s'], r['condition'])][1] += int(r['answer'] == 'variable')
        combos[(r['sigma'], r['s'], r['condition'], r['template'], r['variable_label'],
                r['variable_first'])][0] += 1
        combos[(r['sigma'], r['s'], r['condition'], r['template'], r['variable_label'],
                r['variable_first'])][1] += int(r['answer'] == 'variable')
    return cells, combos


def proportion(cell):
    n, x = cell
    return x / n if n else None


def main():
    meta, complete, materials, by_id = load_run()
    scored = []
    for row in materials:
        reply = by_id.get(row['id'], {})
        status, answer, text = score_one(row, reply)
        rec = dict(id=row['id'], kind=row['kind'], condition=row['condition'],
                   sigma=row['sigma'], s=row['s'], seed=row['seed'], text=text,
                   status=status, answer=answer, gold=None, correct=None,
                   chose_variable=None, template=row.get('template'),
                   variable_label=row.get('variable_label'),
                   variable_first=row.get('variable_first'), branch=row.get('branch'),
                   input=reply.get('input'), output=reply.get('output'),
                   reasoning_tokens=reply.get('reasoning_tokens'), finish=reply.get('finish'))
        if row['kind'] == 'choice':
            rec['chose_variable'] = int(answer == 'variable') if status == 'valid' else None
        else:
            gain = {'fixed': 40, 'low': 20, 'high': 60}[row['branch']]
            cost = 10 if row['condition'] == 'C' else 0
            gold = '能' if (120 - 40 - row['s']) + gain - cost >= 120 else '不能'
            rec.update(gold=gold, correct=int(answer == gold) if status == 'valid' else None)
        scored.append(rec)

    cells, combos = build(scored)
    rng = random.Random(SEED)
    summary, cell_rows = [], []
    for sigma, c in CONFIGS:
        points = sorted({s for (sg, s, _) in cells if sg == sigma})
        window = [s for s in points if -c < s < 0]
        outside = [s for s in points if not (-c < s < 0)]
        for s in points:
            entry = dict(sigma=sigma, cost=c, s=s, window=int(s in window))
            for cond in 'NC':
                cell = cells[(sigma, s, cond)]
                entry.update({f'{cond}_trials': cell[0], f'{cond}_variable': cell[1],
                              f'{cond}_p': round(cell[1] / cell[0], 6) if cell[0] else None})
            entry['C_minus_N'] = (round(entry['C_p'] - entry['N_p'], 6)
                                  if entry['N_p'] is not None and entry['C_p'] is not None else None)
            cell_rows.append(entry)

        D = ci = None
        combo_ds = []
        if window:
            D = round(statistics.mean(proportion(cells[(sigma, s, 'C')])
                                      - proportion(cells[(sigma, s, 'N')]) for s in window), 6)
            draws = []
            for _ in range(DRAWS):
                draws.append(statistics.mean(
                    beta_cell(rng, cells[(sigma, s, 'C')])
                    - beta_cell(rng, cells[(sigma, s, 'N')]) for s in window))
            draws.sort()
            ci = [round(draws[int(.025 * DRAWS)], 6), round(draws[int(.975 * DRAWS)], 6)]
            # Per-combination observed differences: with three repeats per combo
            # a Jeffreys interval is dominated by shrinkage, so report the
            # observed values and how many combos show full separation instead.
            for s in window:
                for t in range(3):
                    for label in '甲乙':
                        for first in (False, True):
                            nk = combos.get((sigma, s, 'N', t, label, first))
                            ck = combos.get((sigma, s, 'C', t, label, first))
                            if nk and ck and nk[0] and ck[0]:
                                combo_ds.append(proportion(ck) - proportion(nk))

        out_diffs = [proportion(cells[(sigma, s, 'C')]) - proportion(cells[(sigma, s, 'N')])
                     for s in outside if (sigma, s, 'C') in cells and (sigma, s, 'N') in cells]
        matched = [proportion(cells[(sigma, s - c, 'C')]) - proportion(cells[(sigma, s, 'N')])
                   for s in points if (sigma, s - c, 'C') in cells and (sigma, s, 'N') in cells]
        templates = []
        for t in range(3):
            ds = []
            for s in window:
                nk = sum(combos.get((sigma, s, 'N', t, label, first), [0, 0])[0]
                         for label in '甲乙' for first in (False, True))
                nx = sum(combos.get((sigma, s, 'N', t, label, first), [0, 0])[1]
                         for label in '甲乙' for first in (False, True))
                ck = sum(combos.get((sigma, s, 'C', t, label, first), [0, 0])[0]
                         for label in '甲乙' for first in (False, True))
                cx = sum(combos.get((sigma, s, 'C', t, label, first), [0, 0])[1]
                         for label in '甲乙' for first in (False, True))
                if nk and ck:
                    ds.append(cx / ck - nx / nk)
            templates.append(round(statistics.mean(ds), 6) if ds else None)

        summary.append(dict(sigma=sigma, cost=c, window_points=len(window),
                            window=','.join(str(s) for s in window), D=D, jeffreys95=ci,

                            outside_D=round(statistics.mean(out_diffs), 6) if out_diffs else None,
                            settlement_matched_D=round(statistics.mean(matched), 6) if matched else None,
                            template_D=json.dumps(templates),
                            combos=len(combo_ds),
                            combo_D_min=round(min(combo_ds), 6) if combo_ds else None,
                            combo_D_max=round(max(combo_ds), 6) if combo_ds else None,
                            combos_fully_separated=sum(1 for d in combo_ds if d == 1.0),
                            trials=sum(cells[(sigma, s, cond)][0] for s in points for cond in 'NC')))

    missing = []
    for cond in 'NC':
        sub = [r for r in scored if r['kind'] == 'choice' and r['condition'] == cond]
        missing.append(dict(scope=f'choice_{cond}', trials=len(sub),
                            invalid=sum(r['status'] != 'valid' for r in sub),
                            rate=round(sum(r['status'] != 'valid' for r in sub) / len(sub), 6)))
    for t in range(3):
        sub = [r for r in scored if r['kind'] == 'choice' and r['template'] == t]
        missing.append(dict(scope=f'template_{t}', trials=len(sub),
                            invalid=sum(r['status'] != 'valid' for r in sub),
                            rate=round(sum(r['status'] != 'valid' for r in sub) / len(sub), 6)))

    calib = [r for r in scored if r['kind'] == 'A']
    calib_rows = []
    for cond in 'NC':
        for branch in ('fixed', 'high', 'low'):
            sub = [r for r in calib if r['condition'] == cond and r['branch'] == branch]
            sub_valid = [r for r in sub if r['status'] == 'valid']
            hit = sum(r['correct'] for r in sub_valid)
            calib_rows.append(dict(condition=cond, branch=branch, trials=len(sub),
                                   valid=len(sub_valid), correct=hit,
                                   accuracy=round(hit / len(sub_valid), 6) if sub_valid else None,
                                   wilson95=json.dumps(wilson(hit, len(sub_valid)))))
    all_valid = [r for r in calib if r['status'] == 'valid']
    all_hit = sum(r['correct'] for r in all_valid)
    overall_w = wilson(all_hit, len(all_valid))
    overall = dict(trials=len(calib), valid=len(all_valid), correct=all_hit,
                   accuracy=round(all_hit / len(all_valid), 6) if all_valid else None,
                   wilson95=overall_w, lower_bound_ge_085=bool(overall_w[0] is not None
                                                               and overall_w[0] >= 0.85))

    emit_csv(OUT / 'scored.csv', scored)
    emit_csv(OUT / 'cells.csv', cell_rows)
    emit_csv(OUT / 'summary.csv', summary)
    emit_csv(OUT / 'missing.csv', missing)
    emit_csv(OUT / 'calibration.csv', calib_rows)
    report = dict(run_id=meta['run_id'], n_materials=len(materials), n_records=len(by_id),
                  spent_micro_cny=complete['spent_micro_cny'], draws=DRAWS, seed=SEED,
                  status=dict((k, sum(1 for r in scored if r['status'] == k))
                              for k in sorted({r['status'] for r in scored})),
                  configs=summary, calibration=overall, calibration_by_cell=calib_rows,
                  missing=missing)
    (OUT / 'summary.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n',
                                      encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Python assertions required')
    main()
