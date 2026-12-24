"""Exploratory history switches in the official first responses."""
import csv
from pathlib import Path
from collections import Counter
with (Path(__file__).resolve().parents[1]/'data/matched.csv').open(encoding='utf-8-sig') as f:
    rows = [r for r in csv.DictReader(f) if r['module']=='core' and r['condition']=='F' and r['role']=='D']
for source in ['free','random']:
    for cell in 'CR':
        for model in ['DS','Kimi']:
            pairs = {}
            for r in rows:
                if (r['source'],r['cell']) != (source,cell):
                    continue
                a = r[model]
                assert a in ('甲','乙','') and r['easy'] in ('甲','乙')
                pairs.setdefault(r['menu'],{})[r['history']] = ('E' if a==r['easy'] else 'O') if a else '?'
            assert len(pairs)==32
            print(source,cell,model,Counter(p['L']+p['H'] for p in pairs.values()))
