"""Exploratory only. Sign reflection was noticed after unblinding, never a primary metric."""
from collections import Counter
import csv
import re
from audit import OUT
from score import save

def explore(source):
    records=[]
    with (source/'items.csv').open(encoding='utf-8-sig') as fp:
        for r in csv.DictReader(fp):
            if r['valid']!='True':continue
            y=int(r['value'])
            t={int(a):int(b) for a,b in re.findall(r'x = (\d+)%, y = (\d+)%',r['question'])}
            assert sum(t.values())==200 and 'y over these four x values is 58%' in r['question']
            opts=dict(direct=58+t[35]-50,complement=58+t[65]-50,
                      reflected_direct=58+50-t[35],reflected_complement=58+50-t[65])
            assert len(set(opts.values()))==4
            matched=next((k for k,v in opts.items() if y==v),'other')
            records.append(dict(seq=r['seq'],id=r['id'],arm=r['arm'],repeat=r.get('repeat',''),
                           actual=y,domain=r['domain'],**opts,match=matched))
    for d in ['risk','number','all']:
        print(source.name,d,Counter(r['match'] for r in records if d=='all' or r['domain']==d))
    return records

def design_example():
    """Unsent transformation of B. Add the same quantity to all four original cells."""
    rows=[]
    for z in (-4,0,4):
        data=[26+z,46+z,68+z,60+z]
        m=sum(data)//4
        delta=58-m
        rows.append(dict(offset=z,old_20=data[0],old_35=data[1],old_65=data[2],old_80=data[3],
                        old_mean=m,new_mean=58,direct=data[1]+delta,complement=data[2]+delta,
                        reflected_65=58-(data[2]-m),flip_65_then_shift=100-data[2]+delta))
    save('unsent_example.csv',rows)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    save('posthoc.csv',explore(OUT))
    save('posthoc_pilot02.csv',explore(OUT.parent/'forecast-v3-pilot02'))
    design_example()
