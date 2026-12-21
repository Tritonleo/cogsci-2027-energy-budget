"""Post-pilot identification checks. All values here are theoretical, no new queries."""
from fractions import Fraction as F
import re
from analysis import audit, OUT, savecsv
from verify import probs


def measures(distribution, cutoff):
    assert sum(distribution.values()) == 100 and min(distribution.values()) > 0
    mean = sum(t*w for t,w in distribution.items()) / F(100)
    var = sum((t-mean)**2 * w for t,w in distribution.items()) / F(100)
    pass_rate = sum(w for t,w in distribution.items() if t >= cutoff)
    useful = sum(t*w for t,w in distribution.items() if t >= cutoff) / F(100)
    return mean, var, pass_rate, useful


def compare(x, y, cutoff, name):
    mx,vx,px,ux = measures(x, cutoff)
    my,vy,py,uy = measures(y, cutoff)
    assert mx == my and vx < vy and px != py and ux != uy
    return dict(item=name, line=cutoff, mean=float(mx), pass_X=float(px), pass_Y=float(py),
                retained_X=float(ux), retained_Y=float(uy), by_pass='X' if px>py else 'Y',
                by_retained='X' if ux>uy else 'Y', by_guarantee='X' if min(x)>=cutoff else 'Y')


def check_archived(rows):
    table = {}
    for q in rows:
        if q['module'] != 'core' or not q['line']:
            continue
        dist = {}
        for line in q['prompt'].splitlines()[4:6]:
            numbers = list(map(F,re.findall(r'\d+(?:\.\d+)?',line)))
            dist[line[2]] = dict(zip([240]+[240-t for t in numbers[2::2]], [numbers[0]]+numbers[1::2]))
        x = dist.pop(q['X'])
        y, = dist.values()
        out = compare(x, y, q['line'], q['item'])
        assert (out['pass_X'],out['pass_Y']) == tuple(map(float,probs(q)))
        assert out['by_pass'] == out['by_retained'] == out['by_guarantee'] == q['fav']
        if q['condition'] == 'FH':
            assert max(t for t in list(x)+list(y) if t < 240) < q['line']
        assert table.setdefault((q['item'],q['line']),out) == out
    assert len(table) == 12
    savecsv(OUT/'rule_overlap.csv',[table[key] for key in sorted(table)])


def example_only():
    x = {160:30, 180:20, 192:50}
    for y in ({135:40, 210:60}, {105:40, 230:60}):
        for cutoff in (170,185):
            out = compare(x, y, cutoff, 'unsent')
            assert abs(out['pass_X']-out['pass_Y']) == 10 and max(out['pass_X'],out['pass_Y']) < 100
            print(y, out)


if __name__ == '__main__':
    check_archived(audit()[0])
    example_only()
