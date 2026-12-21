from resume import *
from tempfile import TemporaryDirectory
def test():
    qs=load(BASE/'plan.jsonl')[:90]
    def test_send(secret,q):
        assert q['seq']>78
        return dict(seq=q['seq'],micro_cny=HOLD,response_hash=q['seq'])
    with TemporaryDirectory() as p:
        out=Path(p)
        append(out/'start.json',dict(limit=8_000_000,hold=HOLD,plan=HASH))
        for q in qs[:78]:
            kw=dict(seq=q['seq'],payload_hash=q['payload_hash'])
            append(out/'holds.jsonl',dict(**kw,reserved=HOLD))
            append(out/'answers.jsonl',dict(**kw,done=True,micro_cny=HOLD,response_hash=q['seq']))
        append(out/'end.json',dict(recorded=78,sent=78,micro_cny=78*HOLD,stop='budget'))
        suffix(out,qs,None,send=test_send,limit=87*HOLD,workers=3)
        assert [r['seq'] for r in load(out/'holds.jsonl')]==list(range(1,88))
        assert load(out/'end.json')[0]['micro_cny']==87*HOLD
        try:prefix(out,qs)
        except RuntimeError:pass
        else:raise AssertionError
if __name__=='__main__':test()
