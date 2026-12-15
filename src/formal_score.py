"""Score and analyse formal-01 exactly as frozen in docs/formal_v1.4_plan.md.

Reads results/formal-v1.4/<run>/schedule.jsonl and responses.jsonl, re-parses every
answer from the schedule (never trusts stored verdicts), writes reports/formal-v1.4/.
No network access. Missing answers stay missing; invalid never becomes a risk type.
"""
import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from ability_screen import ROOT, load
from design import parse

RUN = sys.argv[1] if len(sys.argv) > 1 else 'formal-01'
SRC = ROOT / 'results/formal-v1.4' / RUN
OUT = ROOT / 'reports/formal-v1.4' / RUN
GRIDS = {20: (10, [-16, -12, -11, -9, -5, -1, 1, 4, 8]),
         30: (5, [-24, -16, -6, -4, -2, -1, 1, 4, 12])}
DRAWS = 20000
BOOT = 10000
RNG_SEED = 2026121505


def wilson(x, n, z=1.959963984540054):
    if n == 0:
        return (None, None)
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def rows_from(path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def main():
    qs = rows_from(SRC / 'schedule.jsonl')
    rs = {r['id']: r for r in rows_from(SRC / 'responses.jsonl')}
    assert len(qs) == 2256 and len(rs) <= len(qs)
    OUT.mkdir(parents=True, exist_ok=True)

    # Re-parse from frozen prompts; count verdicts.
    scored = []
    for q in qs:
        r = rs.get(q['id'])
        text = None if r is None else (r['answer'] if r['answer'] != '' else None)
        verdict, choice = parse(q, text)
        if r is None:
            verdict = 'missing'
        scored.append(dict(q, answer='' if text is None else text,
                           verdict=verdict, choice=choice))

    # ---- quality ----
    quality = Counter((r['kind'], r['condition'], r['verdict']) for r in scored)
    quality_rows = []
    for kind in ('choice', 'A'):
        for cond in 'NC':
            n = sum(v for (k, c, _), v in quality.items() if k == kind and c == cond)
            bad = sum(v for (k, c, ve), v in quality.items()
                      if k == kind and c == cond and ve != 'valid')
            quality_rows.append(dict(kind=kind, condition=cond, n=n, invalid_or_missing=bad,
                                     bad_rate=round(bad / n, 4) if n else None,
                                     over_10pct=bad / n > 0.10 if n else None))

    # ---- calibration A: per point accuracy + Wilson ----
    a_rows = []
    for cond in 'NC':
        for branch in ('fixed', 'low', 'high'):
            group = [r for r in scored if r['kind'] == 'A' and r['condition'] == cond
                     and r['branch'] == branch]
            by_s = defaultdict(list)
            for r in group:
                by_s[r['s']].append(r)
            for s, items in sorted(by_s.items()):
                correct = {'fixed': 40, 'low': 20, 'high': 60}[branch] - 40 - items[0]['cost']
                want = '能' if s <= correct else '不能'
                x = sum(r['choice'] == want for r in items)
                n = len(items)
                v = sum(r['verdict'] == 'valid' for r in items)
                lo, hi = wilson(x, n)
                a_rows.append(dict(condition=cond, branch=branch, s=s, n=n, valid=v,
                                   correct_answer=want, n_correct=x,
                                   acc_all=round(x / n, 4), wilson_lo=round(lo, 4),
                                   wilson_hi=round(hi, 4), lower_ge_085=lo >= 0.85))

    # ---- choice cells ----
    # cell = (sigma, s, cond); variant = (template, variable_label, variable_first)
    cells = defaultdict(list)
    for r in scored:
        if r['kind'] == 'choice':
            cells[r['sigma'], r['s'], r['condition']].append(r)
    cell_rows = []
    for (sigma, s, cond), items in sorted(cells.items()):
        n = len(items)
        v = [r for r in items if r['verdict'] == 'valid']
        x = sum(r['choice'] == 'variable' for r in v)
        variants = defaultdict(lambda: [0, 0])
        for r in v:
            key = (r['template'], r['variable_label'], r['variable_first'])
            variants[key][0] += r['choice'] == 'variable'
            variants[key][1] += 1
        # equal weight over the 12 variants; variants with no valid answer -> cell rate None
        rate = (sum(a / b for a, b in variants.values()) / len(variants)
                if len(variants) == 12 and all(b for a, b in variants.values()) else None)
        lo, hi = wilson(x, len(v)) if v else (None, None)
        cell_rows.append(dict(sigma=sigma, s=s, condition=cond, n=n, valid=len(v),
                              n_variable=x, pooled_rate=None if not v else round(x / len(v), 4),
                              equal_weight_rate=None if rate is None else round(rate, 4),
                              complete=(len(v) == n == 36),
                              wilson_lo=None if lo is None else round(lo, 4),
                              wilson_hi=None if hi is None else round(hi, 4)))
    complete = all(r['complete'] for r in cell_rows)

    # ---- main D and secondary contrasts ----
    def rate(sigma, s, cond):
        row = next(r for r in cell_rows if (r['sigma'], r['s'], r['condition']) == (sigma, s, cond))
        return row['equal_weight_rate']

    contrasts = []
    matches = []
    for sigma, (c, grid) in GRIDS.items():
        win = [s for s in grid if -c < s < 0]
        out = [s for s in grid if not (-c < s < 0)]
        diffs = {s: (None if rate(sigma, s, 'C') is None or rate(sigma, s, 'N') is None
                     else rate(sigma, s, 'C') - rate(sigma, s, 'N')) for s in grid}
        wvals = [diffs[s] for s in win if diffs[s] is not None]
        ovals = [diffs[s] for s in out if diffs[s] is not None]
        D = sum(wvals) / len(wvals) if len(wvals) == len(win) else None
        Dout = sum(ovals) / len(ovals) if len(ovals) == len(out) else None
        contrasts.append(dict(sigma=sigma, c=c, D_main=None if D is None else round(D, 4),
                              D_outside=None if Dout is None else round(Dout, 4),
                              inside_minus_outside=None if D is None or Dout is None
                              else round(D - Dout, 4),
                              window_points=','.join(map(str, win))))
        for s in grid:
            match = s + c if s + c in grid else None
            mr = rate(sigma, match, 'N') if match is not None else None
            cr = rate(sigma, s, 'C')
            matches.append(dict(sigma=sigma, c=c, settlement_match_s=s, matched_N_s=match,
                                  C_rate=None if cr is None else round(cr, 4),
                                  matched_N_rate=None if mr is None else round(mr, 4),
                                  match_diff=None if cr is None or mr is None else round(cr - mr, 4)))

    # ---- Jeffreys interval on D (requires complete balanced cells) ----
    jeffreys = {}
    if complete:
        rng = random.Random(RNG_SEED)
        for sigma, (c, grid) in GRIDS.items():
            win = [s for s in grid if -c < s < 0]
            draws = [0.0] * DRAWS
            for s in win:
                for cond, sign in (('C', 1), ('N', -1)):
                    items = cells[sigma, s, cond]
                    x = sum(r['choice'] == 'variable' for r in items)
                    n = len(items)
                    for i in range(DRAWS):
                        draws[i] += sign * rng.betavariate(x + 0.5, n - x + 0.5) / len(win)
            draws.sort()
            jeffreys[str(sigma)] = dict(lo=round(draws[int(0.025 * DRAWS)], 4),
                                        hi=round(draws[int(0.975 * DRAWS)], 4),
                                        median=round(draws[DRAWS // 2], 4))

    # ---- per-variant sensitivity: D per variant across window points ----
    variant_rows = []
    for sigma, (c, grid) in GRIDS.items():
        win = [s for s in grid if -c < s < 0]
        for t in range(3):
            for label in '甲乙':
                for first in (False, True):
                    ds = []
                    for s in win:
                        rates = {}
                        for cond in 'NC':
                            v = [r for r in cells[sigma, s, cond]
                                 if (r['template'], r['variable_label'], r['variable_first'])
                                 == (t, label, first) and r['verdict'] == 'valid']
                            rates[cond] = (sum(r['choice'] == 'variable' for r in v) / len(v)
                                           if v else None)
                        ds.append(None if None in rates.values() else rates['C'] - rates['N'])
                    variant_rows.append(dict(sigma=sigma, template=t, variable_label=label,
                                             variable_first=first,
                                             D=None if None in ds else round(sum(ds) / len(ds), 4)))

    # ---- grouped bootstrap: resample whole prompts, keep N/C and repeats paired ----
    boot = {}
    rng = random.Random(RNG_SEED + 1)
    for sigma, (c, grid) in GRIDS.items():
        win = [s for s in grid if -c < s < 0]
        # group = (s, template, label, first): contains both conditions x 3 repeats
        groups = defaultdict(list)
        for s in win:
            for cond in 'NC':
                for r in cells[sigma, s, cond]:
                    if r['verdict'] == 'valid':
                        groups[s, r['template'], r['variable_label'], r['variable_first']].append(
                            (s, cond, r['choice'] == 'variable'))
        keys = list(groups)
        vals = []
        if keys:
            for _ in range(BOOT):
                num = defaultdict(lambda: [0, 0])
                for k in (keys[rng.randrange(len(keys))] for _ in keys):
                    for s, cond, y in groups[k]:
                        num[s, cond][0] += y
                        num[s, cond][1] += 1
                ds = []
                for s in win:
                    if all(num[s, cond][1] for cond in 'NC'):
                        ds.append(num[s, 'C'][0] / num[s, 'C'][1] - num[s, 'N'][0] / num[s, 'N'][1])
                if len(ds) == len(win):
                    vals.append(sum(ds) / len(ds))
            vals.sort()
        if vals:
            boot[str(sigma)] = dict(lo=round(vals[int(0.025 * len(vals))], 4),
                                    hi=round(vals[int(0.975 * len(vals))], 4), n=len(vals))

    # ---- per template and repeat consistency ----
    template_rows = []
    for t in range(3):
        for cond in 'NC':
            v = [r for r in scored if r['kind'] == 'choice' and r['template'] == t
                 and r['condition'] == cond and r['verdict'] == 'valid']
            template_rows.append(dict(template=t, condition=cond, valid=len(v),
                                      variable_rate=round(sum(r['choice'] == 'variable' for r in v)
                                                          / len(v), 4) if v else None))
    reps = defaultdict(list)
    for r in scored:
        if r['kind'] == 'choice' and r['verdict'] == 'valid':
            reps[r['sigma'], r['s'], r['condition'], r['template'],
                 r['variable_label'], r['variable_first']].append(r['choice'])
    full = [v for v in reps.values() if len(v) == 3]
    identical = sum(len(set(v)) == 1 for v in full)

    # ---- write ----
    def emit(name, rows):
        if rows:
            with (OUT / name).open('w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
                w.writeheader()
                w.writerows(rows)

    emit('quality.csv', quality_rows)
    emit('calibration.csv', a_rows)
    emit('cells.csv', cell_rows)
    emit('contrasts.csv', contrasts)
    emit('settlement_match.csv', matches)
    emit('variants.csv', variant_rows)
    emit('templates.csv', template_rows)
    emit('per_item.csv', [dict(id=r['id'], kind=r['kind'], condition=r['condition'],
                               sigma=r['sigma'], s=r['s'], template=r.get('template'),
                               variable_label=r.get('variable_label'),
                               variable_first=r.get('variable_first'), rep=r['rep'],
                               answer=r['answer'], verdict=r['verdict'], choice=r['choice'])
                          for r in scored])
    summary = dict(run=RUN, n_schedule=len(qs), n_responses=len(rs), complete=complete,
                   contrasts=[c for c in contrasts if 'D_main' in c],
                   jeffreys_D95=jeffreys, grouped_bootstrap_D95=boot,
                   repeat_groups=len(full), repeat_identical=identical,
                   repeat_consistency=round(identical / len(full), 4) if full else None,
                   a_points_lower_ge_085=sum(r['lower_ge_085'] for r in a_rows),
                   a_points=len(a_rows), rng_seed=RNG_SEED)
    (OUT / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()