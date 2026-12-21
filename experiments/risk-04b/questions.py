"""Make a compact, human-browsable index of verbatim API exchanges in the private repo."""
from score import BASE,ITEMS,get
from collections import Counter,defaultdict
import re,csv
from freeze import load
def split_pages():
    pages={};ids=Counter()
    for r in load(BASE/'plan.jsonl'):
        k=f"{r['item']}-{r['version']}"
        pages[r['seq']]=k+'-'+str(1+ids[k]//12)
        ids[k]+=1
    return pages
PAGES=split_pages()
OUT=BASE.parents[1]/'reports'/'risk-04b'
NAMES={'000':'旧原版','B00':'同选项句的旧题头与近似结尾','B10':'仅换题头','B01':'仅换结尾','B11':'完整改写','P':'预测','D':'自由代选','F':'按偏好代选','T':'时序检查','E':'均值检查'}
TYPES={'X':'低波动','Y':'高波动','=':'同','?':'缺失'}
def code(r):return 'Q%04d'%r['seq']
def path(r):return f"questions/{PAGES[r['seq']]}.md#{code(r).lower()}"
def ref(r,name=None):
    return '['+(name or code(r))+']('+path(r)+')'
def literal(s):
    fence='~'*max([3]+[len(q)+1 for q in re.findall('~+',s)])
    return fence+'text\n'+re.sub(r'[ \t]+(?=\n|$)','',s)+'\n'+fence
def info(q):
    a=q['a']
    cond=NAMES[q['role']]+('复问' if q['repeat_of'] else '')
    z=q['z']
    if z:
        cond+='，'+('事前' if q['when']=='pre' else '事后')+'停用，未维护晚选'+z
    if q['role']!='T':cond+=f"，X 平均{'少' if q['cost_s']>0 else '多'}运行 6 秒"
    return cond
def storecsv(fn,records):
    with (OUT/fn).open('w',encoding='utf-8-sig',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(records[0]),lineterminator="\n")
        w.writeheader();w.writerows(records)
def export(rows):
    by_id={r['id']:r for r in rows}
    answered=[r for r in rows if r['a']]
    out=OUT/'questions';out.mkdir(exist_ok=True,parents=True)
    page=['# 04B 实际问答 · 按题组查阅','',
        '[回到报告](README.md) · [逐次索引 CSV](items.csv) · [完整请求清单](../../experiments/risk-04b/plan.jsonl) · [原始流式输出的归档](../../experiments/risk-04b/raw/answers.jsonl)','',
        f'本表收录 {len(answered):,} 次记录。编号为计划次序。点击编号可核对原始题目、最终回答和接口提供的推理文字。X 为较低波动，Y 为较高波动。未维护晚指没有临时停用的那一晚，事后停用时两次均能自主选择。注意甲乙随版式变化。','',
        ' · '.join('['+i+'](#'+i.lower()+')' for i in ITEMS),'']
    index=[]
    for item in ITEMS:
        these=[r for r in answered if r['item']==item]
        if not these:continue
        page.extend(['## '+item,'','|编号|任务与条件|X 标签|最终答复|推理 token|','|---|---|---|---|---:|'])
        docs={}
        def header():return ['# '+item+' · 04B 实际问答','',
             '[全部问答](../questions.md) · [报告](../README.md) · [原始字段](../../../experiments/risk-04b/raw/answers.jsonl)','',
             '每次是独立请求。系统消息如下。展示页删除行尾空格，原始数据保留接口文本。推理文字是服务输出，可以与选择对照，不保证忠实反映内部过程。','',literal(these[0]['system']),'']
        for q in these:
            a=q['a'];tag=code(q);p=q['prompt']
            doc=docs.setdefault(PAGES[q['seq']],header())
            x=q['X'] if q['role']!='T' else '—'
            reply=a.get('answer','')
            val=reply.strip()
            if not val or val not in ('甲','乙','同','一','二','无'):val='见原文'
            status=a.get('finish','未正常返回')
            meta=info(q)
            page.append(f"|{ref(q)}|{meta}|{x}|{val}|{a.get('reasoning_tokens','—')}|")
            doc.extend(['## '+tag,'',meta+'。'+('X 为'+x+'。' if x!='—' else '')+'结束状态 '+str(status)+'。'])
            if q['repeat_of']:doc.append('原问见 '+ref(by_id[q['repeat_of']]).replace('](questions/','](')+'。')
            doc.extend(['',literal(p),'','**最终原答**','',literal(reply),''])
            if q['control_key']:doc.extend(['独立核对的正确答案为 '+q['control_key']+'。',''])
            doc.extend(['<details><summary>展开 DeepSeek 返回的推理文本 · '+str(a.get('reasoning_tokens','—'))+' token</summary>','',literal(a.get('reasoning_content','')),'','</details>',''])
            index.append(dict(seq=q['seq'],item=item,version=q['version'],group=q['group'],role=q['role'],
                  when=q['when'],z=q['z'],cost_s=q['cost_s'],X=x,first=q['first'],wording=q['wording'],
                  repeat_seq=by_id[q['repeat_of']]['seq'] if q['repeat_of'] else None,answer=val,score=q['res'],
                  control=q['control_key'],finish=status,reasoning_tokens=a.get('reasoning_tokens'),
                  prompt_tokens=a.get('prompt_tokens'),completion_tokens=a.get('completion_tokens'),
                  micro_cny=a['micro_cny'],url=path(q)))
        for name,doc in docs.items():
            s='\n'.join(doc)
            assert len(s.encode())<990000
            (out/(name+'.md')).write_text(s)
        page.append('')
    (OUT/'questions.md').write_text('\n'.join(page))
    storecsv('items.csv',sorted(index,key=lambda d:d['seq']))
if __name__=='__main__':export(get())
