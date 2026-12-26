"""Build an offline, printable reader using only the public records."""
import json
import html
import csv
import io
from pathlib import Path
import sys
import reproduce as rep

d=rep.d
esc=html.escape
CSS="""
:root{--ink:#172f45;--teal:#006a60;--soft:#e5f3ef;--burnt:#98450b;--muted:#526876;--rule:#c8d6da}
*{box-sizing:border-box}
body{font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif;background:#edf1f2;
 color:var(--ink);line-height:1.7;margin:0}
header,footer,.answers,.controls{display:flex;justify-content:space-between;align-items:center;gap:12px}
header,footer{font-size:13px;color:var(--muted)}
header{font-weight:600;letter-spacing:.06em;color:var(--teal)}
footer{margin-top:20px;padding-top:10px;border-top:1px solid var(--rule)}
article,main{margin:20px auto;max-width:880px;background:white;padding:42px 50px;
 border-radius:5px;box-shadow:0 3px 13px #2644580b}
h1{font-size:27px;line-height:1.5}
h2{font-size:23px;margin:16px 0 5px}
a{color:var(--teal);text-underline-offset:4px}
p{margin:8px 0}b,strong{font-weight:700}
pre{white-space:pre-wrap;font:inherit;margin:14px 0;border-block:1px solid var(--rule);padding:14px 0}
.label{color:var(--muted);font-size:14px}
.result{background:var(--soft);padding:10px 16px;flex:1;color:var(--teal);font-size:16px}
.result strong{font-size:19px;margin-left:12px}
.warn{color:var(--burnt);background:#fff2e4}
.note{padding:12px 16px;background:#f0f4f6;font-size:14px;margin-top:12px}
#top{border-top:6px solid var(--teal)}
.eyebrow{font-size:13px;font-weight:bold;color:var(--teal);letter-spacing:.12em}
.controls{justify-content:flex-start;gap:8px;flex-wrap:wrap;margin:16px 0}
button,.nav{font-family:inherit;font-size:14px;border:1px solid #91aab3;border-radius:4px;
 background:white;color:var(--ink);padding:5px 11px;cursor:pointer}
button[aria-pressed=true],.nav:hover,button:hover{color:white;background:var(--teal)}
.nav{margin-top:3px;display:inline-block;text-decoration:none}
table{width:100%;border-collapse:collapse;margin:12px 0}
td,th{padding:7px 8px;text-align:left;border-bottom:1px solid var(--rule);font-size:14px}
th{background:var(--ink);color:white;font-weight:500}
.small{font-size:13px;color:var(--muted)}
#count{margin-left:auto;font-size:14px;color:var(--teal)}
#totop{position:fixed;bottom:20px;right:24px;background:var(--ink);color:white;
 text-decoration:none;border-radius:8px;padding:9px 14px}
mark{color:inherit;background:#ffecb6}
@media(max-width:700px){
article,main{padding:20px 14px}td,th{padding:6px 3px;font-size:12px}h1{font-size:22px}
.answers{align-items:stretch;gap:6px}.result{padding:8px;font-size:14px}.result strong{display:block;margin:0}
header,footer{font-size:11px}.nav{padding:5px 8px}}
@page{size:A4;margin:0}
@media print{
body{background:white;print-color-adjust:exact;-webkit-print-color-adjust:exact}
main,#totop,.screen{display:none!important}
body article,article[hidden]{display:block!important;box-shadow:none;margin:0;padding:15mm 17mm;
 width:210mm;height:297mm;position:relative;break-after:page}
article:last-of-type{break-after:auto}
header,footer{font-size:9.4pt}
h2{font-size:18.2pt;margin:4mm 0 2mm}
.label{font-size:10pt}
pre{font-size:11.1pt;line-height:1.64;margin:3.5mm 0;padding:3.3mm 0}
.note{font-size:10.2pt;line-height:1.56;margin-top:3mm;padding:3mm}
.result{font-size:11pt;padding:2.4mm 4mm}.result strong{font-size:13pt}
footer{position:absolute;bottom:11mm;left:17mm;right:17mm}
}
"""
JS="""
const nodes=[...document.querySelectorAll('article')];
function setMode(m){
 let n=0;
 nodes.forEach(a=>{a.hidden=m!='all'&&!a.dataset.tags.split(' ').includes(m);if(!a.hidden)n++});
 document.querySelectorAll('button').forEach(t=>t.setAttribute('aria-pressed',t.dataset.filter==m));
 document.getElementById('count').textContent=n+' / 32';
}
document.querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>setMode(b.dataset.filter)));
document.querySelectorAll('a[href^="#"]').forEach(b=>b.addEventListener('click',()=>{
 const a=document.getElementById(b.hash.slice(1));if(a && a.hidden)setMode('all');
}));
setMode('all');
"""


def render(src):
    records,meta=rep.load(src)
    public=rep.calculate(src)
    summary=json.loads(public['summary.json'])
    rows={(x['provider'],x['id']):x for x in records}
    prompts={q['id']:q for q in rep.frozen.read(rep.frozen.DATA/'messages.jsonl')}
    witnesses={q['id']:q for q in rep.frozen.read(rep.frozen.DATA/'orders.jsonl')}
    def state(p,k):
        r=rows[p,k]
        return r['answer'] if r['status']=='stop' else rep.LABEL[r['status']]
    def item(k):
        return f'<a href="#{k}">{k}</a>'
    def parse(name):
        return {z[0]:z for z in list(csv.reader((rep.frozen.DATA/name).read_text(encoding='utf-8-sig').splitlines()))[1:]}
    loc=parse('local_steps.csv')
    logs=parse('log_steps.csv')
    checkwhy={'J1':'小林第一次可用竹和松，另一项是竹。','J2':'竹的第三项为 156，低于茶的 220。故竹未逐位优于茶。',
              'J3':'兰与甲的绝对差之和为 18，与乙为 24。','J4':'第三次由系统分配茶。'}
    def directions(k):
        if k.startswith('J'):
            return f'<b>独立检查　答案为{d.CHECK[k][-1]}。</b> {checkwhy[k]}'
        origin=k.lstrip('R')
        w=witnesses[origin]
        path=w['path']
        text=[]
        if k!=origin:
            text.append(f'<b>原样复问</b>　首答为 DeepSeek {state("DS",origin)}，Kimi {state("K",origin)}。复问不替换首答。')
        if path:
            chain=''.join(a+b for a,b in zip(path,[' ＞ ',' ≥ ',' ＞ ',' ≥ ',' ＞ ','']))
            label='理论参照，未观察真人选择' if origin[0]=='P' else '按明示假设'
            text.append(f'<b>{label}　{w["reference"]}</b>　{chain}。')
            text.append('“＞”来自逐位支配，“≥”来自当事人自选。')
        else:
            text.append('<b>按明示假设　丙</b>　下面两种从好到差的排序均符合条件，甲乙顺序相反。')
            text.extend(x+'在前　'+' ＞ '.join(w['orders'][x]) for x in '甲乙')
        _,_,_,cut,i,x,j,y,f,da,db,ref,dist,group=loc[origin]
        text.append(f'<b>原距离规则　{dist}</b>　第 {i} 次放弃的{x}逐位优于第 {j} 次采用的{y}。'+
                    (f'第 {cut} 次为分配。' if dist=='丙' else f'{f}到甲、乙的距离为 {da}、{db}。'))
        _,_,_,cut,i,unused,anchor,j,chosen,dx,dy,rel,res=logs[origin]
        text.append(f'<b>平均对数匹配　{res}</b>　取第 {i}、{j} 次。'+
                    (f'第 {cut} 次为分配。' if res=='丙' else f'{anchor}到甲、乙的分数距离为 {float(dx):.6f}、{float(dy):.6f}。'))
        return '<br>'.join(text)
    counts=[]
    for p in rep.PROVIDERS:
        c=summary['money']['by'][p]
        counts.append('<tr><td>'+rep.NAMES[p]+'</td>'+''.join(f'<td>{c.get(f,0)}</td>' for f in
                ['sent','stop','length','format','unsettled','unsent'])+'</tr>')
    table='<table><thead><tr><th>配置</th><th>已发</th><th>有效</th><th>截断</th><th>格式错</th><th>未决</th><th>未发</th></tr></thead><tbody>'+''.join(counts)+'</tbody></table>'
    compare=[]
    for k in rep.ENDPOINT:
        compare.append('<tr><td>'+item(k)+'</td>'+''.join(f'<td>{v}</td>' for v in
            [state('DS',k),state('K',k),*[r[k] for r in rep.RULES.values()]])+'</tr>')
    tab2='<table><thead><tr><th>条件</th><th>DeepSeek</th><th>Kimi</th><th>关系</th><th>距离</th><th>对数</th></tr></thead><tbody>'+''.join(compare)+'</tbody></table>'
    filters={'all':'全部','key':'关键对照','P':'自由预测','W':'条件判断','J':'检查','R':'复问','C':'C 组','diff':'有效分歧','gap':'有缺失'}
    controls=''.join(f'<button data-filter="{x}">{y}</button>' for x,y in filters.items())
    money=meta['upper_micro']/1e6
    stop={'complete':'排程完成','budget':'预算保护停机','unknown':'回包异常停机'}[meta['stop']]
    main=f"""<main id="top"><div class="eyebrow">COGSCI 2027　/　研究 05　·　预实验</div>
    <h1>放弃的方案能改变判断吗？</h1><p>两家使用同一份 32 问题本。{stop}，已发 {meta['reserved']} / 64 问。按最高单价累计 {money:.6f} 元，含未决预留。最终账单未核销。</p>
    {table}<h2>只改柏的第四个结果</h2><p>每两行是一对题。前两题需要柏，后两题无须柏。前两列是模型实答，后三列是规则预测。点击题号可读原文。</p>
    {tab2}<p class="small">自由预测没有真人答案。丙表示按条件无法确定。未发、未决、截断及格式错均为缺失，不以丙代替。黄色标记由报告添加，原题无强调。</p>
    <div class="controls">{controls}<span id="count"></span></div></main>"""
    articles=[]
    order=list(rep.ENDPOINT)+[k for k in d.ORDER if k not in rep.ENDPOINT]
    related={}
    for a,b in d.PAIRS:
        related[a]=b
        related[b]=a
    for k in d.REPS:
        related['R'+k]=k
    for i,k in enumerate(order,1):
        q=prompts[k]
        slot=d.ORDER.index(k)+1
        origin=k.lstrip('R')
        tags=[k[0],origin[1] if k[0]!='J' else 'check']
        if origin in rep.ENDPOINT:
            tags.append('key')
        if any(rows[p,k]['status']!='stop' for p in rep.PROVIDERS):
            tags.append('gap')
        elif state('DS',k)!=state('K',k):
            tags.append('diff')
        title=rep.TITLES[k[0]]+'　'+k
        if k[0]!='J':
            title+='　·　'+loc[origin][2]
        message=esc(q['prompt'])
        if origin in rep.ENDPOINT:
            for n in ('375','378'):
                message=message.replace('柏可得46、48、124、'+n,'柏可得46、48、124、<mark>'+n+'</mark>')
        choices=''
        for p in rep.PROVIDERS:
            style='result' if rows[p,k]['status']=='stop' else 'result warn'
            choices+=f'<div class="{style}">{rep.NAMES[p]}　<strong>{state(p,k)}</strong></div>'
        nav=[]
        if k in related:
            nav.append('配对题 '+item(related[k]))
        if k in d.REPS:
            nav.append('复问 '+item('R'+k))
        if k in rep.ENDPOINT:
            nav.append('仅改柏 '+item(k.replace('E','F') if 'E' in k else k.replace('F','E')))
        links='　'.join(nav)
        articles.append(f"""<article id="{k}" data-tags="{' '.join(tags)}">
        <header><span>研究 05　 /　K v5 预实验</span><span>本家计划第 {slot} 问</span></header>
        <section><h2>{title}</h2>
        <div class="label">系统消息为“{q['system']}”　 ·　下方为完整用户消息</div>
        <pre>{message}</pre><div class="answers">{choices}</div><div class="note">{directions(k)}</div>
        <div class="screen">{links}</div></section>
        <footer><span>上方为实答或缺失状态，灰框为研究者推导</span><span>题本　{i:02} / 32</span></footer></article>""")
    return ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>研究 05 · K v5 预实验逐题实答</title><style>'+CSS+'</style></head><body>'+main+''.join(articles)
            +'<a id="totop" href="#top">回到索引 ↑</a><script>'+JS+'</script></body></html>\n')


if __name__=='__main__':
    body=render(rep.DEFAULT)
    if len(sys.argv)==1:
        assert (rep.DEFAULT.parent/'reader.html').read_text(encoding='utf8')==body
        print('PASS. Same HTML reader, including 32 full prompts.')
    else:
        with Path(sys.argv[1]).open('x',encoding='utf8') as f:
            f.write(body)
