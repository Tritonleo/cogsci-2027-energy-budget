"""Private, offline extraction for K v5. Reads existing archives. Never calls a service."""
import csv
from datetime import datetime, timedelta, timezone
import gzip
import json
from pathlib import Path
import sys
import run as pilot

LOCAL = timezone(timedelta(hours=8))
COLUMNS = ('index','slot','provider','id','model','status','answer','began_cn','ended_cn',
           'input_tokens','output_tokens','cached_read','cache_write','reasoning_tokens')


def local(ts):
    return datetime.fromisoformat(ts).astimezone(LOCAL).isoformat(timespec='milliseconds')


def measures(raw, provider):
    # Only use token counts, never return provider metadata, text or identifiers.
    usages = []
    for line in raw.splitlines():
        if line.startswith(b'data:') and line[5:].strip()!=b'[DONE]':
            u = json.loads(line[5:]).get('usage')
            if u:
                usages.append(u)
    u, = usages
    details = u.get('prompt_tokens_details') or {}
    hit = details.get('cached_tokens', 0) or 0
    write = details.get('cache_write_tokens', 0) or 0
    thought = (u.get('completion_tokens_details') or {}).get('reasoning_tokens')
    if provider=='DS':
        assert u.get('prompt_cache_hit_tokens',hit)==hit
        assert u.get('prompt_cache_miss_tokens',u['prompt_tokens']-hit)+hit==u['prompt_tokens']
    assert 0<=hit+write<=u['prompt_tokens'] and min(hit,write)>=0
    assert thought is None or 0<=thought<=u['completion_tokens']
    return (u['prompt_tokens'], u['completion_tokens'], hit, write, thought)


def extract(folder, plan):
    report = pilot.review(folder,plan)
    events = pilot.read(folder/'ledger.jsonl')
    res = {e['index']:e for e in events if e['event']=='reserve'}
    ans = {e['index']:e for e in events if e['event']=='settle'}
    rows = []
    for j in plan[0]:
        i,p,k = j['index'],j['provider'],j['id']
        prefix = [i,j['slot'],p,k,pilot.MODEL[p]]
        start = local(res[i]['utc']) if i in res else ''
        if i in ans:
            a = ans[i]
            raw = gzip.decompress((folder/f'{i:02d}.sse.gz').read_bytes())
            m = measures(raw,p)
            assert m[:2]==(a['input'],a['output'])
            score = report['provider'][p]['answers'][k]
            status = 'length' if a['finish']=='length' else 'format' if score=='-' else 'stop'
            allowed = ('甲','乙','丙') if k.lstrip('R').startswith('W') else ('甲','乙')
            if status=='stop':
                assert score in allowed and score==a['answer'].strip()
            else:
                assert score=='-'
            rows.append(prefix+[status,score,start,local(a['utc']),*m])
        else:
            rows.append(prefix+['unsettled' if i in res else 'unsent','-',start,'']+['']*5)
    assert len(rows)==64
    return report,rows


def save(path):
    if not __debug__:
        raise RuntimeError('Assertions required')
    plan = pilot.verify()
    status,rows = extract(pilot.WORK,plan)
    assert status['stop'] in ('budget','complete','unknown')
    # Cross-check the first segment of the same ledger against the registered restart point.
    events = pilot.read(pilot.WORK/'ledger.jsonl')
    assert [e['event'] for e in events[1:49]] == ['reserve','settle']*24
    assert sum(x['micro_cny'] for x in events[2:49:2])==4_282_448
    assert events[49]['event']=='reserve' and events[49]['index']==25
    path.mkdir(exist_ok=False,parents=True)
    with (path/'observations.csv').open('x',encoding='utf-8-sig',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(COLUMNS)
        out.writerows(rows)
    with (path/'closure.json').open('x',encoding='utf8') as f:
        json.dump({k:v for k,v in status.items() if k!='provider'},f,indent=2)
        f.write('\n')
    print('Archive replay verified. Exported whitelisted columns for 64 planned positions.')


if __name__=='__main__':
    save(Path(sys.argv[1]))
