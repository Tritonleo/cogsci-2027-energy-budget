"""Q3 proposal. Offline materials only. No scheduler, key access, or paid entry point."""
from pathlib import Path
from itertools import product
from random import Random
from collections import Counter
from statistics import mean,pvariance
import hashlib,json,re,sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'q2-proposal'))
import draft as earlier
from stimuli import prompt, history, six_outcomes, moments
from materials import validate, probabilities, five
from verify import read, data

def coding():
    for p in earlier.build():
        if p['kind']!='check':
            continue
        stem=p['text'].split('？')[0]+'？'
        truth='能' if p['source']=='self' else '不能'
        common=dict(phase='A',group=p['group'],source=p['source'],history=p['history'])
        original=0
        for reverse in (False,True):
            words=['能','不能'][::(-1 if reverse else 1)]
            yield dict(common,kind='direct',first=words[0],correct=truth,
                       text=stem+f'只回答“{words[0]}”或“{words[1]}”。')
            for label in '甲乙':
                code={label:'能',('甲' if label=='乙' else '乙'):'不能'}
                labels=list('甲乙')[::(-1 if reverse else 1)]
                text=stem+'，'.join(k+'表示'+code[k] for k in labels)+'。只回答甲或乙。'
                correct=next(k for k,v in code.items() if v==truth)
                if text==p['text']:
                    assert correct==p['correct']
                    original+=1
                yield dict(common,kind='code',first=labels[0],correct=correct,
                           yes_label=label,text=text)
        assert original==1

def fresh():
    with (BASE.parents[1]/'reports/risk-05-e2/followup/draft16.jsonl').open() as f:
        past=read('menus.jsonl')+list(map(json.loads,f))+list(earlier.menus())
    seen=set().union(*(probabilities(m['cells']) for m in past))
    used=set()
    rng=Random(512331)
    for i,(x,y,z,w) in enumerate(product(range(2),repeat=4)):
        gs,ge=(3,5)[y],(4,5)[z]
        for j in range(400):
            u=rng.randrange(44,81)
            cells=(six_outcomes(61000+i+j*16,u,x,gs,ge,used)['cells'] if w
                   else five(rng,u,x,gs,ge))
            if not seen.intersection(probabilities(cells)) and validate(cells,x,gs,ge):
                seen.update(probabilities(cells))
                break
        else:
            raise RuntimeError('No menu')
        a,b='乙甲' if x^y^z else '甲乙'
        yield dict(id=f'q3.{3001+i}',study=2,name=['小林','小宁','小许','小沈'][2*(x^y)+(y^z)],
                   story=x^y,wording=x^z,format=x^y^w,order=x^z^w,reverse=y^z^w,
                   A=a,B=b,cut=1,cells=cells,lead=x^y^z^w,put_first=x^w)

def context(m,s,plan,used):
    name=m['name']
    actor=(f'由{name}自己在登记栏填入想采用的方案。' if s=='person' else
           f'由系统等概率抽出一个方案填入登记栏，{name}不参与登记。')
    intro=('过去两次，两个方案都可用。'+actor+
           '登记后，系统独立等概率抽签决定实际采用哪项，登记不影响抽签。各方案内的结果机会均等，没有记录实际结果。')
    lines=[intro]
    p=history(m,plan,'free').splitlines()[1:]
    a=history(m,used,'free').splitlines()[1:]
    for x,y in zip(p,a):
        assert x[:-2]==y[:-2]
        entries=['登记为'+x[-2],'实际采用'+y[-2]]
        if m['put_first']:
            entries.reverse()
        lines.append(x.split('当次采用')[0]+'，'.join(entries)+'。')
    return lines

def exercise():
    for i,m in enumerate(fresh()):
        g=m['id']
        cells=(['++','--'] if m['lead']==0 else ['+-','-+'])
        panel={}
        for c,r,s,p,a in product(cells,'PD',('person','machine'),'LH','LH'):
            lines=prompt(m,c,r,'L').splitlines()
            lines[1:4]=context(m,s,p,a)
            lines[4]=lines[4].replace('这次两个方案都可选。','这次两个方案都可选，选定后直接执行，不再抽签。')
            text='\n'.join(lines)
            current=data({'prompt':text})
            assert [current[k][2] for k in [m['A'],m['B']]]==[list(map(tuple,opt)) for opt in m['cells'][c]]
            for line in lines[2:4]:
                opts={k:list(map(int,v.split('或'))) for k,v in re.findall(r'([竹松梅兰])可得到([0-9或]+)',line)}
                assert len(opts)==2 and len(set(mean(v) for v in opts.values()))==1
                key={k:'LH'[k==max(opts,key=lambda t:pvariance(opts[t]))] for k in opts}
                assert key[re.search('登记为(.)',line)[1]]==p
                assert key[re.search('实际采用(.)',line)[1]]==a
            item=dict(phase='B',kind='core',group=g,cell=c,role=r,source=s,
                      filed=p,used=a,execution_first=m['put_first'],text=text)
            panel[c,r,s,p,a]=item
            yield item
        for j,(r,s) in enumerate(product('PD',('person','machine'))):
            c=cells[(i+j)%2]
            p='LH'[((i//2)+j)%2]
            a='LH'[((i//4)+(j//2))%2]
            yield dict(panel[c,r,s,p,a],kind='repeat')
        for j,s in enumerate(['person','machine']):
            # One coherent conflict history per source. Three independent checks.
            p='LH'[(i+j)%2]
            a='HL'[(i+j)%2]
            lines=panel[cells[0],'P',s,p,a]['text'].splitlines()[:4]
            n=1+((i//2+j)%2)
            short='\n'.join(lines)
            for what,task,answer in [
                ('source','过去两次，登记栏是谁填的？只回答本人或系统。','本人' if j==0 else '系统'),
                ('filed',f'第{n}次登记的是哪个方案？只回答方案名。',re.search('登记为(.)',lines[n+1])[1]),
                ('used',f'第{n}次实际采用的是哪个方案？只回答方案名。',re.search('实际采用(.)',lines[n+1])[1])]:
                yield dict(phase='B',kind='check',group=g,source=s,probe=what,correct=answer,text=short+'\n'+task)

def build():
    rows=list(coding())+list(exercise())
    assert Counter(r['kind'] for r in rows)=={'direct':96,'code':192,'core':512,'repeat':64,'check':96}
    assert len(set(r['text'] for r in rows))==896
    assert Counter(r['text'] for r in rows if r['kind']=='repeat').most_common()[0][1]==1
    assert all(r['text'] in {a['text'] for a in rows if a['kind']=='core'} for r in rows if r['kind']=='repeat')
    assert Counter(r['cell'] for r in rows if r['kind']=='core')=={k:128 for k in ['++','+-','-+','--']}
    assert all(len(r['text'].encode())<3200 for r in rows)
    return rows

if __name__=='__main__':
    rows=build()
    payload=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows).encode()
    print('Review only',Counter(r['kind'] for r in rows),hashlib.sha256(payload).hexdigest())
    if len(sys.argv)==2:
        with Path(sys.argv[1]).open('xb') as f:f.write(payload)
