"""Entirely offline. Recorded ledgers from these tests live only in temporary directories."""
import protocol as p
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from collections import Counter
import json,sys
def fake_stream(name,answer='甲',model=p.MODEL):
    out=b''
    for z in [dict(choices=[dict(index=0,delta={'content':answer},finish_reason='stop')]),
              dict(choices=[],usage=dict(prompt_tokens=345,completion_tokens=193,total_tokens=538,
                  prompt_tokens_details={'cached_tokens':20,'cache_write_tokens':256},completion_tokens_details={'reasoning_tokens':150}))]:
        out+=b'data: '+p.encode(dict(id=name,model=model,**z))+b'\n\n'
    return out+b'data: [DONE]\n\n'
def guard(f,*a):
    try:f(*a)
    except (AssertionError,RuntimeError):return
    raise ValueError('Guard not triggered')
def simulation(qs,scenario):
    sent=[]
    def send(key,q):
        n=len(sent)+1
        sent.append(q['ticket'])
        if n==2 and scenario=='error':
            return dict(ticket=q['ticket'],error='HTTPError',status=429,standard=p.HOLD),b''
        z=p.parse(fake_stream(q['ticket'] if scenario!='duplicate' or n!=2 else sent[0]))
        return dict(ticket=q['ticket'],**z),b''
    def clock():return 50.*(1+len(sent))+clock.increment()
    import itertools
    c=itertools.count(step=60)
    clock.increment=lambda:next(c)
    with TemporaryDirectory() as d,patch.object(p,'verify',return_value=qs),patch.object(p,'preflight',return_value=50_000_000),patch.object(p,'send',send),patch.object(p.time,'monotonic',clock):
        folder=Path(d)
        if scenario=='budget':
            with patch.object(p,'LIMIT',p.HOLD+2*17609):p.collect(folder,None,0,'tier1')
        else:p.collect(folder,None,0,'tier0')
        h,a,total=p.recover(folder,qs)
        assert len(sent)==len(set(sent))==len(h)==len(a)
        assert p.read(folder/'events.jsonl')[-1]['stop']==('review' if scenario=='error' else scenario)
        if scenario=='budget':assert len(sent)==3 and total==52827
        if scenario=='error':assert len(sent)==2 and total==p.HOLD+17609
        if scenario=='duplicate':assert len(sent)==2
        if scenario=='complete':assert len(sent)==1280 and total==1280*17609
        guard(p.collect,folder,None,0,'tier1')
        if scenario=='budget':
            p.append(folder/'holds.jsonl',p.slot(qs[len(h)]))
            assert p.recover(folder,qs)[2]==total+p.HOLD
            guard(p.collect,folder,None,len(sent)+1,'tier1')
def main():
    qs=p.plan()
    for x in qs:
        m=json.loads(p.body(x))
        assert m['messages']==x['messages'] and m['model']=='kimi-k3.1-pro' and m['tool_choice']=='none'
        assert m['reasoning_effort']=='low' and m['max_completion_tokens']==16384
        assert m.keys()=={'model','messages','stream','stream_options','tool_choice','reasoning_effort','max_completion_tokens'}
    assert p.HOLD==1167360 and p.LIMIT==50_000_000
    z=p.parse(fake_stream('dummy'))
    assert z['standard']==17609 and z['tenths_micro']==173750
    guard(p.parse,fake_stream('dummy',model='invalid'))
    guard(p.parse,fake_stream('dummy').split(b'data: [DONE]')[0])
    guard(p.parse,fake_stream('dummy').replace(b'"content"',b'"tool_calls"'))
    guard(p.fees,dict(prompt_tokens=1024,completion_tokens=16385,total_tokens=17409))
    for case in ['budget','error','duplicate','complete']:simulation(qs,case)
    print('Offline tests passed. No network or credentials.')
if __name__=='__main__':main()
