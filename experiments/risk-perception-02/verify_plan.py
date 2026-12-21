"""Recover outcomes from displayed prompts, using 100 slots of tenths of a minute."""
from fractions import Fraction
from collections import Counter
from statistics import mean,pvariance
import re, tempfile
from design import *
from collect import HASH,run,parse,settle

def parse_prompt(q):
    t=q['prompt'].splitlines()
    legacy=q['group']=='legacy'
    reserve=q['group'].startswith('reserve')
    opts={}
    if legacy or reserve:
        before,need=map(int,re.findall(r'(?:现有|已有|整晚需求为|需求为)(\d+)单位',t[0]))
        net=need-before
    for l in t[1:-1]:
        key=l[2]
        if legacy or reserve:
            a=[max(0,net-int(v))*10 for p,v in re.findall(r'(\d+)%机会补充(\d+)单位' if legacy else r'(\d+)%的机会补充(\d+)单位',l) for _ in range(int(p))]
            assert len(a)==100
        elif '一定' in l:a=[int(Fraction(re.search(r'少运行([0-9.]+)分钟',l)[1])*10)]*100
        else:
            a=[int(Fraction(v)*10) for p,v in re.findall(r'(\d+)%(?:的机会|的情况会)少运行([0-9.]+)分钟',l) for _ in range(int(p))]
            assert 0<len(a)<100
            if '可以完整运行' in l:assert 100-len(a)==int(re.search(r'(\d+)%',l)[1])
            a.extend([0]*(100-len(a)))
        assert len(a)==100 and min(a)>=0 and max(a)<=2400
        opts[key]=a
    assert set(opts)=={'甲','乙'}
    return opts

def validate():
    path=BASE/'plan.jsonl'
    assert sha(path.read_bytes())==HASH and path.read_bytes()==render()
    qs=load(path)
    assert len(qs)==1016 and Counter(Counter(q['payload_hash'] for q in qs).values())=={1:920,2:48}
    assert max(len(payload(q)) for q in qs)<2048
    seen=set()
    for i,q in enumerate(qs,1):
        assert i==q['seq'] and sha(payload(q))==q['payload_hash']
        g=q['group']
        opts=parse_prompt(q)
        if g=='legacy':
            assert q['prompt'].splitlines()[:-1]==load(BASE.parent/'risk-perception-01/plan.jsonl')[q['old_seq']-1]['prompt'].splitlines()[:-1]
            continue
        a,b=[opts[k] for k in ('甲乙' if q['X']=='甲' else '乙甲')]
        assert (q['prompt'].splitlines()[1][2]==q['X'])==(q['first']=='X')
        for l,key in ((a,'x'),(b,'y')):
            alt=[v for p,v in q[key] for _ in range(p)]
            assert sorted(alt+[0]*(100-len(alt)))==sorted(l)
        if g=='certain':
            assert len(set(a))==1 and sum(a)-sum(b)==100*q['d10']
        elif g=='tail':
            assert a.count(0)==b.count(0) and max(a)<max(b) and pvariance(a)>pvariance(b) and sum(a)==sum(b)
        else:
            assert a.count(0)<b.count(0) and max(a)<max(b) and pvariance(a)<pvariance(b)
            assert sum(b)-sum(a)==q['d10']*100
        if g=='repeat':assert q['payload_hash'] in seen
        if g=='main':seen.add(q['payload_hash'])
    for task in ['prob','mean']:
        print(task,Counter(q['prompt'].splitlines()[1][2] for q in qs if q['group']=='numeric' and q['task']==task))
    print('independently checked',len(qs),'requests')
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
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)/'test'
        run(qs[:9],folder,None,send=full,limit=HOLD*3-1)
        assert len(load(folder/'answers.jsonl'))==2
        assert load(folder/'end.json')[0]['stop']=='budget'
        folder=Path(td)/'test2'
        run(qs[:9],folder,None,send=lambda _,q:dict(seq=q['seq'],error='fake',micro_cny=HOLD))
        assert load(folder/'end.json')[0]['sent']==1
    print('Offline tests passed')

if __name__=='__main__':offline_tests(validate())
