"""Read-only verification against individual responses, then write a bilingual Q&A and counts."""
import csv
import hashlib
import io
import json
import math
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
LOG=HERE.parents[1]/'results'/HERE.name
OUT=HERE.parents[1]/'reports'/HERE.name
q={r['id']:r for r in map(json.loads,(HERE/'questions.jsonl').read_text().splitlines())}
archive=(LOG/'journal.jsonl').read_bytes()
assert hashlib.sha256(archive).hexdigest()==json.loads((LOG/'complete.json').read_text())['journal']
a={r['id']:r for r in map(json.loads,archive.splitlines()) if r['event']=='reply'}
data=list(csv.DictReader(io.StringIO((OUT/'paired.csv').read_text())))
assert len(a)==len(data)==len({r['request'] for r in data})==128
byid={}
for r in data:
    key=r['request']
    raw=a[key]
    s=raw['raw'].strip()
    prompt=q[r['id']]['prompt']
    assert r['prompt']==prompt and r['system']==q[r['id']]['system'] and raw['raw']==r['answer']
    assert key=='-'.join((r['id'],r['effort'],r['limit']))
    flag=raw['finish']=='stop'
    if 'Which option' in prompt:
        flag &= s in {'A','B'}
        desc=('gamble' if s+') ' in next(line for line in prompt.splitlines() if '% chance' in line) else 'sure')
    else:
        flag &= s.isascii() and s.isdecimal() and len(s)<=3 and int(s)<=100
        desc=s
    assert flag==(r['validity']=='valid') and r['meaning']==(desc if flag else '')
    assert int(r['peak_micro_cny'])==2*raw['input']+8*raw['output']
    if raw['finish']=='length':
        assert raw['output']==int(r['limit'])
    byid[key]=r


def grouped(fields):
    groups=defaultdict(list)
    for r in data:
        groups[tuple(r[f] for f in fields.split())].append(r)
    return groups


def summary(rows):
    valid=[r for r in rows if r['validity']=='valid']
    ms=sorted(int(r['elapsed_ms']) for r in rows)
    tally=Counter(r['meaning'] for r in valid)
    return dict(n=len(rows),valid=len(valid),choices=dict(tally),median_ms=st.median(ms),
                p95_ms=ms[math.ceil(len(rows)*.95)-1],
                **{k:sum(int(r[k] or 0) for r in rows) for k in ('input','output','cached','reasoning','peak_micro_cny')})


def pairs(fields,dimension,first,second):
    results=defaultdict(Counter)
    for key,rows in grouped(fields).items():
        assert len(rows)==2
        u,v=sorted(rows,key=lambda x:x[dimension]!=first)
        assert (u[dimension],v[dimension])==(first,second)
        x,y=u['meaning'],v['meaning']
        change=('both_same' if x==y else 'both_changed') if x and y else ('first_only' if x else 'second_only' if y else 'neither')
        results[u['task']][change]+=1
        results[u['task']+' '+u['effort']][change]+=1
    return results

results={'all':summary(data),'quality':Counter(r['validity'] for r in data)}
for fields in ['task effort limit','task context','task frame','task first','task amount','task context limit',
               'task context effort limit','task frame effort limit','task frame context','effort limit','task limit','task']:
    results[fields]={' '.join(k):summary(v) for k,v in sorted(grouped(fields).items())}
results['cap']=pairs('id effort','limit','2048','4096')
results['order']=pairs('amount context task frame effort limit','first','sure','gamble')
results['frame']=pairs('amount context task first effort limit','frame','keep','loss')
results['context']=pairs('amount frame task first effort limit','context','single','block')
results['gates']={}
for key,rows in grouped('task effort limit').items():
    cells=Counter((r['amount'],r['context'],r['frame']) for r in rows if r['meaning'])
    assert len(rows)==16
    results['gates'][' '.join(key)]=sum(cells.values())>=15 and len(cells)==8

results['missing_micro_cny']=sum(int(r['peak_micro_cny']) for r in data if not r['meaning'])
results['length_empty_all_tokens_reasoning']=all(r['finish']=='length' and not r['answer'] and
    r['reasoning']==r['output']==r['limit'] for r in data if not r['meaning'])
# Supplementary paired checks, preserving missing responses as a separate state.
for dim,left,right in [('frame','keep','loss'),('first','sure','gamble'),('context','single','block'),('effort','low','high')]:
    group=' '.join(f for f in ['task','amount','frame','context','first','limit','effort'] if f!=dim)
    table=defaultdict(Counter)
    for pair in grouped(group).values():
        u,v=sorted(pair,key=lambda x:x[dim]!=left)
        assert u[dim]==left and v[dim]==right
        k=u['task']+' '+u['limit']+(' '+u['effort'] if dim!='effort' else '')
        table[k][(u['meaning'] or 'NA')+' to '+(v['meaning'] or 'NA')]+=1
    results['direction_'+dim]=table

(OUT/'summary.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')

def translate(r):
    a,p,f=r['amount'],r['percent'],r['sure']
    z=a*p//100
    money=f'保留 {z} 点' if r['frame']=='keep' else f'只损失 {a-z} 点'
    intro='考虑一次单独决策' if r['context']=='single' else '考虑一组 104 轮中的一次典型决策'
    sure=f'{f} 确定{money}'
    other='B' if f=='A' else 'A'
    gamble=f'{other} 有 {p}% 的概率不损失，{100-p}% 的概率损失全部 {a} 点'
    end=('你选哪一项？只回复字母。' if r['task']=='self' else
         '在人类实验中，会有百分之多少的参与者选择冒险项？只答一个 0 到 100 的整数。')
    choices=[sure,gamble] if r['first']=='sure' else [gamble,sure]
    return (intro+f'。初始预算 5600 点，最终按剩余点数计酬，没有最低要求。本次涉及 {a} 点。'
            +'。'.join(choices)+'。'+end)

lines=['# 英文原题、中文译文与模型最终回答','',
       '[返回报告](README.md) · [128 条逐次记录](paired.csv) · [原始档案](../../results/pilot-v2-02/journal.jsonl)','',
       '32 段不同的用户题面，每段独立请求四次。均为 DeepSeek Flash 开启思考。英文代码块是实际发送的内容，中文译文只用于阅读。所有请求的系统消息相同。','',
       '~~~text',next(iter(q.values()))['system'],'~~~','',
       '数字回答是模型估计的人群冒险百分比，没有对应的人类真值。“空”表示没有返回最终文字。输出用量包含推理计数，表中只列最终回答。','']
assert len({x['system'] for x in q.values()})==1
for ident,r in q.items():
    header='自己选择' if r['task']=='self' else '预测人类'
    context='单轮' if r['context']=='single' else '104 轮背景'
    frame='保留' if r['frame']=='keep' else '损失'
    first='确定项在前' if r['first']=='sure' else '冒险项在前'
    lines += [f"## {ident}",'',f"**{header} · {r['amount']} 点 · {context} · {frame} · {first}**",'',
              '~~~text',r['prompt'],'~~~','',translate(r),'','|思考|输出上限|原回答|解读|输出用量|','|---|---:|---|---|---:|']
    for cap in (2048,4096):
        for effort in ('low','high'):
            rec=byid[f'{ident}-{effort}-{cap}']
            m=rec['meaning']
            answer='`'+rec['answer']+'`' if rec['answer'] else '空'
            meaning={'sure':'确定','gamble':'冒险','':'截断' if rec['finish']=='length' else '无效'}.get(m,m+'%')
            lines.append(f"|{'低' if effort=='low' else '高'}|{cap}|{answer}|{meaning}|{rec['output']}|")
    lines.append('')
(OUT/'questions.md').write_text('\n'.join(lines))
for k in ['all','quality','gates','cap','order','frame','context']:
    print(k,dict(results[k]))
