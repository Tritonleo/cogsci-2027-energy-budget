"""Synthetic and structural checks only."""
from protocol import *
def test():
    q,p=plan()
    assert len(q)==48 and len(p)==240
    for n in range(16):
        tri=[a for a in q if a['group']==n+1]
        assert len(tri)==3 and {a['source'] for a in tri}==set(KEY)
        assert len({tuple(a['question'].splitlines()[i] for i in (0,2,3,4)) for a in tri})==1
        for a in tri:
            info=a['question'].splitlines()[1]
            assert a['key']==('设备限制' if '设备限制' in info else '抽签' if '抽签' in info or '随机' in info else '本人')
    for j,a in enumerate(q):
        rows=p[j*5:j*5+5]
        assert {t['profile'] for t in rows}==set(PROFILES)
        for r in rows:
            k=r['profile']
            b=json.loads(payload(k,a))
            assert not set(b).intersection(['max_tokens','max_completion_tokens','tools','web_search_options','functions'])
            assert b['tool_choice']=='none' and not b['plugins'] and ':' not in b['model']
            assert b['messages'][-1]['content']==a['question'] and b['provider']['only']==['alibaba'] and not b['provider']['allow_fallbacks']
            assert b['reasoning']==({'enabled':True} if k=='F' else {'effort':PROFILES[k]})
            mock=dict(usage=dict(prompt_tokens=4096,completion_tokens=CAP[k],cost=str(ceiling(k,4096,CAP[k]))),
                      providers=['Alibaba'],models=[MODELS[k]])
            assert 0<settle(k,mock)<HOLD[k]
            for bad in [dict(mock,providers=['other']),dict(mock,usage=dict(mock['usage'],cost='1')),dict(mock,usage=dict(mock['usage'],server_tool_use={'web_search_requests':1}))]:
                try:settle(k,bad)
                except AssertionError:pass
                else:raise RuntimeError('guard failed')
    assert sum(HOLD.values())<LIMIT and 6*HOLD['H']>LIMIT
    print('Passed design, budgets, provider, tool and profile checks.')
if __name__=='__main__':test()
