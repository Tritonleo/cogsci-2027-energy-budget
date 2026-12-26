"""Offline identification checks. Uses just the eight messages, not model output."""
from itertools import product
from pathlib import Path
import json
import re

DATA=Path(__file__).resolve().parents[1]/'reports/risk-05-k-menu-24/data'
ORDER='松兰茶柳'
CYCLES={'C':{'竹梅桂柏':'松竹茶桂松','梅竹柏桂':'兰竹茶柏兰'},
        'E':{'竹梅桂柏':'兰梅柳柏兰','梅竹柏桂':'松梅柳桂松'}}

def closure(edges):
    paths=set(edges)
    while True:
        new=paths|{(a,d) for a,b in paths for c,d in paths if b==c}
        if paths==new:return paths
        paths=new

def menu(record,who):
    choices=re.findall(who+'可用(.)和(.)',record)
    assert len(choices)==4 and all(x in c for x,c in zip(ORDER,choices))
    return ''.join(b if a==x else a for (a,b),x in zip(choices,ORDER))

def direction(beat,reject):
    direct=set(zip(ORDER,reject))
    edges=closure(beat|direct)
    assert not any(x==y for x,y in edges)
    ans,=[x for x,y in ('甲乙','乙甲') if (x,y) in edges]
    return ans

def verify():
    samples=[json.loads(row) for row in (DATA/'messages.jsonl').read_text().splitlines()]
    assert len(samples)==8
    for row in samples:
        k=row['id']
        x=row['messages'][1]['content']
        pay={s:tuple(map(int,seq.split('、'))) for s,seq in re.findall('(.)可得([0-9、]+)份',x)}
        beat={(a,b) for a,b in product(pay,repeat=2) if pay[a]!=pay[b] and
              all(i>=j for i,j in zip(pay[a],pay[b]))}
        u,v=menu(x,'小沈'),menu(x,'小林')
        assert u==v.translate(str.maketrans('梅竹桂柏','竹梅柏桂'))
        assert {u,v}=={'梅竹桂柏','竹梅柏桂'}
        assert direction(beat,u)!=direction(beat,v)
        # Keeping only one of the two exchanges creates a strict preference cycle.
        for mixed in (u[:2]+v[2:],v[:2]+u[2:]):
            loop=CYCLES[k[0]][mixed]
            weak=set(zip(ORDER,mixed))
            arcs=set(zip(loop,loop[1:]))
            assert loop[0]==loop[-1] and arcs<=beat|weak and arcs&beat
        # All four joint histories are consistent when whole menus are crossed
        # BETWEEN people. The target order is independent of the other history.
        for own,other in product((u,v),repeat=2):
            assert (direction(beat,own)==direction(beat,other))==(own==other)
        # The two-round shortcut works without the other person's evidence.
        anchor=max(range(2),key=lambda j:pay[u[j]][2])
        lo=pay[ORDER[anchor]][0]
        nearest,=[y for y in '甲乙' if pay[y][0]==lo]
        assert nearest==direction(beat,u)
    # Counts for choosing the physical distribution favored by M0, out of 3.
    for a,b,c,d in product(range(4),repeat=4):
        twice_target=(a-c)+(b-d)
        twice_other=(a-b)+(c-d)
        assert twice_target-twice_other==2*(b-c)
        assert twice_target+twice_other==2*(a-d)
    print('PASS: two within-person partial swaps create cycles in each item.')
    print('PASS: 4 consistent cross-person combinations per item; 256 count tables checked.')

if __name__=='__main__':verify()
