"""Regenerate the Q3A audit, answer viewer and paired tables from safe final answers."""
from collections import Counter,defaultdict
import csv,json,sys
from pathlib import Path
from score_exact import scores,cell,outputs,decode
from protocol import verify,ROOT
from audit import check

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def table(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def save(path,data):
    with path.open('x',encoding='utf-8') as f:
        json.dump(data,f,indent=2,ensure_ascii=False)
        f.write('\n')

def analyse(answers,out):
    plan=verify()
    old=read(ROOT/'reports/risk-05-q2/replay/items.csv')
    prior={q['question']:q for q in old if q['kind']=='check'}
    assert len(prior)==48
    stats=scores(answers)
    rows=[]
    groups=defaultdict(dict)
    pairs=[]
    for p in plan:
        y=answers[p['ticket']]
        text=p['messages'][1]['content']
        assert y in outputs(p)+('redacted','error','format','length')
        q=dict(ticket=p['ticket'],block=p['block'],group=p['group'],source=p['source'],
               history=p['history'],kind=p['kind'],cell=cell(p),version=p['version'],first=p['first'],
               yes_label=p.get('yes_label',''),correct=p['correct'],answer=y,meaning=decode(p,y),
               valid=int(y in outputs(p)),ok=int(y==p['correct']),q2_ticket='',q2_answer='',question=text)
        if text in prior:
            z=prior[text]
            assert z['correct']==p['correct'] and z['source']==p['source'] and z['group']==p['group']
            q.update(q2_ticket=z['ticket'],q2_answer=z['result'])
        groups[q['group'],q['source']][q['cell']]=q
        rows.append(q)
    assert sum(bool(q['q2_ticket']) for q in rows)==48
    audit=check(rows,stats)
    from score_q3a import scores as frozen
    orig=frozen(answers)
    assert orig['cells']==stats['cells'] and orig['gate']==stats['gate']
    audit['frozen_signal']=orig['conversion_signal']
    audit['exact_signal']=stats['conversion_signal']
    audit['max_roundoff']=max(abs(x-y) for k in orig['estimates']
        for field in ['mean_bounds','sensitivity_interval']
        for x,y in zip(orig['estimates'][k][field],stats['estimates'][k][field]))
    assert audit['max_roundoff']<1e-12
    stems=[]
    for (g,s),qs in sorted(groups.items()):
        assert len(set(q['question'].split('？')[0] for q in qs.values()))==1
        du=[qs[k] for k in ['D+','D-']]
        co=[qs[k] for k in ['甲1','甲2','乙1','乙2']]
        before,=[p for p in co if p['q2_ticket']]
        def count_ok(sel):return sum(q['ok'] for q in sel)
        def add(metric,a,b):
            valid=a['valid'] and b['valid']
            pairs.append(dict(group=g,source=s,contrast=metric,
                      left=a['ticket'],right=b['ticket'],left_answer=a['answer'],right_answer=b['answer'],
                      same_word=int(a['answer']==b['answer']) if valid else '',
                      same_meaning=int(a['meaning']==b['meaning']) if valid else '',
                      pattern=(str(a['ok'])+str(b['ok'])) if valid else 'missing'))
        add('direct_order',*du)
        for label in '甲乙':
            add('change_order',qs[label+'1'],qs[label+'2'])
            x,y=sorted([q for q in co if q['first']==label],key=lambda q:q['correct'])
            add('change_mapping',x,y)
        for i in '12':
            add('same_correct_position',qs['甲'+i],qs['乙'+i])
        stems.append(dict(group=g,source=s,direct_ok=count_ok(du),code_ok=count_ok(co),
                     invalid=sum(1-q['valid'] for q in qs.values()),
                     all_yi=int(all(x['answer']=='乙' for x in co)),
                     all_jia=int(all(x['answer']=='甲' for x in co)),
                     q2_ticket=before['q2_ticket'],q3a_ticket=before['ticket'],
                     q2_answer=before['q2_answer'],q3a_answer=before['answer'],
                     retest=str(int(before['q2_answer']==before['correct']))+
                            (str(before['ok']) if before['valid'] else '?')))
    diag={}
    for src in ['all','self','random','forced']:
        def subset(sel):return [q for q in sel if src=='all' or q['source']==src]
        vs=subset(rows)
        st=subset(stems)
        x=diag[src]={}
        x['invalid']=[q['ticket'] for q in vs if not q['valid']]
        x['retest']=Counter(q['retest'] for q in st)
        x['stems']=Counter(f"{q['direct_ok']}/{q['code_ok']}" for q in st)
        x['constant']={k:sum(q[k] for q in st) for k in ['all_jia','all_yi']}
        for name in ['direct_order','change_order','change_mapping','same_correct_position']:
            x[name]=Counter(q['pattern'] for q in subset(pairs) if q['contrast']==name)
        for label,sel in [('direct',[q for q in vs if q['kind']=='direct']),
                          ('code',[q for q in vs if q['kind']=='code'])]:
            x[label]=dict(total=len(sel),ok=count_ok(sel),valid=sum(q['valid'] for q in sel),
                          answers=Counter(q['answer'] for q in sel),meaning=Counter(q['meaning'] for q in sel))
    out.mkdir(parents=True,exist_ok=True)
    save(out/'scores.json',stats)
    save(out/'audit.json',audit)
    save(out/'diagnostics.json',diag)
    table(out/'items.csv',rows)
    table(out/'stems.csv',stems)
    table(out/'pairs.csv',pairs)
    template=Path(__file__).with_name('viewer.html').read_text()
    # Keep the registered categories intact. Display whitelisted exact punctuation separately.
    extra=out.parent/'punctuation.json'
    visible=json.loads(extra.read_text()) if extra.exists() else {}
    if visible:
        assert set(visible)=={x['ticket'] for x in rows if x['answer']=='format'}
        assert all(v=='不能。' for v in visible.values())
        for x in rows:
            if x['ticket'] in visible:x['literal']=visible[x['ticket']]
    blob=json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    assert template.count('/*DATA*/')==1
    with (out/'Q3A.html').open('x') as f:f.write(template.replace('/*DATA*/',blob))
    print('Audit',audit,'gate',stats['gate'],'conversion',stats['conversion_signal'])

if __name__=='__main__':
    plan=verify()
    choices=read(Path(sys.argv[1]))
    assert len(choices)==len(plan)==288
    answers={}
    for q,p in zip(choices,plan):
        assert q['ticket']==p['ticket'] and q['sha256']==p['sha256']
        answers[q['ticket']]=q['result']
    analyse(answers,Path(sys.argv[2]))
