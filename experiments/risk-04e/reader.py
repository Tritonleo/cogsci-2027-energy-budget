"""Build the offline question browser, exclusively from the archived pilot."""
import io
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from analysis import audit, OUT, json
from export import condition,explain

TEMPLATE = """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>04E ｜ 成功率、平均成果，还是保底？</title>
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
<header><b>04E　/　DeepSeek Flash 低思考</b><small>2026.12.21　·　私有数据　·　离线查阅</small></header>
<h1>成功率、平均成果，还是保底？</h1>
<p>点选一组实际回答，在相同的历史、授权和选项下切换问法。<b>原答</b>是 DeepSeek 输出的甲或乙，达线率和平均保留量由程序从题面独立验算。</p>
<section>
<div class="row"><button data-id="252">过去求稳</button><button data-id="342">过去冒险</button><button data-id="670">04D 提出的例题</button><button data-id="660">平均成果反转</button><button data-id="232">成功率和收益冲突</button><button data-id="317">有无保底</button><button data-id="1361">直接检查</button></div>
<h2>查看全部 1,456 次问答</h2>
<div class="row"><label>题号 <input type="number" min="1" max="1456" id="num" value="252"></label><button id="go">查看</button><button id="prev">上题</button><button id="next">下题</button>
<select id="kind" aria-label="题目类型"><option value="">全部</option><option value="core">核心题</option><option value="check">计算检查</option><option value="repeat">复问</option></select>
<input type="search" id="filter" aria-label="搜索题面" placeholder="搜索题面或条件"><select id="results" aria-label="符合搜索条件的题目"></select></div>
<div id="notice" role="status"></div>
<h2 id="family"></h2><div id="pairs"></div>
<small>点表中的原答可切换题目。稳与险按原始时长波动区分。各题是独立对话。X 代表稳妥项，Y 代表冒险项。A 组版本的两个字母依次表示成功率较高、平均保留量较多的方案。</small>
</section>
<section>
<header><b id="label"></b><span id="other"></span></header>
<p class="muted" id="system"></p><div id="prompt"></div>
<div id="ans" class="accent"></div><p id="note" class="muted"></p>
<details id="more"><summary>展开 DeepSeek 接口返回的推理文字</summary><p class="muted">以下是服务生成的文字，其中的假设和计算可能有误，不能据此确定内部原因。</p><div id="trace"></div></details>
</section>
<footer>04E 单次试点。服务返回的推理文字可能有误，不能作为内部机制的直接证据。缺答与截断单独标记，未发题目只展示计划。本页离线运行，不发送网络请求。</footer>
<script id="records" type="application/json">__DATA__</script>
<script>
'use strict';
const rows=JSON.parse(document.getElementById('records').textContent);
const $=id=>document.getElementById(id);
let current=252;
function button(n,txt){const b=document.createElement('button');b.textContent=txt;b.dataset.id=n;if(n===current)b.className='sel';return b}
function show(n){
 const r=rows[n-1];
 if(!r){$('notice').textContent='请输入 1 至 1456 的整数';return}
 current=n;$('notice').textContent='';$('num').value=n;$('results').value=n;
 $('label').textContent='#'+n+'　'+r.caption;
 $('system').textContent='系统消息　'+r.system;
 $('prompt').textContent=r.prompt;
 $('ans').textContent='原答　'+r.reply;
 $('note').textContent=r.rate+'　状态 '+r.status+'　·　推理 '+r.tokens+' token';
 $('more').open=false;$('trace').textContent=r.trace;
 $('other').replaceChildren();
 if(r.module!=='check'){
  const alt=rows.find(z=>z.module==='core'&&z.family===r.family&&z.item===r.item&&z.variant===r.variant&&z.layout===r.layout&&z.history!==r.history&&z.role===r.role&&z.condition===r.condition);
  if(alt)$('other').append(button(alt.seq,'改为过去'+(alt.history==='X'?'求稳':'冒险')+' #'+alt.seq+' '+alt.reply))
 }
 const peer=r.repeat_of || rows.find(z=>z.repeat_of===n)?.seq;
 if(peer)$('other').append(button(peer,(r.repeat_of?'看首问 #':'看复问 #')+peer+'  '+rows[peer-1].reply));
 $('pairs').replaceChildren();
 const isCheck=r.module==='check';
 $('family').textContent=isCheck?'直接计算对照':'同一条件下的首问对照';
 const group=rows.filter(z=>z.module===(isCheck?'check':'core')&&z.family===r.family&&z.item===r.item&&z.layout===r.layout&&z.history===r.history);
 const table=document.createElement('table');
 const tr=table.insertRow();
 for(const title of isCheck?['版本','成功率','平均收益']:['版本与条件','预测本人','替他决定']){
   const th=document.createElement('th');th.textContent=title;tr.append(th)
 }
 for(const code of [...new Set(group.map(z=>z.variant))].sort()){
   for(const c of ['M','F']){
     const line=group.filter(z=>z.condition===c&&z.variant===code);
     if(!line.length)continue;
     const row=table.insertRow();
     const name=code==='G'?'有保底':code==='N'?'无保底':code;
     row.insertCell().textContent=name+' · '+line[0].line+'分'+(c==='M'?' 只记录':' 会作废');
     for(const role of isCheck?['R','E']:['P','D']){
       const z=line.find(a=>a.role===role);
       row.insertCell().append(button(z.seq,z.reply+'  #'+z.seq))
     }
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
update();show(252);
</script></body></html>
"""


def render():
    rows,end=audit()
    assert len(rows)==1456
    result=[]
    for r in rows:
        a=r['a']

        d={k:r[k] for k in ('seq','system','prompt','X','line','module','condition','layout','item','role','repeat_of','history','family','variant','status')}
        d.update(rate=explain(r),reply=a.get('answer','') or '—',trace=a.get('reasoning_content',''),tokens=a.get('reasoning_tokens','—'),caption=condition(r))
        result.append(d)
    data=json.dumps(result,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    assert json.loads(data)==result
    return TEMPLATE.replace('__DATA__',data).encode()


if __name__=='__main__':
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        z.writestr(ZipInfo('04E.html',(2026,12,21,21,25,0)),render(),compress_type=ZIP_DEFLATED)
    (OUT/'04E.zip').write_bytes(buf.getvalue())
