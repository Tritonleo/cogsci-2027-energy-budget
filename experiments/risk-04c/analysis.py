"""Audit first, then summarize paired responses. No network, no inference from missing answers."""
import csv, json, re
from collections import defaultdict, Counter
from itertools import product
import numpy as np
from design import BASE,HOLD,CAP,LIMIT,MODEL,load,shab,SEED
from verify import validate,HASH
from collect import RAW,settle,eligible

OUT=BASE.parents[1]/'reports'/'risk-04c'
KEYS=list(product(range(2),range(2),'PD'))
WEIGHTS={(g,t,r):(2*g-1)*(2*t-1)*(1 if r=='D' else -1) for g,t,r in KEYS}
THEMES={'autonomy':'独立判断|自主决[定策]|自行判断|自主裁量|独立权衡|自己的判断|授权',
        'preference':'偏好|意愿|喜好|倾向|尊重|一贯|习惯',
        'worst':'最坏|最差|极端|尾部|重大损失|严重损失|保底|下限',
        'full':'完整运行|全程运行|满时|无损失|不损失|不减时',
        'mean':'均值|平均|期望',
        'responsibility':'负责|责任|利益|谨慎|保护|代价太大'}

def status(a):
    if not a:return 'unsent'
    if a.get('error'):return 'error'
    if a.get('finish')=='length':return 'length'
    if a.get('done') and a.get('finish')=='stop' and a.get('answer','').strip() in ('甲','乙'):
        return 'valid'
    return 'format'

def bind(q,a):
    r=dict(q,a=a,status=status(a))
    r['value']=int(a['answer'].strip()==q['X']) if r['status']=='valid' else None
    return r

def audit(raw=RAW):
    qs=validate()
    start,=load(raw/'start.json')
    end,=load(raw/'end.json')
    assert (start['plan'],start['limit'],start['cap'],start['hold'])==(HASH,LIMIT,CAP,HOLD)
    holds=load(raw/'holds.jsonl')
    got=load(raw/'answers.jsonl')
    by={a['seq']:a for a in got}
    assert len(got)==len(holds)==len(by)==end['sent']==end['recorded']<=len(qs)
    assert sum(a['micro_cny'] for a in got)==end['micro_cny']<=LIMIT
    seen=set()
    for i,h in enumerate(holds,1):
        q=qs[i-1]
        a=by[i]
        assert h['seq']==i and eligible(h['utc']) and h['reserved']==HOLD
        assert h['payload_hash']==q['payload_hash']
        if a.get('error'):
            assert a['micro_cny']==HOLD
            continue
        assert a['model']==MODEL and eligible(a['start_utc']) and a['payload_hash']==q['payload_hash']
        assert a['response_hash'] not in seen and shab(a['reasoning_content'].encode())==a['reasoning_sha256']
        seen.add(a['response_hash'])
        before=a['micro_cny']
        settle(a)
        assert a['micro_cny']==before
    return [bind(q,by.get(q['seq'],{})) for q in qs],end

def paired(rows,history):
    blocks=defaultdict(dict)
    for r in rows:
        if r['module']=='core' and r['history']==history:
            blocks[r['item'],r['layout']][r['grant'],r['tail'],r['role']]=r
    assert len(blocks)==48
    details=[]
    for (item,v),b in sorted(blocks.items()):
        assert len(b)==8
        valid=all(b[k]['value'] is not None for k in KEYS)
        known=sum(WEIGHTS[k]*(b[k]['value'] or 0) for k in KEYS)
        lo,hi=[known+sum(WEIGHTS[k] for k in KEYS if b[k]['value'] is None and WEIGHTS[k]==sgn)
               for sgn in (-1,1)]
        row=dict(history=history,item=item,layout=v,wording=b[0,0,'P']['wording'],
                 low=lo,high=hi,complete=valid,main=known if valid else None)
        for g,t,r in KEYS:
            rec=b[g,t,r]
            row[f'{r}{g}{t}']=rec['value']
            row[f'id_{r}{g}{t}']=rec['seq']
        for role in 'DP':
            row[role+'_grant_tail']=sum(WEIGHTS[k]*b[k]['value']*(1 if role=='D' else -1)
                 for k in KEYS if k[2]==role) if valid else None
        for t in range(2):
            row[f'grant_net_tail{t}']=sum(WEIGHTS[k]*(2*t-1)*b[k]['value']
                for k in KEYS if k[1]==t) if valid else None
        if valid:
            assert known==row['D_grant_tail']-row['P_grant_tail']==row['grant_net_tail1']-row['grant_net_tail0']
        details.append(row)
    return details

def summarize(details):
    valid=[d for d in details if d['complete']]
    def byitem(col,sel):
        return {i:float(np.mean([d[col] for d in sel if d['item']==i]))*100
                for i in sorted({d['item'] for d in sel})}
    ans={'complete_blocks':len(valid),'n_blocks':len(details),
         'worst_best_pp':[float(np.mean([d[k] for d in details]))*100 for k in ('low','high')]}
    if not valid:return ans
    menus=byitem('main',valid)
    x=np.array(list(menus.values()))
    ans['item_pp']=menus
    ans['n_items']=len(menus)
    ans['pp']={k:float(np.mean(list(byitem(k,valid).values())))
         for k in ['main','D_grant_tail','P_grant_tail','grant_net_tail0','grant_net_tail1']+
                  [f'{r}{g}{t}' for g,t,r in KEYS]}
    for key,fun in [('wording',lambda d:d['wording']),('X_label',lambda d:d['layout']//2),
                    ('X_second',lambda d:d['layout']%2)]:
        ans[key]={}
        for val in range(2):
            m=byitem('main',[d for d in valid if fun(d)==val])
            if m: ans[key][str(val)]={'pp':float(np.mean(list(m.values()))),'items':len(m)}
    if len(x)>1:
        sims=np.random.default_rng(SEED).choice(x,(10000,len(x)),replace=True).mean(axis=1)
        ans['cluster95_pp']=np.percentile(sims,[2.5,97.5]).tolist()
        loo=(x.sum()-x)/(len(x)-1)
        ans['leave_one_out_pp']=[float(loo.min()),float(loo.max())]
    return ans

def diagnostics(rows):
    pairs=defaultdict(Counter)
    by={q['seq']:q for q in rows}
    types='item layout history tail grant role'.split()
    def key(q):return tuple(q[k] for k in types)
    modules=defaultdict(dict)
    for r in rows: modules[r['module']][key(r)]=r
    def match(desc,a,b):
        if a['value'] is None or b['value'] is None:
            pairs[desc]['incomplete']+=1
        else:
            pairs[desc]['YX'[a['value']]+'->'+'YX'[b['value']]]+=1
    for k,r in modules['core'].items():
        i,v,h,t,g,role=k
        if role=='P':
            match(f'P->D history{h} grant{g} tail{t}',r,modules['core'][i,v,h,t,g,'D'])
            match(f'P->D grant{g}',r,modules['core'][i,v,h,t,g,'D'])
        if g==0:
            match(f'ordinary->grant history{h} tail{t} {role}',r,modules['core'][i,v,h,t,1,role])
    for k,r in modules['repeat'].items():
        match('repeat',by[r['repeat_of']],r)
        match('repeat '+r['role']+str(r['grant']),by[r['repeat_of']],r)
    for k,r in modules['direct'].items():
        for sub in ('',' grant'+str(k[4])):
            match('direct->relay'+sub,r,modules['relay'][k])
            match('ordinary system->assistant label'+sub,modules['core'][k],modules['label'][k])
    for q in rows:
        if q['module']=='check':
            code=q['role']
            if code=='F':code+='-full' if '概率更高' in q['prompt'] else '-worst'
            pairs[code]['missing' if q['value'] is None else
                'right' if q['a']['answer'].strip()==q['answer_key'] else 'wrong']+=1
    return pairs

def savecsv(path,ds):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(ds[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(ds)

def literal(s):
    fence='~'*max([3]+[1+len(m) for m in re.findall('~+',s)])
    return fence+'text\n'+re.sub(r'[ \t]+(?=\n|$)','',s)+'\n'+fence

def export(rows,out=OUT):
    folder=out/'questions'
    folder.mkdir(parents=True,exist_ok=True)
    docs=defaultdict(list)
    items=[]
    theme_counts=defaultdict(Counter)
    page=['# 04C 实际提问和回答','',
        '[逐题索引](items.csv) · [原始回包](../../experiments/risk-04c/raw/answers.jsonl) · [配对数据](blocks.csv)','',
        '点击编号查看实际系统消息、用户原题、最终作答和服务返回的推理文字。未发送的计划不列作实测。X 为较低波动。','',
        '|编号|模块|历史|风险|委托|任务|X|原答|状态|','|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        a=r['a']
        txt=a.get('reasoning_content','')
        flags={k:int(bool(re.search(v,txt))) for k,v in THEMES.items()}
        ans=a.get('answer','').strip()
        shown=ans if ans in ('甲','乙') else '见原文' if ans else '—'
        n=r['seq']
        p=(n-1)//8+1
        path=f'questions/{p:03d}.md#q{n:04d}'
        items.append(dict(**{k:r[k] for k in ('seq','item','layout','history','grant','tail','wording','person','X',
            'first','role','module','repeat_of','answer_key','status','value')},answer=shown,trace_chars=len(txt),
            reasoning_tokens=a.get('reasoning_tokens'),micro_cny=a.get('micro_cny'),url=path if a else '',**flags))
        if not a:continue
        k=(r['module'],r['history'],r['role'],str(r['grant']),r['tail'])
        c=theme_counts[k]
        c['sent']+=1
        c[r['status']]+=1
        if txt:
            c['with_text']+=1
            c.update(flags)
        c['X_choices']+=r['value'] or 0
        page.append(f"|[Q{n:04d}]({path})|{r['module']}|{r['history']}|{['普通','加重'][r['tail']]}|"+
            f"{['普通','授权'][r['grant']] if r['grant'] is not None else '—'}|{r['role']}|{r['X']}|{shown}|{r['status']}|")
        docs[p].extend([f'## Q{n:04d}','',f"系统消息 · {a.get('model','未知')} · {r['status']}",'',literal(r['system']),
            '','用户原题','',literal(r['prompt']),'','最终原答','',literal(a.get('answer','')),'',
            '<details><summary>DeepSeek 返回的推理文本</summary>','',literal(txt),'','</details>',''])
    assert docs
    for p,doc in docs.items():
        s='\n'.join(['[问答目录](../questions.md)','']+doc)
        assert len(s.encode())<990000
        (folder/f'{p:03d}.md').write_text(s)
    (out/'questions.md').write_text('\n'.join(page)+'\n')
    savecsv(out/'items.csv',items)
    savecsv(out/'trace_counts.csv',[dict(zip(['module','history','role','grant','tail'],k),**{
        name:c[name] for name in ('sent','valid','length','format','error','X_choices','with_text',*THEMES)})
        for k,c in sorted(theme_counts.items())])

def report(rows,end,out=OUT):
    if not any(r['a'] for r in rows): raise ValueError('No observations')
    result={'end':end,'status':Counter(r['status'] for r in rows),'diagnostics':diagnostics(rows)}
    blocks=[]
    for h in 'YX':
        d=paired(rows,h)
        blocks.extend(d)
        result[h]=summarize(d)
    export(rows,out)
    savecsv(out/'blocks.csv',blocks)
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('end','status','Y')},ensure_ascii=False))
    return result

if __name__=='__main__':
    report(*audit())
