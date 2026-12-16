"""Offline, only after a complete archive exists."""
import csv, re, json
from collections import Counter
import retest as p

def classify(q,r):
    a=r['raw'].strip()
    if r['finish']=='length':
        return 'length'
    if r['finish']!='stop':
        return 'stop_other'
    if not a:
        return 'empty'
    if q['task']=='self':
        return 'valid' if a in ('A','B') else 'format'
    return 'valid' if re.fullmatch(r'[0-9]{1,3}',a) and int(a)<=100 else 'format'


def analyze(folder):
    cert=json.loads((folder/'complete.json').read_text())
    assert json.loads(p.PLAN.read_text())==p.manifest()
    assert cert['requests']==128 and cert['journal']==p.sha(folder/'journal.jsonl')
    assert cert['manifest']==p.sha(p.PLAN) and cert['metadata']==p.sha(folder/'metadata.json')
    log=p.rows(folder/'journal.jsonl')
    held=[x for x in log if x['event']=='hold']
    replies=[x for x in log if x['event']=='reply']
    assert len(log)==256 and len({r['response_hash'] for r in replies})==128
    assert sum(r['peak_micro_cny'] for r in replies)==cert['peak_micro_cny']<=3538944
    questions={q['id']:q for q in p.rows(p.ITEMS)}
    out=[]
    for hold,r,(idx,body) in zip(held,replies,p.schedule(),strict=True):
        assert idx==hold['id']==r['id'] and p.reserve(body)==hold['micro_cny']
        assert r['payload_sha256']==p.digest(p.encode(body).encode())
        assert r['status']==200 and r['served']==p.MODEL
        key,effort,limit=idx.split('-')
        q=questions[key]
        valid=classify(q,r)
        val=r['raw'].strip()
        choice=''
        if valid=='valid':
            choice=('sure' if val==q['sure'] else 'gamble') if q['task']=='self' else str(int(val))
        out.append(dict(**q,request=idx,effort=effort,limit=int(limit),answer=r['raw'],meaning=choice,
                        validity=valid,**{k:r[k] for k in ['finish','input','output','cached','reasoning','elapsed_ms','peak_micro_cny']}))
    return sorted(out,key=lambda r:r['request'])


if __name__=='__main__':
    data=analyze(p.BASE)
    out=p.ROOT/'reports'/p.RUN
    out.mkdir(exist_ok=True,parents=True)
    with (out/'paired.csv').open('w',encoding='utf8',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=data[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
    print(Counter((x['task'],x['effort'],x['limit'],x['validity']) for x in data))
