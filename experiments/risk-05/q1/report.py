"""Offline Q1 reconstruction from the released ticket/answer table."""
import argparse
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path

from audit import crosscheck, inspect
from protocol import verify
from score_q1 import scores


def turn(x, y, target):
    if not (x['valid'] and y['valid']):
        return '缺失'
    if x['answer']==y['answer']:
        return '未改选'
    return '顺向' if y['answer']==target else '逆向'


def write_rows(path, rows):
    with path.open('x', encoding='utf-8-sig', newline='') as stream:
        w=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def write_json(path, obj):
    with path.open('x',encoding='utf-8') as stream:
        json.dump(obj,stream,ensure_ascii=False,allow_nan=False,indent=2)
        stream.write('\n')


def compare(items):
    idx={(x['group'],x['form'],x['role'],x['history'],x['s'],x['e']):x for x in items}
    assert len(idx)==1024
    pairs=[]
    for label,k in [('角色',2),('历史',3),('成功率',4),('均值',5),('措辞',1),('情境',1)]:
        for key,a in idx.items():
            alt=list(key)
            if k==1:
                pos=0 if label=='情境' else 1
                if key[k][pos]!='0':
                    continue
                alt[k]='1'+key[k][1] if pos==0 else key[k][0]+'1'
            else:
                if key[k] not in ('P','L','-'):
                    continue
                alt[k]={2:'D',3:'H',4:'+',5:'+'}[k]
            b=idx[tuple(alt)]
            target=b['mean'] if k in (1,2) else b['spread']
            pairs.append(dict(contrast=label,group=a['group'],form=a['form'],form_b=b['form'],
                 role=a['role'],history=a['history'],signs=a['s']+a['e'],
                 conflict=a['conflict'],a=a['ticket'],b=b['ticket'],answer_a=a['answer'],
                 answer_b=b['answer'],target=target,direction=turn(a,b,target)))
    assert Counter(x['contrast'] for x in pairs)=={k:512 for k in ['角色','历史','成功率','均值','情境','措辞']}
    return pairs


def generate(answers, out):
    plan=verify()
    out.mkdir(parents=True,exist_ok=True)
    result=scores(answers)
    stats=crosscheck(answers,result)
    items,viewer=[],[]
    for p in plan:
        ticket=p['ticket']
        answer=answers[ticket]
        form,role,matched,(s,e,v),moments=inspect(p)
        valid=answer in ('甲','乙')
        label=lambda k: int(answer==k) if valid else ''
        record=dict(ticket=ticket,group=p['group'],form=form,role=role,history=p['history'],
            cell=p['cell'],success=s,mean=e,spread=v,matched=matched,
            conflict=int(matched!=e),aligned=int(s==e),s='+' if s==v else '-',e='+' if e==v else '-',
            answer=answer,valid=int(valid),high_mean=label(e),high_var=label(v),high_success=label(s),
            history_match=label(matched))
        items.append(record)
        viewer.append(dict(record,question=p['messages'][1]['content'],metrics=moments))
    missing=sum(not x['valid'] for x in items)
    result.update(missing=missing,eligible=missing<=20,screen=bool(missing<=20 and result['all_forms']))
    write_json(out/'scores.json',result)
    write_json(out/'audit.json',stats)
    write_rows(out/'items.csv',items)
    write_rows(out/'pairs.csv',compare(items))
    style=(Path(__file__).with_name('viewer.html')).read_text()
    records=json.dumps(viewer,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    assert style.count('/*RECORDS*/')==1
    with (out/'Q1.html').open('x',encoding='utf-8') as f:
        f.write(style.replace('/*RECORDS*/',records))
    print(stats,'missing',missing,'eligible',result['eligible'],'joint screen',result['screen'])


def read_answers(path):
    plan=verify()
    with path.open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len(plan)==1024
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
