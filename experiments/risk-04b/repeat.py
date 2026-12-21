"""Matched changes, repeat reliability and independent verification of old anchors."""
from score import *
from questions import OUT,storecsv,ref
from pathlib import Path
def folded(r):
    return '缺' if r['res']=='?' else r['a']['answer'].strip()
def make(rows):
    keyed={q['id']:q for q in rows}
    rr=[]
    for q in rows:
        if not q['repeat_of'] or not q['a']:continue
        q0=keyed[q['repeat_of']]
        assert q['payload_hash']==q0['payload_hash'] and q0['seq']<q['seq'] and q0['a']['end_utc']<q['a']['start_utc']
        rr.append(dict(item=q['item'],version=q['version'],role=q['role'],z=q['z'],original=q0['seq'],repeat=q['seq'],
                  first_answer=folded(q0),repeat_answer=folded(q),first_result=q0['res'],repeat_result=q['res'],
                  both_valid=int('?' not in (q['res'],q0['res'])),agreement=int(q['res']==q0['res']!='?')))
    if rr:storecsv('retests.csv',rr)
    p=BASE.parent/'risk-perception-03r'
    old={r['seq']:r for r in load(p/'raw'/'answers.jsonl')}
    byhash={r['payload_hash']:r for r in load(p/'plan.jsonl') if r['style'] in ['000','R'] and r['cost10']==1}
    old_pairs=[]
    for q in rows:
        if q['role'] not in ('000','B11') or q['repeat_of'] or not q['a']:continue
        b=byhash[q['payload_hash']]
        a=old[b['seq']]
        assert q['prompt']==b['prompt'] and q['system']==b['system'] and q['X']==b['X']
        old_pairs.append(dict(item=q['item'],v=q['version'],role=q['role'],seq03=b['seq'],seq04=q['seq'],
                         old=score(q,a),new=q['res'],answer03=a['answer'].strip(),answer04=folded(q)))
    if old_pairs:storecsv('old_anchors.csv',old_pairs)
    grouped=defaultdict(dict)
    for q in rows:
        if q['group']=='core' and not q['repeat_of'] and q['cost_s']==6 and q['a']:
            grouped[q['item'],q['version'],q['z'],q['when']][q['role']]=q
    def ans(r):return ref(r,folded(r)+' · '+str(r['seq'])) if r else '—'
    text=['# 相同题面，两种决定权','',
      '[报告](README.md) · [全部问答](questions.md) · [两任务配对 CSV](paired.csv)','',
      '只列 X 平均少运行 6 秒、三个任务都有设计的条件。每个单元格都是独立对话。点击答案可看原题。Y 的完整运行机会更大。缺表示该次未取得可判选择，编号与回答保持原始对应。','']
    for timing,name in [('pre','打开菜单前停用'),('post','提交后才停用')]:
        text.extend(['## '+name,'','|题组|版式|未维护晚选|X 标签|预测 P|代选 D|按偏好 F|','|---|---:|---|---|---|---|---|'])
        for (item,v,z,w),g in sorted(grouped.items()):
            if w!=timing:continue
            text.append('|'+item+'|'+str(v)+'|'+z+'|'+'甲乙'[v//2]+'|'+'|'.join(ans(g.get(k)) for k in 'PDF')+'|')
        text.append('')
    (OUT/'triples.md').write_text('\n'.join(text))
if __name__=='__main__':make(get())
