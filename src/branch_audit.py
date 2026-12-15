"""Offline comparison of the two v1.4 archives and a separate V3.1 format audit.

No collector imports, no network. Does not change a trial, gate or original score.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'results'
A = DATA / 'formal-v1.4/formal-01'
B = DATA / 'formal-v14-01'
V = DATA / 'final-check/v3-maas-01'
OUT = ROOT / 'reports/branch-audit'


def load(p):
    return json.loads(p.read_text(encoding='utf8'))


def keyed(p, n):
    rows = [json.loads(line) for line in p.read_text(encoding='utf8').splitlines()]
    by_id = {r['id']: r for r in rows}
    assert len(rows) == len(by_id) == n, p
    return by_id


def write_table(name, rows):
    with (OUT / name).open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def compare():
    ma, mb = (load(p / 'metadata.json') for p in (A, B))
    assert ma['settings'] == mb['settings'] and ma['endpoint'] == mb['endpoint']
    assert ma['seed'] == mb['materials_seed']
    complete = load(B / 'complete.json')
    for file in ('responses', 'materials'):
        assert sha256((B / (file+'.jsonl')).read_bytes()).hexdigest() == complete[file+'_sha256']
    tasks = keyed(A/'schedule.jsonl', 2256)
    b_tasks = keyed(B/'materials.jsonl', 2256)
    assert list(tasks) == list(b_tasks)
    for k, q in tasks.items():
        assert all(q[x] == b_tasks[k][x] for x in
                   ('system', 'prompt', 'kind', 'condition', 'sigma', 's', 'seed'))
    runs = {'formal-01': keyed(A/'attempts.jsonl', 2256),
            'formal-v14-01': keyed(B/'responses.jsonl', 2256)}
    stored = keyed(A/'responses.jsonl', 2256)
    assert all(r['answer'] == runs['formal-01'][k]['raw'].strip() for k,r in stored.items())
    assert len({r['response_hash'] for run in runs.values() for r in run.values()}) == 4512
    summary, differences = [], []
    for name, answers in runs.items():
        assert answers.keys() == tasks.keys()
        cells, prompts, decisions = defaultdict(list), defaultdict(list), {}
        calibration, correct = [], 0
        for key, q in tasks.items():
            rec = answers[key]
            assert rec['served'] == 'deepseek-flash' and rec['status'] == 200 and rec['finish'] == 'stop'
            a = rec['raw'].strip()
            b, c = q['B'], q['cost']
            if q['kind'] == 'A':
                assert a in ('能', '不能')
                calibration.append((a == '能') == (b + q['gain'] - c >= 120))
                continue
            assert a in ('甲', '乙')
            risky = int(a == q['variable_label'])
            assert risky == int('50%' in next(x for x in q['prompt'].splitlines() if x.startswith(a+'点')))
            v = q['sigma']
            pf = int(b + 40 - c >= 120)
            pv = sum(b + 40 + offset - c >= 120 for offset in (-v, v))/2
            assert pv == .5 and pf != pv
            correct += risky == int(pv > pf)
            cells[v, c, q['s']].append(risky)
            prompts[q['prompt']].append(risky)
            pair = (v, q['s'], q['template'], q['variable_label'], q['variable_first'], q['rep'])
            decisions[pair, q['condition']] = risky
        assert len(cells) == 36 and all(len(values) == 36 for values in cells.values())
        assert len(prompts) == 432 and all(len(values) == 3 for values in prompts.values())
        assert len(calibration) == 960 and len(decisions) == 1296
        out = dict(run=name, correct=correct, calibration_correct=sum(calibration),
                   repeated_identical=sum(len(set(p)) == 1 for p in prompts.values()))
        for v, cost in [(20,10), (30,5)]:
            points = [s for sigma,c,s in cells if sigma == v and c == cost]
            window = [s for s in points if -cost < s < 0]
            assert len(window) == 3
            n,c = (sum(sum(cells[v, k, s]) for s in window) for k in (0, cost))
            out.update({f'N_{v}':n, f'C_{v}':c, f'D_{v}':round((c-n)/108,6)})
        external = [p for p, cond in decisions if cond == 'C'
                    and not (-(10 if p[0]==20 else 5) < p[1] < 0)]
        assert len(external) == 432
        out['outside_changes'] = sum(decisions[p,'C'] != decisions[p,'N'] for p in external)
        matches = [(arr, cells[v,0,s+c]) for (v,c,s),arr in cells.items() if c and (v,0,s+c) in cells]
        assert len(matches) == 5
        out['equal_matched_rates'] = sum(sum(x) == sum(y) for x,y in matches)
        out['peak_micro_CNY'] = sum(2*r['input'] + 8*r['output'] for r in answers.values())
        summary.append(out)
    for k,q in tasks.items():
        values = {name:run[k]['raw'].strip() for name,run in runs.items()}
        if len(set(values.values())) > 1:
            differences.append({f:q[f] for f in ('id','kind','B','cost','sigma','s','variable_label')} | values)
    return summary, differences


def ending(text):
    """Post hoc: only complete final lines or a complete final block. No gold input."""
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    if not lines:
        return 'unparsed', None
    number = r'(0|[1-9][0-9]*)'
    if re.fullmatch(number, lines[-1]):
        return 'integer', lines[-1]
    m = re.fullmatch(r'(?:\*\*答案\*\*：|\*\*答案：\*\*)\s*' + number, lines[-1])
    if m:
        return 'answer', m[1]
    if len(lines) >= 3:
        start, middle, end = lines[-3:]
        if start in ('```', '```text') and end == '```' and re.fullmatch(number, middle):
            return 'code', middle
        m = re.fullmatch(r'\\boxed\{' + number + r'\}', middle)
        if start == r'\[' and end == r'\]' and m:
            return 'boxed', m[1]
    return 'unparsed', None


def v3():
    for file,digest in load(V/'complete.json')['sha256'].items():
        assert sha256((V/file).read_bytes()).hexdigest() == digest
    tasks = keyed(DATA/'final-check/prompts.jsonl', 72)
    answers = keyed(V/'check.jsonl', 72)
    assert answers.keys() == tasks.keys()
    boards = defaultdict(dict)
    for k,q in tasks.items():
        r = answers[k]
        assert r['status'] == 200 and r['finish'] == 'stop' and r['served'] == 'deepseek-v3.1'
        boards[q['board']][q['part']] = (q,r['raw'].strip())
    assert len(boards) == 24
    out = []
    for board, parts in sorted(boards.items()):
        q, text = parts['chance']
        fmt, value = ending(text)
        vals = []
        for part in ('low','high'):
            t, label = parts[part]
            assert label in ('能','不能')
            assert (t['gold'] == '能') == (q['reserve'] + q[part] - q['cost'] >= 120)
            vals.append(int(label == t['gold']))
        implied = sum(parts[p][1] == '能' for p in ('low','high')) * 50
        assert int(q['gold']) == sum(parts[p][0]['gold'] == '能' for p in ('low','high')) * 50
        out.append(dict(board=board, gold=q['gold'], strict_valid=int(text.isdecimal()),
                        ending=fmt, final=value, final_correct=int(value == q['gold']),
                        low_correct=vals[0], high_correct=vals[1], both_correct=min(vals),
                        implied=implied, consistent=int(str(implied) == value)))
    return out


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('This audit requires assertions enabled.')
    summary, differences = compare()
    rows = v3()
    OUT.mkdir(parents=True, exist_ok=True)
    write_table('flash.csv', summary)
    write_table('differences.csv', differences)
    write_table('v3_endings.csv', rows)
    print(Counter(r['ending'] for r in rows))
    print({key:sum(r[key] for r in rows) for key in
           ('strict_valid','final_correct','low_correct','high_correct','both_correct','consistent')})
