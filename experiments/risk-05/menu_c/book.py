"""Portable side-by-side reviewer, with no requests or external assets."""
import csv, json, sys
from html import escape
from pathlib import Path
folder=Path(sys.argv[1])
rows={x['id']:x['prompt'] for x in map(json.loads,(folder/"data/stimuli.jsonl").read_text().splitlines())}
with (folder/"data/predictions.csv").open(encoding="utf-8-sig") as f:
    keys={x['id']:x for x in csv.DictReader(f)}
page=['''<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>同样的选择，多少代价？｜方案 C 双栏题册</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1100px;padding:4vw 24px;background:#f5f4ef;color:#192d35;font:16px/1.75 system-ui,sans-serif}h1,h2{line-height:1.35}h1{font-size:clamp(24px,4vw,40px);margin:14px 0}h2{margin-top:36px;font-size:23px}small,b{color:#15665d}article{background:white;border:1px solid #dbdfda;border-radius:12px;padding:22px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(380px,100%),1fr));gap:14px}summary,a{color:#105c58;cursor:pointer}summary{font-weight:650}mark{background:#ffedbc;color:inherit;border-radius:3px}details{padding:12px 16px;margin:12px 0;background:#e6efeb;border-radius:8px}a{margin-right:1.2em}table{width:100%;font-size:15px}th,td{text-align:left;padding:5px 10px;border-bottom:1px solid #b4ccc5}p:last-child{margin-bottom:0}@media print{h2{break-before:page}section{grid-template-columns:1fr 1fr}details{break-inside:avoid}body{font-size:12px}nav{display:none}}
</style><body>
<small>研究 05　/　方案 C　/　离线设计 · 未发题</small>
<h1>同样的选择，多少代价？</h1>
<p>两栏各是一次独立对话。系统消息均为「请按题目要求作答。」先读两题，再展开理论预测。底色仅标记变化处，标题和标记不进入题面。所有预测均为研究假设，没有模型作答。</p>
<nav><a href="#p">入门</a><a href="#d">固定份数差</a><a href="#x">相反预测</a><a href="#m">相同平均值</a><a href="#u">证据不足</a><a href="#r">分配对照</a><a href="#c">原方案</a></nav>''']
def card(idx,other):
    parts=[]
    for line,line2 in zip(rows[idx].splitlines(),rows[other].splitlines(),strict=True):
        if line==line2: cell=escape(line)
        else:
            assert len(line)==len(line2)
            cell="".join(escape(a) if a==b else "<mark>"+escape(a)+"</mark>" for a,b in zip(line,line2))
        parts.append("<p>"+cell+"</p>")
    return f"<article><small>{idx}</small>"+''.join(parts)+"</article>"
def table(i,j):
    mapper={'S':'甲','R':'乙','?':'未定','inconsistent':'历史不相容','':'不指定'}
    result="<table><tr><th>候选规则</th><th>左题</th><th>右题</th></tr>"
    for key,title in [('sd','按每单位波动的代价推断上下界'),('fee_limit','只按平均份数差推断上下界'),('avg_price','取各次交换比例的平均'),('last_ungated','照搬末次相对排序，不看来源'),('first_ungated','照搬首次相对排序，不看来源')]:
        result+='<tr><td>'+title+'</td>'+''.join('<td>'+mapper[keys[x][key]]+'</td>' for x in (i,j))+'</tr>'
    return result+'</table>'
for tag,title,prefix,src,test,explain in [
 ('p','01　只看相对排序够吗？','P','F','mid','标准差每次相差 20。左题接受少 4 份，拒绝少 8 份。右题接受少 12 份，拒绝少 16 份。今天少 10 份。仅看代价份数也能区分。'),
 ('d','02　放弃的份数相同，减少的波动不同','D','F','mid','两边的均值差都是 6 和 8。左边的标准差差为 30 和 20，右边为 10 和 10。仅比较均值就无法区分。'),
 ('x','03　让两种解释预测相反','X','F','mid','左边接受 12/60，拒绝 14/35。右边接受 6/10，拒绝 8/10。今天要放弃 10 份以降低 20 份标准差。两条规则预测完全相反。'),
 ('m','04　平均代价和平均交换比例都相同','M','F','mid','左题中可接受代价的下界为 7，上界为 8。右题分别为 11 和 12。两边四次平均代价均为 9.5。确定性模型使用最紧的约束，不能排除其他等价算法。'),
 ('r','05　把自主选择换成系统分配','X','R','mid','分配与个人偏好无关时，历史不能提供个人权衡的上下界。只预期菜单的方向差减弱，不要求各题随机作答。'),
 ('c','06　原方案 C 的辨别上限','C0','F','equal','过去均值相同，左边选较稳项，右边选波动较大项。模仿和条件性偏好迁移可以产生同样的行为。')]:
    i,j=[f'{prefix}-{k}-{src}-{test}-0' for k in 'LH']
    page.append(f'<h2 id="{tag}">{title}</h2><section>'+card(i,j)+card(j,i)+'</section><details><summary>展开竞争性预测</summary>'+table(i,j)+'<p>'+explain+'</p></details>')
    if tag=='m':
        page.append('<h2 id="u">附题　两种选择都与历史相容</h2><section>')
        for ix in ['P-U-F-mid-0','N-N-N-mid-0']:page.append(card(ix,ix))
        page.append('</section><details><summary>为什么不能给出唯一预测？</summary>左题的历史把单位代价限制在 0.2 到 0.8，今天的 0.5 在其中。右题没有个人记录。比较两种条件能描述偏移，不能把相同回答当成没有利用历史。</details>')
page.append('<p>本册仅展示基础版。全量题面和运算检查分别见 questions.md、stimuli.jsonl 与 checks.csv。</p></body></html>')
(folder/'paired.html').write_text('\n'.join(page),encoding='utf8')
