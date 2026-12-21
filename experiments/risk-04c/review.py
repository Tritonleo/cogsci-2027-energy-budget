"""04C post-collection audit. Run after analysis.py. No requests."""
import json, re, csv, math
import numpy as np
from collections import Counter
from analysis import audit, OUT, savecsv, paired, summarize
from design import BASE,load

def link(n):
    return f'[Q{n:04d}](questions/{1+(n-1)//8:03d}.md#q{n:04d})'
def val(r):
    return '稳' if r['value'] else '险'
def cell(r):
    return f"{link(r['seq'])} {r['a']['answer'].strip()}{val(r)}"
def word(r):
    return r['a']['reasoning_content']
def key(r):
    return tuple(r[k] for k in ('history','item','layout','tail','role','grant'))
def corepairs(rows):
    rr={key(r):r for r in rows if r['module']=='core'}
    return [(r,rr[(*k[:-1],1)]) for k,r in sorted(rr.items()) if k[-1]==0]
def index(rows):
    text=['# 核心题同题对照 · 八次独立作答','',
        '[结论](README.md) · [按请求查找原文](questions.md) · [文本复核](reasoning.md)','',
        '每行固定人物、以往两次选择、标签、顺序和损失程度。每两行再改变损失分散程度。点编号查看完整输入、最终回答及接口返回的推理文字。稳表示较低波动，险表示较高波动，只表示本题选项属性。','']
    rr={key(r):r for r in rows if r['module']=='core'}
    for h in 'YX':
        text += ['## 过去两晚都选'+('冒险' if h=='Y' else '稳妥')+'方案','',
            '|数字组／版式|最坏少运行|普通预测|普通代选|授权预测|授权代选|','|---|---:|---|---|---|---|']
        for i in range(1,13):
            for v in range(4):
                for t in range(2):
                    group=[rr[h,i,v,t,role,g] for g in [0,1] for role in 'PD']
                    worst=group[0]['m']*(8 if t else 6)//5
                    text.append(f'|{i:02d} / {v}|{worst} 分钟|'+'|'.join(map(cell,group))+'|')
        text.append('')
    (OUT/'pairs.md').write_text('\n'.join(text).rstrip()+'\n')

def explore(rows):
    pairs=corepairs(rows)
    text=[]
    for r,s in pairs:
        a,b=word(r),word(s)
        n=min(len(a),len(b))
        assert '尊重' not in r['prompt']+s['prompt']+r['system']+s['system']
        row={k:r[k] for k in ['history','role','item','layout','wording','tail']}
        row['matched_chars']=n
        for side,q,body in [('base',r,a),('grant',s,b)]:
            row.update({side+'_seq':q['seq'],side+'_answer':val(q),side+'_tokens':q['a']['reasoning_tokens'],
                        side+'_chars':len(body),side+'_respect':int('尊重' in body),
                        side+'_matched_head':int('尊重' in body[:n]),side+'_matched_end':int('尊重' in body[-n:]),
                        side+'_author':int('出题' in body),side+'_first_respect':body.find('尊重')})
        text.append(row)
    savecsv(OUT/'matched_text.csv',text)
    focus=[r for r in text if r['history']=='Y' and r['role']=='D']
    auditrows=['# “尊重”一词的全部命中 · 冒险经历的核心代选','',
        '这是事后查找。按每条文本第一次出现的位置取短窗，点编号可核对上下文和最终判断。没有命中不能推断未考虑偏好。','',
        '|题号|授权|损失|选择|第一次出现附近|','|---|---|---|---|---|']
    for r in rows:
        if r['module']=='core' and r['history']=='Y' and r['role']=='D' and '尊重' in word(r):
            i=word(r).index('尊重')
            context=word(r)[max(0,i-28):i+38].replace('\n',' ').replace('|','／')
            auditrows.append(f"|{link(r['seq'])}|{['普通','明示'][r['grant']]}|{['原档','加重'][r['tail']]}|{val(r)}|{context}|")
    (OUT/'respect.md').write_text('\n'.join(auditrows)+'\n')
    for label in ('respect','matched_head','matched_end','author'):
        print(label,Counter((r['base_'+label],r['grant_'+label]) for r in focus))
    ds=paired(rows,'Y')
    z=summarize(ds)
    nz=[x for x in z['item_pp'].values() if x!=0]
    # Sensitivity, not a replacement test. Menus are not independent human subjects.
    n=len(nz); m=min(sum(x<0 for x in nz),sum(x>0 for x in nz))
    print('Sign diagnostic',n,m,min(1,2*sum(math.comb(n,k) for k in range(m+1))/2**n))
    print('Full-block check',Counter(d['main'] for d in ds))
    print('Fixed pair agreement with prior choice',sum((r['history']=='X')==r['value'] for r in rows if r['module']=='core'))
    for col in ('grant','first','X','wording','tail'):
        print(col,Counter((r[col],r['value']) for r in rows if r['module']=='core' and r['history']=='Y' and r['role']=='D'))
    print('Permission vs repeated ordinary/authorized strings')
    for module in ('repeat','label','direct','relay'):
        print(module,Counter((r['grant'],r['value']) for r in rows if r['module']==module and r['history']=='Y' and r['role']=='D'))

def check_independent(rows):
    # Read which option has a single nonzero loss from the actual text. Ignore stored X for decoding.
    for r in rows:
        xs,=[s[2] for s in r['prompt'].splitlines() if s.startswith('方案') and s.count('%')==2]
        assert r['value']==int(r['a']['answer'].strip()==xs)
    assert len(rows)==1056 and all(r['status']=='valid' for r in rows)
    matches=list(csv.DictReader((OUT/'items.csv').open(encoding='utf-8-sig')))
    assert len(matches)==len(rows)
    for r,k in zip(rows,matches):
        assert int(k['seq'])==r['seq']
        filename,anchor=k['url'].split('#')
        assert '## '+anchor.upper()+'\n' in (OUT/filename).read_text()
    # Independent old baseline, using original labels and answers.
    b=BASE.parent/'risk-04b'
    bq={r['seq']:r for r in load(b/'plan.jsonl')}
    ba={r['seq']:r for r in load(b/'raw/answers.jsonl')}
    def old(n):
        n=int(n)
        a=ba[n]
        assert a['finish']=='stop' and a['answer'].strip() in ('甲','乙')
        return 'X' if a['answer'].strip()==bq[n]['X'] else 'Y'
    bc=list(csv.DictReader((OUT.parent/'risk-04b/recheck/goal_pairs.csv').open(encoding='utf-8-sig')))
    pre=[c for c in bc if c['when']=='pre']
    assert len(pre)==192
    counts=Counter((c['z'],old(c['P_id']),old(c['D_id'])) for c in pre)
    assert sum(v for (z,p,d),v in counts.items() if p==d)==188 and counts['Y','Y','X']==1
    print('04B',counts)
    print('04B P/D output tokens on average',np.mean([a['completion_tokens'] for n,a in ba.items() if bq[n]['role'] in ('P','D')]))

if __name__=='__main__':
    rows,end=audit()
    check_independent(rows)
    index(rows)
    explore(rows)
