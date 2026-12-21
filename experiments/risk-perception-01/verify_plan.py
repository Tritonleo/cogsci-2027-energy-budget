"""Independent offline check by parsing prompts as 100 equiprobable outcomes."""
from pathlib import Path
from collections import Counter, defaultdict
import re,json,csv
from tempfile import TemporaryDirectory
from collect import run,parse,settle,HOLD,HASH
from design import BASE,sha,encode,load,payload

def counts(q):
    p=q['prompt']
    reserve=int(re.search(r'已有(\d+)',p)[1])
    need=int(re.search(r'整晚需求为(\d+)',p)[1])
    assert need==q['need']
    lines=[line for line in p.splitlines() if line.startswith('方案')]
    assert len(lines)==2 and lines[0][2]!=lines[1][2]
    assert (lines[0][2]==q['A'])==(q['first']=='A')
    d={}
    for l in lines:
        x=[int(v)+reserve for w,v in re.findall(r'(\d+)%机会补充(\d+)单位',l) for _ in range(int(w))]
        assert len(x)==100 and len(set(x))==5
        d['A' if l[2]==q['A'] else 'B']=(sum(x),sum(y*y for y in x),sum(y<need for y in x),sum(max(0,need-y) for y in x))
    assert d['A'][:2]==d['B'][:2] and d['A'][2]!=d['B'][2] and d['A'][3]!=d['B'][3]
    return tuple([d[a][i] for i in (2,3) for a in 'AB'])

def verify():
    f=BASE/'plan.jsonl'
    assert sha(f.read_bytes())==HASH
    qs=load(f)
    by=defaultdict(set)
    versions=defaultdict(set)
    orig=set()
    for i,q in enumerate(qs,1):
        assert q['seq']==i and sha(payload(q))==q['payload_hash']
        by[q['item'],q['level']].add(counts(q))
        if q['kind']=='main':
            versions[q['item'],q['level'],q['rule'],q['task']].add((q['A'],q['first']))
            orig.add(q['payload_hash'])
        elif q['kind']=='repeat':assert q['payload_hash'] in orig
    assert len(by)==24 and all(len(v)==1 for v in by.values())
    assert len(versions)==96 and all(len(v)==4 for v in versions.values())
    assert Counter(q['kind'] for q in qs)==dict(main=384,repeat=48,check=48)
    for item in sorted(set(q['item'] for q in qs)):
        lo,hi=[next(iter(by[item,k])) for k in ('L','H')]
        assert lo[:2]==hi[:2]
        switch=(lo[2]-lo[3])*(hi[2]-hi[3])<0
        assert all(switch==(q['group']=='switch') for q in qs if q['item']==item)
        print(item,lo,hi,switch)
    return qs

def offline_tests(qs):
    r=dict(start_utc='2026-12-17T04:21:22+00:00',end_utc='2026-12-17T04:22:22+00:00')
    def packet(d):
        return b'data: '+encode(d)+b'\n'
    parse([packet(dict(id='dummy',model='deepseek-flash',choices=[dict(delta={'reasoning_content':'测试'})])),
           packet(dict(choices=[dict(delta={'reasoning_content':'文字','content':'甲'},finish_reason='stop')])),
           packet(dict(usage=dict(prompt_tokens=321,completion_tokens=12,completion_tokens_details=dict(reasoning_tokens=10)))),
           b'data: [DONE]\n'],r)
    assert r['answer']=='甲' and r['reasoning_content']=='测试文字'
    settle(r)
    assert r['micro_cny']==369
    r['end_utc']='2026-12-17T06:00:00+00:00'
    settle(r)
    assert r['micro_cny']==738
    def full(_,q):return dict(seq=q['seq'],response_hash=str(q['seq']),micro_cny=HOLD)
    with TemporaryDirectory() as td:
        folder=Path(td)/'test'
        run(qs[:9],folder,None,send=full,limit=HOLD*3-1)
        assert len(load(folder/'answers.jsonl'))==2
        assert load(folder/'end.json')[0]['stop']=='budget'
        folder=Path(td)/'test2'
        run(qs[:9],folder,None,send=lambda _,q:dict(seq=q['seq'],error='fake',micro_cny=HOLD))
        assert load(folder/'end.json')[0]['sent']==1
    print('Offline tests passed')

if __name__=='__main__':offline_tests(verify())
