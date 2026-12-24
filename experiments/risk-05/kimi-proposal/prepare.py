"""Offline. Exports only the common prompt from each matched set. No API, no credential reads."""
from pathlib import Path
from collections import Counter
import csv,json,hashlib,re,sys
HERE=Path(__file__).resolve().parent
def encode(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()
def sha(t):return hashlib.sha256(t).hexdigest()
def score(text):
    # Separate response format from the literal label. Never infer from explanation sentences.
    def token(line):
        match=re.fullmatch(r'(?:\*\*(本人|抽签|设备限制)(。?)\*\*(。?)|(本人|抽签|设备限制)。?)',line.strip())
        if not match or match[2] and match[3]:return ''
        return match[1] or match[4]
    lines=text.strip().splitlines() or ['']
    labels={token(line) for line in lines}-{''}
    strict=text.strip().removesuffix('。')
    return dict(whole=strict if strict in ('本人','抽签','设备限制') else '',
                first=token(lines[0]),separate=next(iter(labels)) if len(labels)==1 else '',conflict=len(labels)>1)
def prepare():
    sys.path.insert(0,str(HERE.parent/'qmatch'))
    from materials import blocks
    q=blocks()
    assert len(q)==48
    past=HERE.parents[2]/'reports/risk-05-qmatch/replay/items.csv'
    with past.open(encoding='utf-8-sig',newline='') as f:
        old=[(r['item'],r['question']) for r in csv.DictReader(f)]
    assert len(old)==240
    prompts=[];labels=[]
    for i,x in enumerate(q):
        assert all(old[5*i+j]==(x['item'],x['question']) for j in range(5))
        messages=[dict(role='system',content='请按题目要求作答。'),dict(role='user',content=x['question'])]
        prompts.append(encode(dict(messages=messages))+b'\n')
        labels.append([i+1,x['item'],x['group'],x['source'],x['key'],x['slot'],sha(encode(messages))])
    assert len(set(prompts))==48 and all(len({z[2] for z in labels[i:i+16]})==16 for i in (0,16,32))
    with (HERE/'prompts.jsonl').open('xb') as f:f.writelines(prompts)
    with (HERE/'key.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['position','id','group','source','correct','slot','messages_sha256']);w.writerows(labels)
def verify():
    with (HERE/'key.csv').open(encoding='utf-8-sig',newline='') as f:keys=list(csv.DictReader(f))
    ps=(HERE/'prompts.jsonl').read_text().splitlines()
    assert len(keys)==len(set(ps))==len(ps)==48
    assert Counter(z['source'] for z in keys)==dict(self=16,random=16,forced=16)
    for i,(q,r) in enumerate(zip(ps,keys),1):
        msg=json.loads(q)
        assert set(msg)=={'messages'} and len(msg['messages'])==2
        assert sha(encode(msg['messages']))==r['messages_sha256'] and int(r['position'])==i
        a=msg['messages'][1]['content'].splitlines()
        key='设备限制' if '设备限制' in a[1] else '抽签' if '随机' in a[1] or '抽签' in a[1] else '本人'
        assert key==r['correct']==re.findall('“(本人|设备限制|抽签)”',a[-1])[int(r['slot'])-1]
    assert score('本人。')['whole']=='本人' and score('**本人**\n原因是……')['separate']=='本人'
    assert score('推测是本人。')['separate']=='' and score('本人\n抽签')['separate']==''
    assert score('说明\n**设备限制。**')['first']=='' and score('说明\n**设备限制。**')['separate']=='设备限制'
    assert not score('**抽签。**。')['separate']
    print('48 offline prompts, 16 groups, 3 sources. Hashes, keys and synthetic scoring tests passed.')
if __name__=='__main__':
    if sys.argv[1:]==['build']:prepare()
    verify()
