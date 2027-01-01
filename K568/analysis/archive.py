"""Check the restricted records independently against the frozen plan. No network."""
from pathlib import Path
import sys,os
HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME/'protocol'))
from batch import *
from collect import R,parse,HOLD,CAP,open_window
import gzip
from datetime import datetime
from collections import defaultdict
def save(folder,name,rs):
    rs=list(rs)
    with (folder/(name+'.csv')).open('x',newline='',encoding='utf-8-sig')as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
def check_private():
    full=verify();events=jrows(R/'ledger.jsonl')
    check(events[0]['event']=='start' and events[-1]['event']=='end')
    check(events[0]['protocol']==sha((P/'freeze.sha256').read_bytes()))
    ok={};sent={};un={};seen=set();pending=set();last=None;peak=total=cost=0
    for ev in events[1:-1]:
        n=ev['index'];j,body,q=full[n-1];t=ev['time']
        if ev['event']=='reserve':
            check(n==len(sent)+1 and open_window(t) and ev['hold']==HOLD and all(ev[k]==v for k,v in j.items()))
            check(n not in (2,85,169,377) or not pending)
            if last:check((datetime.fromisoformat(t)-datetime.fromisoformat(last)).total_seconds()>=3.195)
            last=t;pending.add(n);sent[n]=ev;total+=HOLD;peak=max(total,peak)
            check(total<=CAP and len(pending)<=4)
        elif ev['event']=='settle':
            check(n in pending and ev['receipt'] not in seen)
            seen.add(ev['receipt']);pending.remove(n)
            raw=(R/f'{n:04}.sse.gz').read_bytes()
            check(ev['raw_sha']==sha(raw))
            a=parse(gzip.decompress(raw));check(all(a[k]==ev[k]for k in a))
            check(ev['upper']==ev['input']+4*ev['output'])
            check(ev['estimate_e8']==100*(ev['input']-ev['cached'])+2*ev['cached']+400*ev['output'])
            ok[n]=ev;cost+=ev['estimate_e8'];total+=ev['upper']-HOLD
        else:
            check(n in pending and ev['event']=='unsettled');un[n]=ev
    end=events[-1]
    check(len(sent)==end['issued'] and len(ok)==end['settled'] and cost==end['estimate_e8'] and total==end['upper'] and peak==end['peak'] and set(un)==pending)
    return full,events,ok,sent,un
def export(folder):
    full,events,ok,sent,un=check_private()
    fam={z['group']:z for z in json.loads((I/'t1_sets.json').read_bytes())}
    data=[];detail=[]
    for j,body,q in full:
        i=j['index'];r=ok.get(i,{});start=sent.get(i,{});unknown=un.get(i,{})
        state=('unissued' if not start else ('unsettled'if unknown else (r['issue']or 'valid')))
        match=r.get('answer','').strip() if state=='valid'else ''
        raw=r.get('answer','')
        if len(raw)>256 or re.search('sk-|@|https?://|[0-9]{10,}',raw):raw='[private-invalid]'
        fact=q['kind']=='fact';group=q['group'];g=fam.get(group)
        x=q.get('Xlabel','')
        z=dict(index=i,test=1 if g else 2,group=group,stratum=g['family']if g else ('N02' if ((int(group[1:])-1)+(int(group[1:])-1)//4)%2==0 else 'N04'),Q_unchanged=g['Q_unchanged']if g else '',id=j['id'],rep=j['rep'],kind=q['kind'],arm=q.get('arm',''),A=q.get('A',''),B=q.get('B',''),h=q['h'],o=q['o'],target=q['target'],first=q['first'],form=q['form'],Xlabel=x,Xfirst=('' if fact else int(q['form']in 'AB')),key=q['key'],state=state,finish=r.get('finish',''),answer=raw,response=('' if fact or not match else 'X' if match==x else 'Y'),fact_correct=int(match==q['key'])if fact else '',body_sha=j['body_sha'])
        if not g:check(z['stratum']==json.loads((I/'braid.json').read_bytes())[int(group[1:])-1]['template'])
        data.append(z)
        detail.append(dict(index=i,id=j['id'],rep=j['rep'],state=state,start_BJT=start.get('time',''),end_BJT=(r or unknown).get('time',''),error=unknown.get('error',''),http=unknown.get('http',''),prompt=r.get('input',''),cached=r.get('cached',''),completion=r.get('output',''),reasoning=r.get('thinking',''),estimate_cny=f"{r['estimate_e8']/1e8:.8f}" if r else '',upper_cny=f"{(r['upper']if r else HOLD if start else 0)/1e6:.6f}"))
    folder.mkdir(mode=0o700,exist_ok=False)
    save(folder,'answers',data);save(folder,'costs',detail)
    save(folder,'questions_answers',({**z,'system':q['messages'][0]['content'],'prompt':q['messages'][1]['content']}for z,(_,_,q) in zip(data,full)))
    summary=dict(events[-1],start=events[0]['time'],first_send=sent.get(1,{}).get('time'),unissued=568-len(sent),unsettled=len(un),states=Counter(z['state']for z in data),model='deepseek-flash',ledger_sha=sha((R/'ledger.jsonl').read_bytes()),prompt=sum(r['input']for r in ok.values()),completion=sum(r['output']for r in ok.values()),reasoning=sum(r['thinking']for r in ok.values()),cached=sum(r['cached']for r in ok.values()))
    (folder/'completion.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
if __name__=='__main__':export(HOME/'results')
