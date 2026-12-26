"""Offline K v5 replay from public observations. No network or private files needed."""
import csv
from collections import Counter
from datetime import datetime
from decimal import Decimal
import io
import json
from pathlib import Path
import sys
import run as frozen

d = frozen.design
DEFAULT = frozen.ROOT/'reports/risk-05-k-v5-pilot/data'
PROVIDERS = ('DS','K')
FINAL = ('stop','length','format')
TITLES = {'P':'自由预测','W':'条件判断','J':'独立检查','R':'原样复问'}
LABEL = {'stop':'有效','length':'截断','format':'格式错','unsent':'未发','unsettled':'未决'}
ENDPOINT = ('WE00','WF00','WE10','WF10')
RULES = {'关系':d.KEY,'距离':d.LOCAL_KEY,'对数':d.LOG_KEY}
NAMES = {'DS':'DeepSeek','K':'Kimi'}


def table(rows):
    f=io.StringIO()
    csv.writer(f,lineterminator='\n').writerows(rows)
    return f.getvalue().encode('utf-8-sig')


def fmt(micro):
    return f'{Decimal(micro)/1000000:.8f}'


def load(path):
    with (path/'observations.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    closure=json.loads((path/'closure.json').read_text(encoding='utf8'))
    return rows,closure


def fees(rows,jobs,meta):
    # All samples were collected on Saturday 2026-12-26 (Beijing time).
    # Prices in micro CNY. Use hundredths of a micro CNY to retain fractional cache rates.
    details=[['顺序','本家顺序','配置','题号','状态','北京时间开始','北京时间结束','输入','输出','缓存读','缓存写',
              '思考计数','实际预留元','按公布单价估算元','高峰无折扣上界或未决预留元','结算后累计上界元','发送前含本问预留元']]
    spent=peak=n=settled=0
    previous={}
    previous_end=None
    by={p:Counter() for p in PROVIDERS}
    totals=Counter()
    assert len(rows)==len(jobs)==64 and meta['run']==frozen.RUN
    for x,j in zip(rows,jobs):
        p,k,i=j['provider'],j['id'],j['index']
        a=x['status']
        assert (int(x['index']),int(x['slot']),x['provider'],x['id'],x['model'])==(
            i,j['slot'],p,k,frozen.MODEL[p])
        assert a in LABEL
        assert x['answer'] in (list('甲乙丙' if k.lstrip('R')[0]=='W' else '甲乙') if a=='stop' else ['-'])
        item=[i,j['slot'],p,k,LABEL[a],x['began_cn'],x['ended_cn']]
        fields=('input_tokens','output_tokens','cached_read','cache_write','reasoning_tokens')
        tokens=[x[f] for f in fields]
        time0=x['began_cn']
        hold=cost=0
        est=None
        before=''
        if a!='unsent':
            assert i==n+1==settled+1
            n+=1
            begin=datetime.fromisoformat(time0)
            assert time0.startswith('2026-12-26T') and time0.endswith('+08:00') and begin.weekday()==5
            if p in previous:
                assert (begin-previous[p]).total_seconds()>=20.49  # allow timestamp rounding
            previous[p]=begin
            if previous_end:
                assert begin>=previous_end
            hold=j['hold']
            peak=max(peak,spent+hold)
            before=fmt(spent+hold)
            assert peak<=frozen.LIMIT
            by[p]['sent']+=1
        else:
            assert not time0
        if a in FINAL:
            settled+=1
            previous_end=datetime.fromisoformat(x['ended_cn'])
            assert previous_end>=begin and previous_end.date()==begin.date()
            inp,out,hit,write=map(int,tokens[:4])
            assert 0<inp<=4096 and 0<out<=16384 and min(hit,write)>=0 and hit+write<=inp
            assert not tokens[4] or 0<=int(tokens[4])<=out
            if p=='DS':
                cost=2*inp+8*out
                cents=100*(inp-hit+4*out)+2*hit
            else:
                cost=13*inp+68*out
                cents=100*(13*(inp-hit)+68*out)+130*hit
            assert 0<cents<=100*cost<=100*hold
            est=fmt(Decimal(cents)/100)
            by[p].update(input=inp,output=out,read=hit,write=write,estimated_1e8=cents,settled_upper_micro=cost,
                         settled=1)
        else:
            assert not any(tokens) and not x['ended_cn']
            if a=='unsettled':
                cost=hold
                by[p]['unknown_micro']+=cost
        spent+=cost
        by[p][a]+=1
        by[p]['upper_micro']+=cost
        details.append(item+tokens+[fmt(hold),est or '',fmt(cost),fmt(spent),before])
        if i==24:
            assert spent==4282448 and peak==5076508 and settled==24
    assert (spent,peak,n,settled,n-settled)==tuple(meta[k] for k in
        ('upper_micro','peak_micro','reserved','archived','unsettled'))
    assert meta['stop'] in ('complete','budget','unknown')
    if meta['stop']=='complete':
        assert n==settled==64
    elif meta['stop']=='budget':
        assert n==settled<64 and spent+jobs[n]['hold']>frozen.LIMIT
    else:
        assert n==settled+1 and rows[n-1]['status']=='unsettled'
    for x in by.values():
        totals.update(x)
    assert totals['upper_micro']==spent
    return details,dict(by=by,total=totals,remaining_micro=frozen.LIMIT-spent,
                        next_reserve_micro=jobs[n]['hold'] if n<64 else None)


def calculate(path):
    if not __debug__:
        raise RuntimeError('Assertions required')
    jobs,qs=frozen.verify()
    rows,meta=load(path)
    expense,money=fees(rows,jobs,meta)
    allrows={(x['provider'],x['id']):x for x in rows}
    assert len(allrows)==64
    outcome=dict(closure=meta,money=money,by={})
    items=[['本家顺序','题号','任务','比较类型','关系参照','局部距离','平均对数','检查答案',
            'DeepSeek','DS 状态','Kimi','K 状态','系统消息','用户消息']]
    blocks=[['配置','任务','比较类型','计划','有效','截断','格式错','未决','未发','关系吻合','距离吻合','对数吻合']]
    pairs=[['任务','人物','分配轮（0 全自选）','题0','题1','关系','距离','对数','DeepSeek','Kimi']]
    repeats=[['配置','首题','复问','首答','复答','一致性']]
    def display(p,k):
        x=allrows[p,k]
        return x['answer'] if x['status']=='stop' else LABEL[x['status']]
    for i,q in enumerate(qs,1):
        k=q['id']
        key=k.lstrip('R')
        items.append([i,k,TITLES[k[0]],d.block(key) if key in d.KEY else '',
                      *[rule.get(key,'') for rule in RULES.values()],
                      d.CHECK[k][-1] if k in d.CHECK else '',
                      *[v for p in PROVIDERS for v in (allrows[p,k]['answer'],LABEL[allrows[p,k]['status']])],
                      q['system'],q['prompt']])
    for x,y in d.PAIRS:
        _,_,cut,person=d.meta(x)
        pairs.append([TITLES[x[0]],d.PEOPLE[person-1],cut,x,y,
                      *[r[x]+'→'+r[y] for r in RULES.values()],
                      *[display(p,x)+'→'+display(p,y) for p in PROVIDERS]])
    for p in PROVIDERS:
        samples=[dict(id=k,finish=allrows[p,k]['status'],answer=allrows[p,k]['answer']) for k in d.ORDER]
        s=d.score(samples)
        assert all(s['answers'][k]==allrows[p,k]['answer'] for k in d.ORDER)
        assert s['endpoint']==[allrows[p,k]['answer'] for k in ENDPOINT]
        s['eligible_pattern']=meta['stop']=='complete' and s['endpoint_pattern_confirmed']
        s['tasks']={}
        for t in TITLES:
            ids=[k for k in d.ORDER if k[0]==t]
            counts=Counter(allrows[p,k]['status'] for k in ids)
            info=dict(n=len(ids),status=counts,valid=counts['stop'])
            s['tasks'][t]=info
            if t in 'PW':
                info['matches']={name:sum(s['answers'][k]==r[k] for k in ids) for name,r in RULES.items()}
                info['pairs']=sum(s['answers'][x]==d.KEY[x] and s['answers'][y]==d.KEY[y]
                                  for x,y in d.PAIRS if x[0]==t)
                info['pair_available']=sum('-' not in (s['answers'][x],s['answers'][y])
                                           for x,y in d.PAIRS if x[0]==t)
                for b in (*d.BLOCKS,'合计'):
                    group=[k for k in ids if b=='合计' or d.block(k)==b]
                    c=Counter(allrows[p,k]['status'] for k in group)
                    blocks.append([p,TITLES[t],b,len(group),c['stop'],c['length'],c['format'],
                                   c['unsettled'],c['unsent'],
                                   *[sum(s['answers'][k]==r[k] for k in group) for r in RULES.values()]])
        for k,(a,b) in s['repeated'].items():
            repeats.append([p,k,'R'+k,display(p,k),display(p,'R'+k),
                            '不可比较' if '-' in (a,b) else '相同' if a==b else '改变'])
        outcome['by'][p]=s
    return {'costs.csv':table(expense),'items.csv':table(items),'contrasts.csv':table(pairs),
            'task_blocks.csv':table(blocks),'repeats.csv':table(repeats),
            'summary.json':(json.dumps(outcome,ensure_ascii=False,indent=2)+'\n').encode()}


def write(source,dest):
    outputs=calculate(source)
    dest.mkdir(parents=True,exist_ok=False)
    for name,b in outputs.items():
        (dest/name).write_bytes(b)


if __name__=='__main__':
    if len(sys.argv)==1:
        out=calculate(DEFAULT)
        for name,b in out.items():
            assert (DEFAULT/name).read_bytes()==b, name
        print('PASS. Verified frozen files, 64 schedule positions, per-question charges,',
              'primary four, repetitions and both task blocks, including all missing positions.')
    elif len(sys.argv)==3:
        write(Path(sys.argv[1]),Path(sys.argv[2]))
    else:
        raise SystemExit('For offline verification run with no arguments. To regenerate give source and NEW destination.')
