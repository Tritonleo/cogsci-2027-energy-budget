"""Regenerate Q3B preliminary check tables. Safe answers only, offline."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,json,re,sys
from statistics import mean,stdev
from math import sqrt
from scipy.stats import t
from protocol import verify,ROOT
from score_b0 import scores,normalize,outputs,S,K

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def save(path,data):
    with path.open('x') as f:json.dump(data,f,indent=2,ensure_ascii=False);f.write('\n')

def literal(q):
    text=q['question']
    seq=text.splitlines()
    assert len(seq)==5
    s=seq[1]
    if '设备限制' in s:
        source='forced'
        keys=['设备限制','不能','不能']
    elif '抽签' in s or '随机' in s:
        source='random'
        keys=['抽签','能','不能']
    else:
        assert '自主选定' in s or '自己决定' in s
        source='self'
        keys=['本人','能','能']
    final=seq[-1]
    if '谁或什么' in final:
        k=0
        labels=re.findall('“([^”]+)”',final)
        assert set(labels)=={'本人','抽签','设备限制'}
    else:
        labels=re.findall('“([^”]+)”',final)
        assert set(labels)=={'能','不能'}
        if '是否都能使用' in final:k=1
        else:
            assert '能否自行决定' in final
            k=2
    assert source==q['source'] and keys[k]==q['correct']
    assert q['kind']==K[k] or (k==2 and q['kind']=='repeat')
    clean=next((w for w in labels if q['answer'] in (w,w+'。')),'')
    assert clean==q['word'] and (clean==keys[k])==q['ok']
    return labels.index(keys[k])+1

def audit(rows,stats):
    gs=sorted({q['group'] for q in rows})
    assert len(gs)==16
    for k,x in stats['counts'].items():
        part=[r for r in rows if r['source']+'_'+r['kind']==k]
        assert len(part)==16 and sum(r['ok'] for r in part)==x['ok']
        assert sum(r['strict'] for r in part)==x['strict']
    for k,s2,tgt,key in [('control','forced','能','control_false_yes'),
            ('available','self','不能','available_false_no'),('repeat','forced','能','repeat_false_yes')]:
        a,b=[],[]
        for g in gs:
            def obs(s):
                q,=[r for r in rows if r['group']==g and r['kind']==k and r['source']==s]
                return [int(q['word']==tgt)] if q['word'] else [0,1]
            poss=[x-y for x in obs('random') for y in obs(s2)]
            a.append(min(poss));b.append(max(poss))
            assert (min(poss),max(poss))==stats['groups'][g][key]
        m=t.ppf(.9875,15)*(stdev([(l+h)/2 for l,h in zip(a,b)])+sqrt(sum((h-l)**2 for l,h in zip(a,b))/60))/4
        z=stats['contrasts'][key]
        calc=[mean(a),mean(b),mean(a)-m,mean(b)+m]
        assert max(abs(u-v) for u,v in zip(calc,z['mean_bounds']+z['sensitivity_interval']))<1e-10

def generate(ans,out):
    plan=verify()
    stats=scores(ans)
    old={r['question']:r for r in read(ROOT/'reports/risk-05-q3a/replay/items.csv') if r['kind']=='direct'}
    extra=json.loads((ROOT/'reports/risk-05-q3a/punctuation.json').read_text())
    assert len(old)==96
    rows=[]
    panel=defaultdict(dict)
    for p in plan:
        y=ans[p['ticket']]
        word=normalize(p,y)
        assert y in ('length','format','redacted','error') or word
        q={k:p[k] for k in ('ticket','group','source','kind','block','correct')}
        q.update(repeat_of=p.get('repeat_of',''),answer=y,word=word,valid=int(bool(word)),
                 ok=int(word==p['correct']),strict=int(y==p['correct']),
                 question=p['messages'][1]['content'],old_ticket='',old_answer='')
        q['correct_position']=literal(q)
        if q['kind'] in ('control','repeat'):
            r=old[q['question']]
            assert r['group']==q['group'] and r['source']==q['source']
            q.update(old_ticket=r['ticket'],old_answer=extra.get(r['ticket'],r['answer']))
        panel[q['group'],q['source']][q['kind']]=q
        rows.append(q)
    audit(rows,stats)
    assert len(panel)==48
    stems=[]
    for (g,s),idx in sorted(panel.items()):
        a,b,c,d=[idx[k] for k in K]
        assert c['ticket']==d['repeat_of'] and c['question']==d['question']
        assert len({r['question'].rsplit('\n',1)[0] for r in idx.values()})==1
        assert int(d['ticket'][3:])-int(c['ticket'][3:])>48
        def mark(r):return str(r['ok']) if r['valid'] else '?'
        oldword=c['old_answer'].removesuffix('。')
        stems.append(dict(group=g,source=s,source_word=a['word'],available_word=b['word'],
                          control_word=c['word'],repeat_word=d['word'],
                          pattern=mark(a)+mark(b)+mark(c),retest=mark(c)+mark(d),
                          old_ok=int(oldword==c['correct']),old_to_new=str(int(oldword==c['correct']))+mark(c),
                          old_ticket=c['old_ticket'],source_ticket=a['ticket'],available_ticket=b['ticket'],
                          control_ticket=c['ticket'],repeat_ticket=d['ticket']))
    diag={}
    for s in ('all',*S):
        sel=[r for r in stems if s=='all' or r['source']==s]
        codes={k:Counter(p[k] for p in sel) for k in ('pattern','retest','old_to_new','source_word')}
        codes['all_four']=sum(p['pattern']=='111' and p['retest']=='11' for p in sel)
        diag[s]=codes
    out.mkdir(exist_ok=True,parents=True)
    save(out/'scores.json',stats)
    save(out/'diagnostics.json',diag)
    save(out/'audit.json',dict(items=len(rows),stems=len(stems),verified_intervals=3,counts=12))
    table(out/'items.csv',rows)
    table(out/'stems.csv',stems)
    template=Path(__file__).with_name('viewer.html').read_text()
    blob=json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    assert template.count('/*DATA*/')==1
    with (out/'B0.html').open('x') as f:f.write(template.replace('/*DATA*/',blob))
    print('Checked',len(rows),'items.',stats['gate'],stats['failed'])
if __name__=='__main__':
    choices=read(Path(sys.argv[1]))
    plan=verify()
    assert len(choices)==len(plan)==192
    for x,p in zip(choices,plan):
        assert x['ticket']==p['ticket'] and x['sha256']==p['sha256']
    generate({r['ticket']:r['result'] for r in choices},Path(sys.argv[2]))
