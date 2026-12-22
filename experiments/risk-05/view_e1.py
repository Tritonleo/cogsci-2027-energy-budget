"""Produce a private, standalone paired question viewer and a full text export."""
from analyze_e1 import OUT
import json, html, csv
from pathlib import Path
from math import sqrt
import experiment1 as e

def export(plan,answers,folder=OUT):
    data=[]
    names={'DS':'DeepSeek Flash','Q':'Qwen3.7 Flash'}
    for t,q in plan.items():
        d=dict(t=t,**{k:v for k,v in q.items() if k not in ('correct',)})
        d['models']={names[k]:[a[t]['answer'] or '',a[t].get('finish'),e.classify(a[t])] if t in a else ['','','unsent'] for k,a in answers.items()}
        if q['module']=='core':
            d['facts']={l:[round(float(s[0][0])*100),round(float(s[0][1]),3),round(sqrt(s[0][2]),2),round(sqrt(s[1][2]),2)] for l,s in e.data(q).items()}
        if 'correct' in q:d['key']=q['correct']
        data.append(d)
    with (folder/'questions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['票号','题号','系统原文','用户原文']+[x for k in answers for x in (names[k]+'原答',names[k]+'结束',names[k]+'判分')])
        for d in data:
            writer.writerow([d['t'],d['id'],d['system'],d['prompt']]+[x for z in d['models'].values() for x in z])
    page=(Path(__file__).parent/'viewer.template.html').read_text()
    (folder/'questions.html').write_text(page.replace('@@JSON@@',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')))
    by={q['id']:q for q in data}
    for j in range(1,33):
        key=f'1.{j:02d}'
        md=['# 第 '+str(j)+' 组 · 提问与最终原答','', '各题均从独立对话开始。核算值和题号未发给模型。','']
        for q in sorted((q for q in data if q['menu']==key),key=lambda q:(q['module']!='core',q['role'],q['condition'],q['history'],q['source'],q['cell'])):
            md.extend(['## '+q['t']+' · '+q['id'],'','系统消息','',q['system'],'','用户原文','','```text',q['prompt'],'```',''])
            for name,(ans,finish,label) in q['models'].items():
                md.extend([name+'　`'+(ans or '空')+'`　结束 '+str(finish)+'　判分 '+label,''])
        root=folder/'qa'
        root.mkdir(exist_ok=True)
        (root/f'{j:02d}.md').write_text('\n'.join(md))
if __name__=='__main__':
    plan=e.schedule()
    ans={}
    for k in ('DS','Q'):
        p=OUT/f'{k}-scoring.jsonl'
        if p.exists():ans[k]=e.verified_responses(p,plan)[1]
    assert ans
    export(plan,ans)
