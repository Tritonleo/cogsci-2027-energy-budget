from protocol import *
def test():
    qs=plan()
    assert len(set(q['ticket'] for q in qs))==48
    for q in qs:
        for c in CAPS:
            x=json.loads(payload(q['messages'],c))
            assert x['max_tokens']==c and x['model']==NAME and x['reasoning']=={'effort':'low'}
            assert not x['plugins'] and x['tool_choice']=='none'
            assert not set(x).intersection({'tools','functions','web_search_options'})
            assert x['provider']['only']==['moonshotai'] and x['provider']['allow_fallbacks']==False
            assert wire.sha(wire.encode(x['messages']))==q['messages_sha256']
            y=dict(models=[NAME],providers=[VENDOR],usage=dict(prompt_tokens=4096,completion_tokens=c,cost=str(price(4096,c))))
            assert 0<settle('K',y)<reserve(c)
            for z in [dict(y,providers=['other']),dict(y,usage=dict(y['usage'],cost=1)),dict(y,usage=dict(y['usage'],server_tool_use={'web_search_requests':1}))]:
                try:settle('K',z)
                except AssertionError:pass
                else:raise RuntimeError('guard')
    assert 3*reserve(CAPS[0])<LIMIT<4*reserve(CAPS[0])
    assert score('**设备限制**\n原因是本人无权。')['separate']=='设备限制'
    assert not score('本人\n抽签')['separate']
    print('Checked all envelopes, prices, search and routing guards.')
if __name__=='__main__':test()
