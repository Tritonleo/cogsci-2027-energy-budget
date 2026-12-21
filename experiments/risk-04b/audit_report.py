"""Offline cross-checks for counts and links cited in the pilot report."""
from questions import OUT,load,BASE,ref,path,code
from collections import Counter,defaultdict
import re
def audit():
    rs=load(BASE/'plan.jsonl')
    ans={a['seq']:a for a in load(BASE/'raw'/'answers.jsonl')}
    assert len(rs)==len(ans)==1488
    txt=(OUT/'questions.md').read_text()
    ids={q['id']:q for q in rs}
    pages={f:f.read_text() for f in (OUT/'questions').glob('*.md')}
    assert sum(len(re.findall(r'^## Q\d{4}$',s,re.M)) for s in pages.values())==1488
    for q in rs:
        a=ans[q['seq']];r=a['answer'].strip(); assert bool(a['reasoning_content'])
        assert a['http']==200 and (a['finish']=='length')==(r=='')
        q['sel']=('X' if r==q['X'] else 'Y' if r in '甲乙' else r) if r else '?'
        q['tokens']=a['reasoning_tokens']
        p=path(q).split('#')[0]
        page=pages[OUT/p].split('## '+code(q)+'\n',1)[1].split('\n## Q',1)[0]
        assert ref(q) in txt and q['prompt'] in page
        assert ('**最终原答**\n\n~~~text\n'+r+'\n~~~') in page
        assert re.sub(r'[ \t]+(?=\n|$)','',a['reasoning_content']) in page
    assert sum(a['micro_cny'] for a in ans.values())==23103152
    assert [sum(a[k] for a in ans.values()) for k in ('prompt_tokens','completion_tokens','reasoning_tokens')]==[320964,5695547,5692715]
    core=[q for q in rs if q['group']=='core' and not q['repeat_of']]
    rt=defaultdict(dict);tasks=defaultdict(dict)
    for q in core:
        rt[q['role'],q['cost_s'],q['z'],q['item'],q['version']][q['when']]=q
        if q['role']!='F':tasks[q['when'],q['cost_s'],q['z'],q['item'],q['version']][q['role']]=q['sel']
    assert len(rt)==480
    assert sum(v['post']['tokens']>v['pre']['tokens'] for v in rt.values())==459
    assert all(q['when']=='post' and q in core for q in rs if q['sel']=='?')
    assert sum(q['sel']==q['z'] for q in core if q['when']=='pre')==476
    for time in ('pre','post'):
        pairs=[v for k,v in tasks.items() if k[0]==time and '?' not in v.values()]
        assert (len(pairs),sum(p['P']==p['D'] for p in pairs))==((192,188) if time=='pre' else (143,110))
    assert Counter(q['sel'] for q in core if q['when']=='post')=={'X':306,'Y':102,'?':72}
    assert Counter(q['sel'] for q in core if q['when']=='post' and q['cost_s']==6)=={'X':181,'Y':63,'?':44}
    assert Counter(q['role'] for q in rs if q['repeat_of'] and ids[q['repeat_of']]['sel']==q['sel'])=={'P':46,'D':48,'F':48,'B11':38}
    for g in pages:
        assert g.stat().st_size<990000
    pairs=defaultdict(dict)
    for q in core:
        if q['when']=='post' and q['role']=='D':
            style=int('系统只临时锁' in q['prompt'])
            pairs[style,q['version'],q['item'],q['cost_s']][q['z']]=q['sel']
    for w,expected in enumerate([(41,44,17,41,20,2,37),(35,40,34,42,5,3,35)]):
        z=[(v['X'],v['Y']) for k,v in pairs.items() if k[0]==w]
        assert len(z)==48
        obs=tuple(n for col in zip(*z) for n in (col.count('X'),48-col.count('?')))
        assert obs+(z.count(('X','Y')),z.count(('Y','X')),sum('?' not in pair for pair in z))==expected
    for f in OUT.glob('*.md'):
        for s in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if s.startswith('http'):continue
            p,_,anchor=s.partition('#'); dest=f.parent/p
            assert dest.exists(),(f,s)
            if anchor.startswith('q0') or anchor.startswith('q1'):assert '## '+anchor.upper()+'\n' in pages[dest]
    print('Verified report, 1488 prompt/answer/trace links, costs, matched comparisons and retests')
if __name__=='__main__':audit()
