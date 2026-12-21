"""Audit archived receipts. Verify content digests, fees and the budget invariant."""
from design import *
from collect import HASH, RAW, settle
from datetime import datetime


def verify():
    qs = load(BASE / 'plan.jsonl')
    assert (BASE / 'plan.jsonl').read_bytes() == render() and sha(render()) == HASH
    meta, = load(RAW / 'start.json')
    end, = load(RAW / 'end.json')
    holds = load(RAW / 'holds.jsonl')
    recv = load(RAW / 'answers.jsonl')
    assert meta['plan'] == HASH and meta['limit'] == LIMIT and meta['hold'] == HOLD
    assert len(recv) == len(holds) == end['sent'] == end['recorded'] <= len(qs)
    assert len(recv) == len({x['seq'] for x in recv}) == len({x['response_hash'] for x in recv})
    assert [h['seq'] for h in holds] == list(range(1, len(holds) + 1))
    assert set(x['seq'] for x in recv) == set(h['seq'] for h in holds)
    events = []
    for x in recv:
        i = x['seq'] - 1
        q = qs[i]
        h = holds[i]
        assert sha(payload(q)) == q['payload_hash'] == h['payload_hash'] == x['payload_hash']
        assert x['model'] == MODEL and x['http'] == 200 and x['done'] and x['finish'] in ('stop', 'length')
        assert x['reasoning_sha256'] == sha(x['reasoning_content'].encode()) and x['reasoning_content'].strip()
        assert 0 < x['reasoning_tokens'] <= x['completion_tokens'] <= CAP and x['prompt_tokens'] < 2048
        y = dict(x)
        settle(y)
        assert y == x and 0 < x['micro_cny'] <= HOLD == h['reserved']
        assert h['utc'] <= x['start_utc'] <= x['end_utc']
        events.extend([(h['utc'], HOLD), (x['end_utc'], x['micro_cny'] - HOLD)])
    balance = 0
    mx = 0
    for t, delta in sorted(events):
        balance += delta
        mx = max(mx, balance)
    assert mx <= LIMIT and balance == end['micro_cny'] == sum(r['micro_cny'] for r in recv)
    assert (end['stop']=='complete' and len(recv)==len(qs)) or (end['stop']=='budget' and balance+HOLD>LIMIT)
    assert datetime.fromisoformat(meta['utc']) < datetime.fromisoformat(end['utc'])
    print('unique', len(recv), 'budget with holds', mx, 'settled', balance)
    print('usage', {k: sum(a.get(k, 0) for a in recv) for k in
                    ['prompt_tokens', 'completion_tokens', 'reasoning_tokens', 'cache_hit_tokens', 'peak_micro_cny']})
    print(meta['utc'], end['utc'], Counter(x['finish'] for x in recv))
    return qs, {r['seq']: r for r in recv}


if __name__ == '__main__':
    verify()
