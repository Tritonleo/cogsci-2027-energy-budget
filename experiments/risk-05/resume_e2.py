"""Local supervised handoff using the frozen E2 collector. No ticket replay."""
import sys
import os
import time
from tkinter import messagebox
import collect_e2 as c
from local_input_e2 import protected


def credentials(stages):
    for name in ('DEEPSEEK_API_KEY','OPENROUTER_API_KEY'):
        os.environ.pop(name,None)
    keys=protected(stages,'collect')
    for k in stages:
        while True:
            try:
                c.preflight(k,keys[k])
                break
            except SystemExit as err:
                print(str(err),flush=True)
                name='DeepSeek 官方' if k=='DS' else 'OpenRouter（用于 Qwen）'
                if not messagebox.askretrycancel("CogSci 2027 · 授权未通过",
                       f"{name} 的只读检查未通过。\n{err}\n请检查密钥及有效期，点击重试仅重新填写这一项。\n没有发送新的实验题。"):
                    raise SystemExit("Local cancellation")
                keys[k]=protected([k],'collect')[k]
    return keys


def supervise(stages):
    plan=c.verify()
    holds,answers,cost=c.recover(c.RAW,plan)
    assert set(holds)==set(answers), 'Manual reconciliation required'
    stages=[k for k in stages if sum(x[0]==k for x in holds)<len(plan)]
    if not stages:raise SystemExit("All tickets already booked")
    keys=credentials(stages)
    for k in stages:
        while True:
            if not c.allowed(k,c.now()):raise SystemExit('Sending window closed')
            if k!=stages[0]:
                c.preflight(k,keys[k])
            # No privileged bypass. The exact frozen ledger, payload and dispatcher are used.
            result=c.collect(k,keys[k],plan,workers=24)
            if result['stop']=='complete':break
            if result['stop']!='review' or result['sent']==len(plan):
                raise SystemExit('Manual review needed')
            # A single-use, non-secret local ACK can only release unbooked tickets.
            signal=c.BASE/f"continue-{k}-{result['sent']}.tmp"
            if signal.exists():raise SystemExit('Stale ACK')
            print('PAUSED. Review needed for',k,result['sent'],flush=True)
            deadline=time.monotonic()+3600
            while not signal.exists():
                if time.monotonic()>deadline or not c.allowed(k,c.now()):raise SystemExit('Review timeout')
                time.sleep(4)
            if signal.read_text('ascii').strip()!=c.RUN:raise SystemExit('Wrong ACK')
            c.verify()
            c.preflight(k,keys[k])
        del keys[k]


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or sys.argv[1] not in ('DS','Q'):
        raise SystemExit('Specify exactly one stage with verification enabled')
    with c.exclusive(c.BASE):
        supervise([sys.argv[1]])
