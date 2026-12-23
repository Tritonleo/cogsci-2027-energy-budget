"""Post hoc E2 contrasts. No collection. Reissue answers are never substituted."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
REPORT = BASE.parents[1] / 'reports/risk-05-e2'
URL = ('https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/'
       '36c70c597bae3088555f96f0d91f2592d39553d5/reports/risk-05-e2/replay/qa/')
MODELS = {'DS': 'DeepSeek', 'Q': 'Qwen'}
HISTORY = {'H': '高波动', 'L': '低波动'}
MISSING = {'unresolved': '原票未决', 'length': '截断', 'redacted': '脱敏',
           'format': '格式无效', 'error': '技术错误'}


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, header, rows):
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(header.split(','))
        writer.writerows(rows)


def moments(row):
    m = sum(x * p for p, x in row)
    return (sum(p for p, x in row if x), m,
            100 * sum(p * x * x for p, x in row) - m * m)


def mention_flags(text, stats):
    # Literal numeric co-occurrence only. Never emit service text.
    s = re.sub(r'(?<=\d),(?=\d{3}(?:[.\s]|$))', '', text).replace('，', ' ')
    numbers = {Decimal(x) for x in re.findall(
        r'(?<![0-9])([0-9]{1,7}(?:\.[0-9]{1,12})?)(?![0-9])', s)}

    def present(value):
        x = Decimal(str(value)).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        return any(abs(y - x) < Decimal('.005') for y in numbers)

    return dict(
        n=1, nonempty=int(bool(text)),
        mean=int(all(present(m/100) for _, m, v in stats)),
        spread=int(all(present(v/10000) for _, m, v in stats)
                   or all(present(math.sqrt(v/10000)) for _, m, v in stats)),
        word=int(bool(re.search(r'方差|标准差|variance|std\b|standard deviation', text, re.I))))


def direction(a, b, leader):
    if not (a['y'] and b['y']):
        return '缺失'
    if a['y'] == b['y']:
        return '两问相同'
    return '仅代选选高均值' if b['y'] == leader else '仅预测选高均值'


def qa_link(row):
    return URL + f"{int(row['group'][2:]):03d}.md#" + row['ticket'].lower()


def pairs(model, answers, menus, prompts, archive):
    items = read_csv(REPORT / f'replay/{model}-items.csv')
    index, repeats, conflict = {}, {}, {}
    numbers = {k: Counter() for k in ('all', 'exceptions', 'conflicts', 'history_in_conflict')}
    if archive:
        with (archive / f'{model}-answers.jsonl').open() as f:
            texts = {q['ticket']: q.get('reasoning', '') for q in map(json.loads, f)
                     if q.get('finish') == 'stop' and not q.get('error')}
    for r in items:
        if r['source'] != 'free' or r['module'] not in ('core', 'repeat'):
            continue
        ticket = r['ticket']
        result = answers[ticket][model]
        r['y'] = result if result in ('甲', '乙') else ''
        r['display'] = MISSING.get(result, result)
        assert r['y'] == (r['result'] if r['result'] in ('甲', '乙') else '')
        if r['module'] == 'repeat':
            assert r['repeat_of'] not in repeats
            repeats[r['repeat_of']] = r
            continue
        menu = menus[r['group']]
        r['stats'] = [moments(d) for d in menu['cells'][r['cell']]]
        a, b = r['stats']
        for j, k in enumerate(('leader', 'mean_leader', 'variance_leader')):
            assert a[j] != b[j] and r[k] == menu['A' if a[j] > b[j] else 'B']
        s, e = r['signs']
        assert (s == '+') == (r['leader'] == r['variance_leader'])
        assert (e == '+') == (r['mean_leader'] == r['variance_leader'])
        key = (r['group'], r['role'], r['history'], s, e)
        assert key not in index
        index[key] = r
        if (r['history'] == 'H') != (e == '+'):
            conflict[ticket] = (r['role'], '缺失' if not r['y'] else
                                '均值' if r['y'] == r['mean_leader'] else '历史')
        if archive and r['role'] == 'D' and r['y']:
            flags = mention_flags(texts[ticket], r['stats'])
            numbers['all'].update(flags)
            if r['y'] != r['mean_leader']:
                numbers['exceptions'].update(flags)
            if ticket in conflict:
                numbers['conflicts'].update(flags)
                if conflict[ticket][1] == '历史':
                    numbers['history_in_conflict'].update(flags)
    assert (len(index), len(repeats), len(conflict)) == (2048, 256, 1024)
    if archive:
        print(model, 'local aggregates only', numbers)
    axes, roles = [], []
    for axis, pos in (('成功率', 3), ('平均收获', 4), ('历史', 2)):
        for key, a in index.items():
            if key[pos] not in ('-', 'L'):
                continue
            flip = list(key)
            flip[pos] = 'H' if pos == 2 else '+'
            b = index[tuple(flip)]
            assert a['variance_leader'] == b['variance_leader']
            for x, y in zip(a['stats'], b['stats']):
                assert all(x[j] == y[j] for j in range(3) if j != pos-3)
            if pos == 2:
                assert a['cell'] == b['cell'] and a['stats'] == b['stats']
            else:
                assert a['stats'][0][pos-3] != b['stats'][0][pos-3]
                assert a['stats'][1] == b['stats'][1]
            turn = ('有缺失' if not a['y'] or not b['y'] else '不变' if a['y'] == b['y']
                    else '跟随' if b['y'] == b['variance_leader'] else '反向')
            axes.append([MODELS[model], '代选' if a['role'] == 'D' else '预测', axis,
                         a['group'], a['ticket'], a['y'], b['ticket'], b['y'], turn,
                         a['mean_leader'], b['mean_leader'], a['leader'], b['leader'],
                         a['variance_leader'], HISTORY[a['history']], HISTORY[b['history']]])
    for (group, role, h, s, e), p in index.items():
        if role != 'P':
            continue
        d = index[group, 'D', h, s, e]
        assert prompts[p['ticket']].rsplit('\n', 1)[0] == prompts[d['ticket']].rsplit('\n', 1)[0]
        lead = p['mean_leader']
        assert p['id'][:-1] == d['id'][:-1]
        extra = ['', '', '', '', '无预定复问']
        assert (p['id'] in repeats) == (d['id'] in repeats)
        if p['id'] in repeats:
            rp, rd = repeats[p['id']], repeats[d['id']]
            for r, copy in ((p, rp), (d, rd)):
                assert prompts[r['ticket']] == prompts[copy['ticket']]
            extra = [rp['ticket'], rp['display'], rd['ticket'], rd['display'], direction(rp, rd, lead)]
        roles.append([MODELS[model], group, '同向' if s == e else '冲突', HISTORY[h],
                      lead, p['leader'], p['variance_leader'], p['ticket'], p['display'],
                      d['ticket'], d['display'], direction(p, d, lead), *extra, qa_link(p), qa_link(d)])
    assert (len(axes), len(roles)) == (3072, 1024)
    return axes, roles, conflict


def run(out, archive=None):
    answers = {r['ticket']: r for r in read_csv(REPORT / 'responses.csv')}
    with (BASE / 'menus.jsonl').open() as f:
        menus = {m['id']: m for m in map(json.loads, f) if m['study'] == 2}
    with (BASE / 'e2-frozen.jsonl').open() as f:
        prompts = {p['ticket']: p['messages'][1]['content'] for p in map(json.loads, f)}
    axes, roles, conflict = [], [], {}
    for model in MODELS:
        one, two, conflict[model] = pairs(model, answers, menus, prompts, archive)
        axes.extend(one)
        roles.extend(two)
    by_ticket = {r['ticket']: r for r in read_csv(REPORT / 'replay/Q-items.csv')}
    roles.sort(key=lambda r: (r[0] == 'DeepSeek', r[1], by_ticket[r[7]]['cell'], r[3] != '高波动'))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / 'axes.csv',
              '模型,角色,改变的线索,数字组,原题号,原答案,配对题号,配对答案,方向,原均值领先,新均值领先,原成功率领先,新成功率领先,高波动项,原历史,新历史', axes)
    write_csv(out / 'roles.csv',
              '模型,数字组,均值与成功率,过去两次自愿选择,均值较高,成功率较高,波动较大,预测题号,预测回答,代选题号,代选回答,首问配对,预测复问题号,预测复问回答,代选复问题号,代选复问回答,原样复问配对,预测原题,代选原题', roles)
    joint = []
    assert conflict['DS'].keys() == conflict['Q'].keys()
    for ticket, (role, ds) in conflict['DS'].items():
        r = by_ticket[ticket]
        assert conflict['Q'][ticket][0] == role
        joint.append([ticket, r['group'], role, HISTORY[r['history']], r['signs'],
                      ds, conflict['Q'][ticket][1]])
    write_csv(out / 'conflict.csv', '题号,数字组,角色,历史,高波动项的成功率与均值优势,DeepSeek,Qwen', joint)
    print('三项操纵', Counter((r[0], r[1], r[2], r[8]) for r in axes))
    print('角色', Counter((r[0], r[11]) for r in roles))
    print('复问', Counter(r[16] for r in roles if r[0] == 'Qwen' and r[11] == '仅代选选高均值'))
    print('同题两家', Counter((r[2], r[5], r[6]) for r in joint))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--archive', type=Path, help='Optional local E2 archive for aggregate counts only')
    args = parser.parse_args()
    run(args.out, args.archive)
