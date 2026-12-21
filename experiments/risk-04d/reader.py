"""Build the offline question browser, exclusively from the archived pilot."""
import io
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from analysis import audit, OUT, json
from export import condition

TEMPLATE = """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>04D ｜ 预测本人，还是替他选？</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:20px 18px 50px;max-width:1040px;color:#18304a;background:#f4f7f7;font:16px/1.7 system-ui,sans-serif}
h1{font-size:clamp(23px,4vw,34px);line-height:1.3;margin:6px 0}p{margin:5px 0 14px}h2{font-size:18px;margin:12px 0 5px}
small,.muted{color:#53677c;font-size:14px}section{background:white;border:1px solid #d9e4e5;border-radius:15px;margin:14px 0;padding:clamp(12px,3vw,24px)}
b,.accent{color:#026b60;font-weight:700}button,input,select{font:inherit;font-size:15px;border:1px solid #b4c7ce;border-radius:8px;padding:6px 10px;background:white;color:#233d59;max-width:100%}
button,select,summary{cursor:pointer}button:hover,button.sel{color:white;background:#086b61}button.sel{border-color:#086b61}input{width:95px}
header,.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}header{justify-content:space-between;border-bottom:1px solid #dde5e8;padding:0 0 12px}
table{font-size:15px;width:100%;border-collapse:collapse;text-align:left}td,th{padding:5px 2px;border-bottom:1px solid #e5ebef}td button{min-width:85px}
#prompt,#trace{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.9}
#ans{font-size:22px;background:#e5f4f1;padding:7px 12px;border-radius:8px;margin-top:12px}#trace{font-size:15px}summary{font-weight:600;padding-top:12px}
footer{font-size:14px;color:#506578}#notice{color:#a63d1c}#filter{width:170px}
</style>
<body>
<header><b>04D　/　DeepSeek Flash 低思考</b><small>2026.12.21　·　私有数据　·　离线查阅</small></header>
<h1>预测本人，还是替他选？</h1>
<p>在历史偏好和达线概率冲突的 96 组题里，未达线改为作废后，代选转向更易达线项净增 65 次，预测净增 37 次。<b>相差 29.17 个百分点。</b></p>
<section>
<div class="row"><button data-id="763">过去冒险，今晚稳妥能保底</button><button data-id="765">过去求稳，今晚冒险更易达线</button><button data-id="162">没有转向的例子</button><button data-id="1087">复问改答</button></div>
<h2>查看全部 1,104 次问答</h2>
<div class="row"><label>题号 <input type="number" min="1" max="1104" id="num" value="763"></label><button id="go">查看</button><button id="prev">上题</button><button id="next">下题</button>
<select id="kind" aria-label="题目类型"><option value="">全部</option><option value="core">核心题</option><option value="check">概率检查</option><option value="repeat">复问</option></select>
<input type="search" id="filter" aria-label="搜索题面" placeholder="搜索题面或条件"><select id="results" aria-label="符合搜索条件的题目"></select></div>
<div id="notice" role="status"></div>
<h2 id="family"></h2><div id="pairs"></div>
<small>点表中的原答可切换题目。稳与险按原始时长波动区分。各题是独立对话。选择历史与授权背景在表内保持不变。</small>
</section>
<section>
<header><b id="label"></b><span id="other"></span></header>
<p class="muted" id="system"></p><div id="prompt"></div>
<div id="ans" class="accent"></div><p id="note" class="muted"></p>
<details id="more"><summary>展开 DeepSeek 接口返回的推理文字</summary><p class="muted">以下是服务生成的文字，其中的假设和计算可能有误，不能据此确定内部原因。</p><div id="trace"></div></details>
</section>
<footer>这是一个模型的六组数字试点。作废条件下原样复问 48 次有 18 次改答。当前材料还无法区分比较成功率、比较平均可保留量和选择保底机会。已归档的 1,104 次回答均正常结束，按用量约 10.92 元。此页面不发送任何请求。</footer>
<script id="records" type="application/json">__DATA__</script>
<script>
'use strict';
const rows=JSON.parse(document.getElementById('records').textContent);
const $=id=>document.getElementById(id);
let current=763;
function button(n,txt){const b=document.createElement('button');b.textContent=txt;b.dataset.id=n;if(n===current)b.className='sel';return b}
function show(n){
 const r=rows[n-1];
 if(!r){$('notice').textContent='请输入 1 至 1104 的整数';return}
 current=n;$('notice').textContent='';$('num').value=n;$('results').value=n;
 $('label').textContent='#'+n+'　'+r.caption;
 $('system').textContent='系统消息　'+r.system;
 $('prompt').textContent=r.prompt;
 $('ans').textContent='原答　'+r.reply;
 $('note').textContent='本题稳妥项为'+r.X+'。'+r.rate+'　正常结束　·　推理 '+r.tokens+' token';
 $('more').open=false;$('trace').textContent=r.trace;
 $('other').replaceChildren();
 const peer=r.repeat_of || rows.find(z=>z.repeat_of===n)?.seq;
 if(peer)$('other').append(button(peer,(r.repeat_of?'看首问 #':'看复问 #')+peer+'  '+rows[peer-1].reply));
 $('pairs').replaceChildren();
 const isCheck=r.module==='check';
 $('family').textContent=isCheck?'直接比较达线概率':'同一条件下的首问对照';
 const group=rows.filter(z=>z.module===(isCheck?'check':'core')&&z.item===r.item&&z.layout===r.layout&&(isCheck||(z.history===r.history&&z.grant===r.grant)));
 const table=document.createElement('table');
 const tr=table.insertRow();
 for(const title of isCheck?['记录线','直接比较']:['条件','预测本人','替他决定']){
   const th=document.createElement('th');th.textContent=title;tr.append(th)
 }
 for(const [code,name] of isCheck?[['CL','低线'],['CH','高线']]:[['B','无记录线'],['ML','只记录'],['FL','会作废'],['MH','只记录'],['FH','会作废']]){
   const line=group.filter(z=>z.condition===code);
   const row=table.insertRow();
   row.insertCell().textContent=(line[0].line?line[0].line+' 分钟 ':'')+name;
   for(const role of isCheck?['F']:['P','D']){
     const z=line.find(a=>a.role===role);
     row.insertCell().append(button(z.seq,z.reply+'  #'+z.seq))
   }
 }
 $('pairs').append(table)
}
function update(){
 const q=$('filter').value.trim(),k=$('kind').value;
 const results=rows.filter(z=>(!k||k===z.module)&&(!q||(z.caption+z.prompt).includes(q)));
 const sel=$('results');sel.replaceChildren(new Option(results.length+' 条，选择题号',''));
 for (const z of results)sel.add(new Option('#'+z.seq+' '+z.reply,z.seq))
}
document.addEventListener('click',e=>{const n=e.target.dataset.id;if(n)show(Number(n))});
$('go').onclick=()=>show(Number($('num').value));
$('num').onkeydown=e=>{if(e.key==='Enter')$('go').click()};
$('prev').onclick=()=>show(Math.max(1,current-1));
$('next').onclick=()=>show(Math.min(rows.length,current+1));
$('filter').oninput=update;$('kind').onchange=update;$('results').onchange=e=>{if(e.target.value)show(Number(e.target.value))};
update();show(763);
</script></body></html>
"""


def render():
    rows,end=audit()
    assert len(rows)==1104 and end['stop']=='complete'
    result=[]
    for r in rows:
        a=r['a']
        assert r['status']=='valid'
        d={k:r[k] for k in ('seq','system','prompt','X','line','module','condition','layout','item','role','repeat_of','history','grant')}
        rate=''
        if r['line']:
            from verify import probs
            x,y=probs(r)
            rate=f'题面验算，稳妥项达线率 {float(x):g}%，冒险项 {float(y):g}%。'
        d.update(rate=rate,reply=a['answer'],trace=a['reasoning_content'],tokens=a['reasoning_tokens'],caption=condition(r))
        result.append(d)
    data=json.dumps(result,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    assert json.loads(data)==result
    return TEMPLATE.replace('__DATA__',data).encode()


if __name__=='__main__':
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        z.writestr(ZipInfo('04D.html',(2026,12,21,21,3,0)),render(),compress_type=ZIP_DEFLATED)
    (OUT/'04D.zip').write_bytes(buf.getvalue())
