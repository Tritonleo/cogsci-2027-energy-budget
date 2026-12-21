"""Companion diagnostics. Read only an archived run, never used by the collector."""
import csv, re, collections, statistics as st
from datetime import datetime
import numpy as np
from analysis import audit, OUT, savecsv, THEMES, paired, summarize
from design import BASE, load, LIMIT,HOLD
from collect import RAW

def detail(rows):
    def groups(fields):
        d=collections.defaultdict(list)
        for r in rows:
            if r['module']=='core': d[tuple(r[k] for k in fields)].append(r)
        return sorted(d.items())
    out=[]
    for cols in [(),('item',),('q',),('m',),('first',),('X',),('layout',),('wording',),('person',)]:
        for k,sel in groups(('history','role','grant','tail')+cols):
            good=[r for r in sel if r['value'] is not None]
            tab=collections.Counter(r['status'] for r in sel)
            out.append(dict(history=k[0],role=k[1],grant=k[2],tail=k[3],split=cols[0] if cols else 'all',
              group=k[4] if cols else 'all',planned=len(sel),valid=len(good),X=sum(q['value'] for q in good),
              Y=sum(1-q['value'] for q in good),cut=tab['length'],bad_format=tab['format'],error=tab['error'],
              unsent=tab['unsent']))
    savecsv(OUT/'slices.csv',out)
    for hist in 'YX':
        valid=paired(rows,hist)
        summary=summarize(valid)
        print(hist,summary)
        # Grants matched exactly; include simultaneous and opposing directional changes.
        table={}
        for t in [0,1]:
            for b in valid:
                def shift(r):
                    a,c=[b[f'{r}{g}{t}'] for g in (0,1)]
                    return '?' if a is None or c is None else 'YX'[a]+'YX'[c]
                table.setdefault(t,collections.Counter())[shift('P'),shift('D')]+=1
        print('Grant transitions P,D',table)
    print('All cells')
    for a in out[:16]:print(*[a[k] for k in ('history','role','grant','tail','valid','X','cut','unsent')])
    return out

def reliability(rows):
    output=[]
    core=[q for q in rows if q['module']=='core']
    for feature in ['history','grant','role','tail']:
        keys=[k for k in ['item','layout','history','grant','role','tail'] if k!=feature]
        groups=collections.defaultdict(list)
        for r in core:groups[tuple(r[k] for k in keys)].append(r)
        for k,pair in groups.items():
            assert len(pair)==2
            a,b=sorted(pair,key=lambda r:r[feature],reverse=feature=='role')
            x='?' if a['value'] is None else 'YX'[a['value']]
            y='?' if b['value'] is None else 'YX'[b['value']]
            output.append(dict(feature=feature,item=a['item'],layout=a['layout'],history=a['history'],grant=a['grant'],
                role=a['role'],tail=a['tail'],wording=a['wording'],first=a['first'],X=a['X'],seq1=a['seq'],
                seq2=b['seq'],condition1=a[feature],condition2=b[feature],first_out=x,second_out=y,transition=x+y))
    savecsv(OUT/'paired_changes.csv',output)
    return output

def traces(rows):
    # Exploratory: presence, first match and last quarter. No implicit motive coding.
    out=[]
    for r in rows:
        a=r['a']
        s=a.get('reasoning_content','')
        if not s:continue
        row={k:r[k] for k in ['seq','module','history','role','grant','tail','value','status']}
        row.update(chars=len(s),tokens=a.get('reasoning_tokens'))
        positions={}
        for k,v in THEMES.items():
            m=re.search(v,s)
            if m:positions[k]=m.start()
            row[k+'_position']=m.start() if m else None
            row[k+'_late']=int(bool(re.search(v,s[3*len(s)//4:])))
        row['earliest']=min(positions,key=positions.get) if positions else None
        row['verbatim_instruction']=int(r['prompt'].splitlines()[-2] in s)
        out.append(row)
    if out:savecsv(OUT/'trace_position.csv',out)
    for h in 'YX':
        for role in 'PD':
            for g in range(2):
                sel=[r for r in out if (r['module'],r['history'],r['role'],r['grant'])==('core',h,role,g)]
                if not sel: continue
                print(h,role,g,len(sel),round(st.median(r['chars'] for r in sel)),[sum(r[k+'_position'] is not None for r in sel) for k in THEMES],[sum(r[k+'_late'] for r in sel) for k in THEMES])
    return out

def accounts(rows,end):
    actual=[r['a'] for r in rows if r['a']]
    checks=collections.Counter(a.get('model') for a in actual)
    print('RUN',end,checks)
    print('CHARGES',[sum(a.get(k) or 0 for a in actual) for k in ['prompt_tokens','cache_hit_tokens','completion_tokens','reasoning_tokens','micro_cny']])
    print('with text',sum(bool(a.get('reasoning_content')) for a in actual),'rates',collections.Counter(a.get('rate') for a in actual))
    print('Start',load(RAW/'start.json')[0]['utc'])
    for a in actual:
        if not a.get('error'):
            hit=a.get('cache_hit_tokens') or 0
            assert a['micro_cny']==((a['prompt_tokens']-hit)*100+hit*2+400*a['completion_tokens']+99)//100
    assert end['micro_cny']<=LIMIT

if __name__=='__main__':
    rows,end=audit()
    accounts(rows,end)
    detail(rows)
    reliability(rows)
    traces(rows)
