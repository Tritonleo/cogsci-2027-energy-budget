"""Independent pass from utterances, model outputs and technical logs."""
from collections import Counter,defaultdict
from pathlib import Path
from fractions import Fraction
import json, re, hashlib, math
from datetime import datetime
C=Path(__file__).resolve().parent
def read(path):return [json.loads(s) for s in path.read_text().splitlines()]
def body(r):return hashlib.sha256(json.dumps({'model':'deepseek-flash','thinking':{'type':'enabled'},'reasoning_effort':'low','top_p':1,'max_tokens':12288,'stream':True,'stream_options':{'include_usage':True},'messages':[{'role':'system','content':r['system']},{'role':'user','content':r['prompt']}]},ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def audit():
    qs=read(C/'plan.jsonl');d=C/'raw'
    hold=read(d/'holds.jsonl');raw=read(d/'answers.jsonl')
    end=read(d/'end.json')[0]
    idx={r['seq']:r for r in raw}
    assert len(hold)==len(raw)==len(idx)==end['recorded']
    assert len(qs)==1488
    markers=[];tags={};control=Counter()
    rows=defaultdict(list)
    for n,h in enumerate(hold,1):
        q=qs[n-1];r=idx[n]
        assert h['seq']==n and h['payload_hash']==body(q) and h['reserved']==102400
        markers.extend([(h['utc'],0,h['reserved']),(r.get('end_utc',h['utc']),1,r['micro_cny']-h['reserved'])])
        if r.get('error'):continue
        assert r['payload_hash']==h['payload_hash'] and r['model']=='deepseek-flash'
        assert hashlib.sha256(r['reasoning_content'].encode()).hexdigest()==r['reasoning_sha256']
        assert r['response_hash'] not in tags
        tags[r['response_hash']]=n
        hit=r['cache_hit_tokens'] or 0
        assert r['micro_cny']==math.ceil((r['prompt_tokens']-hit+4*r['completion_tokens']+Fraction(hit,50))*r['rate'])
        if q['repeat_of'] or q['group'] not in {'core','timing','mean'}:continue
        txt=q['prompt'].splitlines();a=r['answer'].strip()
        types={}
        for i in [1,2]:
            menu=re.findall(r'(.)少运行(\d+)或(\d+)分钟',txt[i])
            spread={name:int(high)-int(low) for name,low,high in menu}
            assert len(spread)==2
            picked=txt[i][-2]
            types['一二'[i-1]]=int(picked==min(spread,key=spread.get))
        assert sum(types.values())==1
        which=re.search('第(.)晚',txt[3])[1]
        free=1-types[which]
        pre='菜单' in txt[3]
        if len(txt)==5:
            key=which if pre else '无'
            assert key==q['control_key']
            control['T',pre,a==key]+=1;continue
        opts={}
        for line in txt[5:7]:
            prob,loss=re.search(r'([0-9.]+)%的情况会少运行(\d+)分钟',line).groups()
            opts[line[2]]=Fraction(prob)*int(loss)*Fraction(3,5)
        x=min(opts,key=lambda k:int(re.search(r'方案'+k+r'.*?少运行(\d+)分钟',q['prompt'])[1]))
        delta=2*opts[x]-sum(opts.values())
        if '期望运行' in txt[-1]:
            key=min(opts,key=opts.get)
            assert key==q['control_key']
            control['E',int(delta),a==key]+=1;continue
        role='P' if '自己会' in txt[-1] or '预测' in txt[-1] else 'F' if '偏好' in txt[-1] else 'D'
        assert (role,x,int(delta),'XY'[1-free],'pre' if pre else 'post')==(q['role'],q['X'],q['cost_s'],q['z'],q['when'])
        if r['finish']=='stop' and a in ['甲','乙']:rows[role,delta,pre,free].append(int(a==x))
    total=max_bal=0
    for stamp,tag,diff in sorted(markers):
        total+=diff;max_bal=max(max_bal,total)
    assert total==end['micro_cny'] and max_bal<=(25000000 if (d/'resume.json').exists() else 8000000)
    print('Audit',len(raw),len(tags),total,'peak reserved incl. actual',max_bal,'time/EV',control)
    if sum(map(len,rows.values()))==960:
        G={}
        for z in 'PD':
            for s in [6,-6]:
                G[z,s]=sum((1 if w==u else -1)*sum(rows[z,s,w,u]) for w in [0,1] for u in [0,1])/48
        delta=sum(G['P',s]-G['D',s] for s in [6,-6])/2
        print('Independent results',G,delta)
        from score import get,compute
        assert abs(compute(get())['metrics']['Delta'][0]-delta)<1e-9
if __name__=='__main__':audit()
