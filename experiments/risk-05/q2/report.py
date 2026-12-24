"""Reconstruct the pilot from the released final-answer categories. Entirely local."""
from pathlib import Path
import json,csv,argparse
from audit import crosscheck, inspect
from protocol import verify
from score_q2 import scores

def write_json(path,body):
    with path.open('x',encoding='utf-8') as f:
        json.dump(body,f,indent=2,ensure_ascii=False)
        f.write('\n')

def write_csv(path,rows):
    with path.open('x',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def pairs(rows):
    pos={r['ticket']:r for r in rows}
    idx={(r['group'],r['cell'],r['role'],r['source'],r['history']):r
         for r in rows if r['kind']=='core'}
    assert len(idx)==896
    out=[]
    def put(t,a,b,col):
        assert a['group']==b['group'] and a['cell']==b['cell']
        if a['valid'] and b['valid']:
            v=b[col]-a[col]
            change=int(a['result']!=b['result'])
        else:
            v=change=''
        out.append(dict(group=a['group'],cell=a['cell'],role=b['role'],source=b['source'],
                history=b['history'],comparison=t,start=a['ticket'],end=b['ticket'],
                earlier=a['result'],later=b['result'],metric=col,delta=v,changed=change))
    for (g,c,r,s,h),b in idx.items():
        if h=='H':
            put('L_to_H',idx[g,c,r,s,'L'],b,'high_var')
        if s in ('random','forced'):
            put(s+'_to_self',b,idx[g,c,r,'self',h],'matched')
        if s=='forced':
            put('forced_to_random',b,idx[g,c,r,'random',h],'matched')
        if s!='none':
            put('none_to_'+s,idx[g,c,r,'none',''],b,'high_var')
        if r=='D':
            put('P_to_D',idx[g,c,'P',s,h],b,'high_mean')
    for b in rows:
        if b['kind']=='repeat':
            put('identical',pos[b['repeat_of']],b,'high_var')
    assert len(out)==384+768+768+448+128
    return out

def generate(answers,out):
    plan=verify()
    summary=scores(answers)
    qc=crosscheck(answers,summary)
    records=[]
    for p in plan:
        a=inspect(p)
        y=answers[p['ticket']]
        valid=y in ('甲','乙')
        def label(key):
            return int(y==key) if key and valid else ''
        target=''
        if p['kind']!='check' and p['history']:
            target=p['spread'] if p['history']=='H' else '乙' if p['spread']=='甲' else '甲'
        row={k:p.get(k,'') for k in ('ticket','kind','block','group','source','history','cell',
              'role','story','wording','success','mean','spread','correct','repeat_of')}
        row.update(result=y,valid=int(valid),first=a.get('first',''),
                   high_var=label(row['spread']),high_mean=label(row['mean']),high_success=label(row['success']),
                   matched=label(target),conflict=int(row['mean']!=target) if target else '',
                   check_ok=int(y==a['check']) if 'check' in a else '')
        records.append(dict(row,question=p['messages'][1]['content'],metrics=a.get('stats')))
    out.mkdir(parents=True,exist_ok=True)
    write_json(out/'scores.json',summary)
    write_json(out/'audit.json',qc)
    write_csv(out/'items.csv',[{k:v for k,v in x.items() if k!='metrics'} for x in records])
    write_csv(out/'pairs.csv',pairs(records))
    style=Path(__file__).with_name('viewer.html').read_text()
    blob=json.dumps(records,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    assert style.count('/*RECORDS*/')==1
    with (out/'Q2.html').open('x',encoding='utf-8') as f:
        f.write(style.replace('/*RECORDS*/',blob))
    print(qc, {k:v for k,v in summary.items() if k not in ('groups','results')})

def read_answers(path):
    plan=verify()
    with path.open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len(plan)==1072
    out={}
    for a,p in zip(rows,plan):
        assert a['ticket']==p['ticket'] and a['sha256']==p['sha256']
        assert a['result'] in ('甲','乙','error','format','redacted','length')
        out[a['ticket']]=a['result']
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('choices',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    generate(read_answers(args.choices),args.out)
