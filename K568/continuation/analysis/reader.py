"""Optional standalone reader. Local pandoc only. No scripts, external assets or data fetches."""
from analyse import *
from html import escape
import subprocess
def html():
    body=subprocess.check_output(['pandoc','-f','gfm','-t','html5','--wrap=none','--no-highlight',str(C/'REPORT.md')]).decode()
    style="""body{margin:0;background:#f5f5f1;color:#182e34;font-family:system-ui,'Noto Sans CJK SC',sans-serif;line-height:1.85;font-size:16px}main{max-width:960px;margin:auto;padding:16px 4vw 84px}h1,h2,h3{line-height:1.45;color:#0b4850}h1{margin:28px 0 20px;font-size:clamp(24px,4vw,36px)}h2{font-size:23px;border-top:1px solid #b9c9c4;padding-top:24px;margin-top:40px}h3{font-size:18px}strong{color:#094c54}a{color:#005f63}nav{position:sticky;top:0;padding:8px 4vw;background:#103e44;color:white;z-index:1}nav a{color:white;margin-right:1.2em}blockquote,details{background:#fff;padding:12px 20px;border-left:3px solid #68a29b;margin:12px 0}summary{cursor:pointer;font-weight:600}pre{white-space:pre-wrap;font:inherit}table{display:block;max-width:100%;overflow-x:auto;border-collapse:collapse;line-height:1.55;font-variant-numeric:tabular-nums}th,td{padding:8px 12px;white-space:nowrap;border-bottom:1px solid #cfdcd6;background:#fff}th{background:#e2ece9}tr:nth-child(even) td{background:#f0f5f3}#links a{display:inline-block;padding:3px 10px;margin:3px;border:1px solid #b9c9c4;background:white}h2,details{scroll-margin-top:64px}small{color:#516666}@media print{nav,#links{display:none}details{break-inside:avoid}main{padding:0}body{font-size:12px}}"""
    s=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>K 版正式结果与逐题问答</title><style>'+style+'</style><body><nav><a href="#report">完整报告</a><a href="#links">全部题组</a><a href="#K13">K13 实例</a><a href="#reissued">四次补发</a></nav><main id="report"><small>CogSci 2027 · 2026-12-29 · 官方 DeepSeek Flash · 双轮及缺失敏感性核对</small>',body,'<h2 id="reissued">原始未决与补发</h2><p>以下四项的首次派发未得到终答。原始尝试在费用表中保留。下列为第二次尝试。</p>']
    rr=rows(C/'data/replacement/questions_answers.csv')
    for n in [324,328,329,330]:
        z=rr[n-1];s.append('<p>'+str(n)+'　'+escape(z['id'])+'　'+('HTTP 503'if n==330 else '流中断')+' → 补发回答 <strong>'+escape(z['answer'])+' · '+z['response']+'</strong></p>')
    s.append('<h2 id="links">304 个题面，568 个有效回答</h2><p>按组查阅，展开任一题可看中文原文。系统指令统一为“请按题目要求作答。”数字是全局设计位置。核查只问一次。</p><div id="links-nav">')
    by=defaultdict(list)
    for r in rr:by[r['group']].append(r)
    s.append(' '.join('<a href="#'+g+'">'+g+'</a>' for g in sorted(by))+'</div>')
    for g in sorted(by):
        s.append('<h2 id="'+g+'">'+g+'　<small><a href="#links">返回索引</a></small></h2>')
        for id in sorted(set(z['id'] for z in by[g])):
            ans=sorted([z for z in by[g] if z['id']==id],key=lambda r:r['rep'])
            ansline='　·　'.join('#'+z['index']+(' 补发' if int(z['index']) in [324,328,329,330] else '')+' '+z['answer']+' ('+(z['response']or ('核查正确' if z['fact_correct']=='1'else'核查错误'))+')'for z in ans)
            s.append('<details><summary>'+escape(id)+'　'+escape(ansline)+'</summary><pre>'+escape(ans[0]['prompt'])+'</pre></details>')
    s.append('</main></body></html>')
    z='\n'.join(s);assert z.count('<details>')==304 and '<script'not in z and '<img'not in z
    (C/'K568-report.html').write_text(z)
if __name__=='__main__':html()
