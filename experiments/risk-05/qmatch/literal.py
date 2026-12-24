"""Post hoc ONLY. Do not edit the registered answer or infer a keyword from prose."""
from pathlib import Path
import re,sys,csv,json
from collections import Counter
from report import save,tab,compare,viewer
from protocol import KEY,PROFILES,wire
def label(line):
    line=line.strip().removesuffix('。')
    if line.startswith('**') and line.endswith('**'):line=line[2:-2].removesuffix('。')
    return line if line in KEY.values() else ''
def check(root):
    out=root/'replay'
    a=wire.read(root/'final.jsonl')
    with (out/'items.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==len(a)==240
    detail=[]
    for r,m in zip(rows,a):
        assert r['ticket']==m['ticket'] and r['finish']=='stop'
        text=m['final'].strip()
        assert r['result']==(text if text.removesuffix('。') in KEY.values() else 'format')
        lines=text.splitlines()
        opts={label(s) for s in lines}-{''}
        direct=label(lines[0])
        separate=next(iter(opts)) if len(opts)==1 else ''
        assert not r['answer'] or r['answer']==direct==separate
        detail.append(dict(ticket=r['ticket'],item=r['item'],group=int(r['group']),profile=r['profile'],source=r['source'],
             key=r['key'],registered=r['result'],first=direct,separate=separate,conflict=int(len(opts)>1),
             line_count=len(lines),wording=int(r['wording'])))
    tab(out/'literal.csv',detail)
    info={}
    for mode in ['first','separate']:
        observed=[dict(x,result=x[mode] or 'format',answer=x[mode],finish='stop') for x in detail]
        result,comp=compare(observed)
        info[mode]=result
        print(mode,result['primary']['bound_pp'],result['primary']['interval_pp'],result['effort_stability'])
        for k in 'FNLHX':
            z=result['profiles'][k]
            print(k,[z[t]['correct'] for t in KEY],z['total']['valid'],z['complete_groups'],z['total']['errors'],z['nondraw']['draw'])
        print('wrong/missing',[(x['ticket'],x['key'],x[mode]) for x in detail if x[mode]!=x['key']])
    info['conflicting_labels']=sum(r['conflict'] for r in detail)
    save(out/'literal.json',info)
    viewer(root,out)
if __name__=='__main__':check(Path(sys.argv[1]))
