"""Build an offline reader from the verified K limit comparison. No remote assets."""
import html,json,sys
import review as rv

DATA=rv.OUT/'data'
def page(data,summary):
    d=rv.m.pilot.design
    obs={(x['arm'],x['id']):x for x in data}
    old={r['id']:r for r in rv.rows(rv.OLD/'observations.csv') if r['provider']=='DS'}
    qs={q['id']:q for q in rv.read(rv.m.pilot.DATA/'messages.jsonl')}
    def line(label,r):
        valid=r['status']=='stop'
        x=r.get('output_tokens',r.get('output',''))
        w=100*int(x or 0)/65536
        width=f'{w:.3f}%'
        return f'''<div class="line"><span>{label}</span><strong class="{'ok' if valid else 'lost'}">{rv.display(r)}</strong>
            <div class="track" aria-hidden="true"><div class="bar {'valid' if valid else 'bad'}" style="width:{width}"></div></div>
            <span class="val">{int(x):,}</span></div>''' if x else f'<p>{label}　{rv.display(r)}</p>'
    titles={'P':'自由预测','W':'条件判断','R':'原样复问'}
    cards=[]
    ids=[k for a,b in d.PAIRS if a[0]=='P' for k in (a,b)]+['RPC01','RPC11','WE00','WF00','WE10','WF10']
    assert len(ids)==len(set(ids))==18
    for k in ids:
        stem=k.lstrip('R'); q=qs[k]
        name=d.PEOPLE[d.meta(stem)[3]-1]
        ref=' · '.join(f'{title} {rule[stem]}' for title,rule in zip(['关系','距离','平均对数'],[d.KEY,d.LOCAL_KEY,d.LOG_KEY]))
        row=''.join(line(t,x) for t,x in [('旧批',old[k]),('短版',obs['S',k]),('长版',obs['L',k])])
        flags=[k[0]]
        if k in summary['only_long']:flags+=['gain']
        if k in summary['both_changed']:flags+=['change']
        if k in summary['long_over']:flags+=['long']
        cards.append(f'''<article data-flags="{' '.join(flags)}">
            <div class="cap"><h2>{k}　{name}</h2><span>{titles[k[0]]}</span></div>
            {row}<p class="note">研究者的参照　{ref}</p>
            <details><summary>完整题面和用量</summary><p>系统消息　{html.escape(q['system'])}</p>
            <div class="question">{html.escape(q['prompt'])}</div>
            <p>短版思考计数　{obs['S',k]['thinking'] or '未记录'}　　长版思考计数　{obs['L',k]['thinking'] or '未记录'}</p>
            </details></article>''')
    css="""
*{box-sizing:border-box} body{margin:0;background:#f3f6f5;color:#163343;font:1rem/1.7 system-ui,"Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:850px;margin:auto;padding:36px 18px 64px}
h1{font-size:clamp(1.55rem,4vw,2.15rem);line-height:1.35;margin:.45em 0}
.eyebrow,.ok{color:#00665b}.lost{color:#a13c13}
h2{font-size:1.16rem;margin:0}p{margin:.55em 0}.note,.eyebrow,.cap span,footer{font-size:.92rem}
.note,footer{color:#425b63}
a{color:#005c58}nav{display:flex;flex-wrap:wrap;gap:6px;margin:22px 0 16px}
button{font:inherit;color:inherit;padding:5px 11px;border:1px solid #9aadb4;border-radius:7px;background:white;cursor:pointer}
button[aria-pressed=true]{background:#144953;color:white;border-color:#144953}button:focus-visible,summary:focus-visible{outline:3px solid #548ec9}
article{background:#fff;border:1px solid #d3e0e0;padding:18px 22px;margin:14px 0;border-radius:12px;break-inside:avoid}
.cap{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:.65rem}
.line{display:grid;grid-template-columns:2.6em 3.6em 1fr 4.3em;align-items:center;gap:7px;margin:3px 0}
.val{text-align:right}.track{position:relative;background:#edf2f2;height:11px;border-radius:2px}
.track:after{content:'';position:absolute;left:25%;top:-3px;bottom:-3px;width:1.5px;background:#324c60}
.bar{height:100%}.valid{background:#168275}.bad{background:#c76735}
details{border-top:1px solid #d7e0e2;padding-top:9px;margin-top:10px}
summary{cursor:pointer;color:#006258}.question{white-space:pre-wrap;background:#f5f8f8;padding:12px 15px}
@media(max-width:470px){main{padding:20px 12px}article{padding:14px 12px}.line{gap:4px;grid-template-columns:2.2em 3.2em 1fr 4.2em}.question{padding:10px}}
@media print{nav{display:none}article{border:1px solid gray}body{background:white}.track,.bar{print-color-adjust:exact}}
"""
    title='输出上限改变了哪些回答？'
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · K v5</title><style>{css}</style><main><header>
<div class="eyebrow">CogSci 2027　/　研究 05　/　K v5　·　官方 DeepSeek Flash 低思考</div>
<h1>{title}</h1>
<p>12 道自由预测首问中，短版有效 <b>{summary["S"]["valid"]}/12</b>，长版有效 <b>{summary["L"]["valid"]}/12</b>。只在长版收到答案的有 {len(summary["only_long"])} 道，其中 {len(summary["only_long_over"])} 道实际超过了短版上限。</p>
<p>三行对应三次独立请求。旧批和新短版的上限是 16,384，新长版是 65,536。条形长度显示含思考的实际输出 token 数，竖线是短版上限。截断没有可计分答案，丙表示模型明确答“无法确定”。</p>
<p class="note">关系、距离、平均对数是事先写下的参照，未发送给模型。自由预测没有真人答案。复问不计入首问。筛选差异和超过上限时仅比较新批自由预测首问。</p>
</header>
<nav>'''+''.join(f'<button aria-pressed="{str(key=="all").lower()}" data-f="{key}">{text}</button>' for key,text in
    [('all','全部 18 组'),('P','自由预测'),('R','复问'),('W','关键判断'),('gain','只长版有效'),('long','长版有效且超过旧限'),('change','均有效但换答')])+'''</nav><div id="count" aria-live="polite">显示 18 组</div>'''+''.join(cards)+'''
<footer>本页仅含脱敏数据，所有题面和作答均可离线阅读。截断、缺失和实际回答分开保留。</footer>
</main><script>
const filters=document.querySelectorAll("button"),cards=document.querySelectorAll("article");
filters.forEach(b=>b.onclick=()=>{let n=0;filters.forEach(a=>a.setAttribute("aria-pressed",String(a===b)));
cards.forEach(c=>{c.hidden=b.dataset.f!=="all"&&!c.dataset.flags.split(" ").includes(b.dataset.f);if(!c.hidden)n++});
document.getElementById("count").textContent=n?"显示 "+n+" 组":"该条件下没有题目。"});
</script></html>'''
if __name__=='__main__':
    data=rv.rows(DATA/'observations.csv')
    result=rv.analyse(data)
    assert result['summary.json']==(DATA/'summary.json').read_bytes()
    out=page(data,json.loads(result['summary.json'])).encode()
    path=rv.OUT/'reader.html'
    if sys.argv[1:]==['write']:rv.save(path,out)
    else:rv.require(out==path.read_bytes())
    print('PASS: 18 items, 36 new answers and 18 original statuses.')
