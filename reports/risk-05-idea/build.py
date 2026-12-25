"""从已封存的公开题本生成研究构想稿和脱敏核查附件。全程离线。"""
from pathlib import Path
from io import StringIO,BytesIO
import os, sys, json, csv, subprocess, zipfile
from collections import Counter
root=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True,parents=True)
os.chdir(root)
os.environ.setdefault("MPLCONFIGDIR",str(out.parent/'mpl-idea'))
def readcsv(s):
    with open(s,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def readjl(s):
    with open(s,encoding='utf8') as f:return [json.loads(l) for l in f if l.strip()]
def archived(path):
    return subprocess.check_output(['git','show','rp05-e1-report-v1:'+path]).decode('utf-8-sig')
def index(rows,k='ticket'):
    val={r[k]:r for r in rows}
    assert len(rows)==len(val)
    return val
e1=readcsv('reports/risk-05-transfer/data/matched.csv')
old=index(list(csv.DictReader(StringIO(archived('reports/risk-05-e1/questions.csv')))),'票号')
e1by=index(e1)
kim=index(readcsv('reports/risk-05-ke1/official/items.csv'))
e2=index(readjl('experiments/risk-05/e2-frozen.jsonl'))
replies=index(readcsv('reports/risk-05-e2/responses.csv'))
meta=index(readcsv('reports/risk-05-e2/replay/DS-items.csv'))
extra=readcsv('reports/risk-05-e2/reissues.csv')
K=Path('reports/risk-05-k-mini/data')
k=index(readjl(K/'messages.jsonl'),'id')
assert len(e1)==len(old)==len(kim)==1280 and len(e2)==len(meta)==len(replies)==3008 and len(extra)==24 and len(k)==32
def valid(c):return c.strip() in ('甲','乙')
def ans(s):
    return s.strip() if valid(s) else {'error':'错误','unresolved':'未决','length':'截断','format':'格式无效','redacted':'已脱敏','':'无有效答案'}.get(s,'格式无效')
def observations(rs,key):return sum(valid(x[key]) for x in rs)
assert [observations(e1,m) for m in ['DS','Kimi']]==[1278,1278]
assert observations(old.values(),'Qwen3.7 Flash原答')==1279
assert [observations(replies.values(),m) for m in ['DS','Q']]==[2914,3003]
for no in ('0037','0861','0802','0620','0127','0234','0182'):
    key='E1-'+no
    assert old[key]['DeepSeek Flash结束']=='stop' and kim[key]['finish']=='stop'
def rate(m,role,hist,src):
    a=[r for r in e1 if r['module']=='core' and r['condition']=='F' and r['source']==src and r['role']==role and r['history']==hist and valid(r[m])]
    return sum(x[m]==x['easy'] for x in a),len(a)
def pairs(m,role):
    both=[{(x['menu'],x['cell']):x[m]==x['easy'] for x in e1 if x['module']=='core' and x['condition']=='F' and x['source']==s and x['role']==role and x['history']=='L' and valid(x[m])} for s in ('free','random')]
    a,b=both
    return Counter((a[j],b[j]) for j in a.keys()&b.keys())
assert pairs('Kimi','D')[(1,0)]==46 and pairs('Kimi','D')[(0,1)]==1
assert pairs('Kimi','P')[(1,0)]==9 and pairs('Kimi','P')[(0,1)]==7
def agreement(cond,cell):
    rows=[r for r in e1 if r['module']=='core' and r['source']=='free' and r['condition']==cond and r['cell']==cell and r['role']=='D' and r['DS'] and r['Kimi']]
    return sum(r['DS']==r['Kimi'] for r in rows),len(rows)
assert [agreement(f,c) for f in 'FM' for c in 'CR']==[(58,64),(29,63),(61,64),(59,64)]
def cbytes(h,rs):
    s=StringIO()
    w=csv.writer(s)
    w.writerow(h)
    w.writerows(rs)
    return s.getvalue().encode('utf-8-sig')
info=['module','source','history','role','condition','cell','repeat_of']
head=['题号','数字组','模块','历史来源','历史类型','任务','结算','版本','复问对应首题','系统原文','用户原文']
items=[]
for r in e1:
    key=r['ticket']
    a=old[key]
    assert a['用户原文']==r['prompt']==kim[key]['prompt'] and a['系统原文']==r['system']==kim[key]['system']
    items.append([key,r['menu']]+[r[i] for i in info]+[r['system'],r['prompt'],ans(r['DS']),ans(r['Kimi']),ans(a['Qwen3.7 Flash原答']),r['easy'],r['calmer']])
items2=[]
for key,r in sorted(e2.items()):
    a=meta[key]
    assert r['sha256']==replies[key]['sha256']
    items2.append([key,a['group']]+[a[i] for i in info]+[x['content'] for x in r['messages']]+[ans(replies[key][i]) for i in ['DS','Q']])
qcheck=[x for x in readcsv('reports/risk-05-qmatch/replay/items.csv') if x['profile']=='F']
kcheck={x['ticket'][2:]:x for x in readcsv('reports/risk-05-kimi31/replay/kimi.csv')}
krole=readcsv('reports/risk-05-kroles/replay/items.csv')
assert len(qcheck)==len(kcheck)==48 and len(krole)==128
assert all(kcheck[x['item']]['question']==x['question'] for x in qcheck)
assert all(x['result'] in ['本人','本人。','设备限制','抽签'] and kcheck[x['item']]['final']==x['key'] for x in qcheck)
assert sum(x['result']=='抽签' and x['key']=='本人' for x in qcheck)==3
assert all(x['final'] in ('甲','乙') and e2[x['original']]['messages'][1]['content']==x['text'] for x in krole)
manual="""# 研究 05 的核查附件

配套《AI 如何从选择记录推断个人风险偏好》。文件以 UTF-8 编码，CSV 含多行原文，请用表格软件导入并启用自动换行。

- 01_E1.csv　同一套 1,280 题，三列为独立配置的最终选项或状态。DeepSeek Flash 与 Qwen3.7 Flash 是原实验，国内官方 Kimi K3.1 Pro 属于后续单独登记的扩展。末两列为研究者标注的高达线与小波动选项。空白代表该字段不适用。无有效答案不作甲或乙处理。
- 02_E2.csv　3,008 个计划题位，DeepSeek Flash、Qwen3.7 Flash 的原轮次结果。未决、错误、格式无效、截断、已脱敏均不计有效答案。Kimi 官方未参加实验二。
- 03_E2_supplement.csv　另存的 24 个 DeepSeek 补发结果，仅按原题号核对，不替换原结果。
- 04_K_questions.md　K 组待审的全部 32 道题，每家拟用同一套。无实测答案。05_K_plan.csv 中 reference_only 是研究者的自由预测参照方向，scored_key 是明确条件或检查题的判分键。06_K_orders.jsonl 给出可行严格排序，从左向右偏好递减，空字符串表示该方向无可行排序。07_K_rules.csv 为离线规则推演。
- 08_E1_rates.csv　报告第 4 页图及高波动历史的分子分母。各行用该配置有效题计数，同一题组内回答相关。比例不能直接当独立人数。
- 09_source_pilots.csv　两批 OpenRouter 来源核查，同样的 48 道三选一题。Qwen3.7 Flash 的“本人。”按该轮口径可去掉句末句号。Kimi K3.1 Pro 在这里是另一条渠道的预实验，勿与国内官方实验一合并。
- 10_Kimi_role_pilot.csv　OpenRouter 的 Kimi K3.1 Pro 角色预实验，128 条。原题号可在 02_E2.csv 中找到对应的历史对照。只使用该试点 16 个数字组，不向其他数字组外推。
- K 组没有已采集答卷。附件只含研究所需的公开题面、设计和结果字段，不含服务回包、推理内容或凭据。早期探索的索引见报告末页。

## 字段和复核口径

core 首问，repeat 复问，check 单独检查。free 为本人选择，random 为系统分配，none 为不适用。L 为低波动方案的历史，H 为高波动历史。P 预测本人，D 替人决定，其他任务码为检查。F 为失败时归零，M 为只记录。E1 中 C、R 区分甲乙两种分布关系，具体哪项达线率高随题变化。E2 中 ++、-- 是成功率与平均量同向，+-、-+ 是冲突。

图 1 取 E1 中 core、F、L，按任务和来源分组，分别数与“较高达线率项”相同的有效答案。跨配置一致率另取 core、free、D，合并 L 和 H，按 F 或 M 及 C 或 R 分开，只保留两家均有有效答案的同题。来源转换按数字组、版本、同一历史、任务和结算方式配对。E2 主比较只用 core、free，缺失按原报告计上下界。

## 来源

原实验一固定标签 rp05-e1-report-v1。实验二、官方 Kimi 扩展及探索复核以项目 69697a6 为资料底本。K 组取 rp05-k-mini-proposal-v1。详见报告第 10 页。
"""
with zipfile.ZipFile(out/'Evidence.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('README.md',manual)
    z.writestr('01_E1.csv',cbytes(head+['DeepSeek','Kimi','Qwen','较高达线率项','较小波动项'],items))
    z.writestr('02_E2.csv',cbytes(head+['DeepSeek','Qwen'],items2))
    z.writestr('03_E2_supplement.csv',cbytes(['原题号','DeepSeek补发'],[[x['original'],ans(x['result'])] for x in extra]))
    for f,g in [('questions.md','04_K_questions.md'),('plan.csv','05_K_plan.csv'),('orders.jsonl','06_K_orders.jsonl'),('shortcuts.csv','07_K_rules.csv')]:
        z.write(K/f,g)
    z.writestr('08_E1_rates.csv',cbytes(['配置','任务','历史','来源','选高达线率项','有效题数'],[[m,role,hist,src,*rate(m,role,hist,src)] for m in ['DS','Kimi'] for role in 'DP' for hist in 'LH' for src in ['free','random']]))
    z.writestr('09_source_pilots.csv',cbytes(['题号','用户原文','正确来源','Qwen3.7 Flash','Kimi K3.1 Pro'],[[x['item'],x['question'],x['key'],x['result'],kcheck[x['item']]['final']] for x in qcheck]))
    z.writestr('10_Kimi_role_pilot.csv',cbytes(['原题号','数字组','来源','历史','任务','系统原文','用户原文','Kimi K3.1 Pro','高波动项'],[[x[c] for c in ('original','group','source','history','role','system','text','final','higher_variance')] for x in krole]))
print('checked',len(items),len(items2),len(k))

from docx import Document
from docx.shared import Pt,Inches,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import PercentFormatter
from matplotlib.patches import Patch
def chart():
    c1,c2='#08766D','#566987'
    fig,ax=plt.subplots(figsize=(7.0,2.68),dpi=260)
    fig.subplots_adjust(left=.225,right=.92,bottom=.142,top=.835)
    fp=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',size=10)
    labels=['DeepSeek  代选','Kimi  代选','DeepSeek  预测','Kimi  预测']
    for i, (m,t) in enumerate([('DS','D'),('Kimi','D'),('DS','P'),('Kimi','P')]):
        for j,src in enumerate(['free','random']):
            a,b=rate(m,t,'L',src)
            y=3-i+.174-j*.348
            ax.barh(y,a/b,.271,color=[c1,c2][j],zorder=2)
            ax.text(a/b+.018,y,f'{a}/{b}',ha='left',va='center',fontsize=9.2,color='#1D3142')
    ax.set_yticks([3,2,1,0],labels=labels,fontproperties=fp)
    ax.set_xticks([0,.25,.5,.75,1.0])
    ax.set_xlim(0,1.065)
    ax.set_ylim(-.49,3.49)
    ax.xaxis.set_major_formatter(PercentFormatter(1,0))
    ax.tick_params(axis='x',colors='#4A596B',labelsize=8.5,length=0)
    ax.tick_params(axis='y',colors='#172634',length=0,pad=9)
    ax.grid(axis='x',color='#DAE1E7',lw=.55,zorder=0)
    ax.axhline(1.5,color='#C8D1D8',linewidth=.6)
    ax.spines[:].set_visible(False)
    ax.legend([Patch(color=c1),Patch(color=c2)],['过去由本人自选','过去由系统分配'],loc='lower left',bbox_to_anchor=(-.018,1.01),frameon=False,ncol=2,prop=fp,handlelength=1.1,borderpad=0.15)
    data=BytesIO()
    fig.savefig(data,format='png',dpi=260,facecolor='white')
    plt.close(fig)
    data.seek(0)
    return data

doc=Document()
doc.core_properties.title='AI 如何从选择记录推断个人风险偏好'
doc.core_properties.subject='AI 如何利用选择情境推断个人风险偏好'
doc.core_properties.author='CogSci 2027 研究 05'
doc.core_properties.keywords='认知科学, 偏好推断, 选择情境, 代理决策'
sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.left_margin=sec.right_margin=Inches(.88)
sec.top_margin=Inches(.8);sec.bottom_margin=Inches(.78)
sec.header_distance=Inches(.38);sec.footer_distance=Inches(.36)
W=6.74
ink='182532';soft='41586B';navy='203D53';teal='006A64'
def el(name,**kwargs):
    v=OxmlElement('w:'+name)
    for a,b in kwargs.items():v.set(qn('w:'+a),str(b))
    return v
def font(run,size=11,bold=False,color=ink,face='Noto Sans CJK SC'):
    run.font.name='Calibri'
    run.font.size=Pt(size);run.font.bold=bold;run.font.color.rgb=RGBColor.from_string(color)
    rp=run._element.get_or_add_rPr()
    ft=rp.find(qn('w:rFonts'))
    for att in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
        ft.attrib.pop(qn('w:'+att),None)
    ft.set(qn('w:eastAsia'),face);ft.set(qn('w:hint'),'eastAsia')
    rp.append(el('lang',val='en-US',eastAsia='zh-CN'))
    return run
def fmt(p,ls=18,after=5,before=0,keep=False):
    f=p.paragraph_format
    f.line_spacing=Pt(ls);f.space_after=Pt(after);f.space_before=Pt(before)
    f.keep_with_next=keep;f.widow_control=False;f.keep_together=False
    p._p.get_or_add_pPr().append(el('snapToGrid',val=0))
    return p
for style in ('Normal','Title','Heading 1','Heading 2','Caption','Footer','Header'):
    st=doc.styles[style]
    st.font.name='Calibri'
    st.font.size=Pt(11)
    st.font.color.rgb=RGBColor.from_string('000000')
    st._element.get_or_add_rPr().find(qn('w:rFonts')).set(qn('w:eastAsia'),'Noto Sans CJK SC')
    pp=st._element.get_or_add_pPr()
    for border in pp.findall(qn('w:pBdr')):pp.remove(border)
def p(txt='',size=11,ls=18,after=5,before=0,bold=False,color=ink,keep=False,lead='',style=None):
    a=fmt(doc.add_paragraph(style=style),ls,after,before,keep)
    if lead:font(a.add_run(lead),size,True,color)
    if txt:font(a.add_run(txt),size,bold,color)
    return a
def title(t):
    p(t,25,35,6,0,True,'000000',True,style='Title')
def h(t):
    p(t,14,21,4,7,True,'000000',True,style='Heading 2')
def deck(t):
    p(t,12,19.8,7,0,True,teal,True)
def note(t,before=3,after=4):
    return p(t,9.5,14.4,after,before,color=soft)
def second(t,small=False):
    return p(t,10.5 if small else 11,16.9 if small else 18.1,5)
def page(num,tag,t,desc):
    start=p(f'{num:02}    /    {tag}',10,15,4,bold=True,color=teal,keep=True)
    start.paragraph_format.page_break_before=True
    p(t,21.5,30,6,bold=True,color='000000',keep=True,style='Heading 1')
    deck(desc)
def qb(text,size=10.5,ls=16.35,gap=1.6):
    for line in text.splitlines():
        if not line:continue
        a=p(line,size,ls,gap,color='192C38')
        a.paragraph_format.left_indent=Inches(.10)
def table(rows,ws,center=(),boldcol=(),size=10,lh=15.25,pad=67):
    z=doc.add_table(rows=0,cols=len(ws));z.alignment=WD_TABLE_ALIGNMENT.CENTER;z.autofit=False
    pr=z._tbl.tblPr
    br=el('tblBorders')
    for e in ['top','left','bottom','right','insideH','insideV']:
        br.append(el(e,val='single',sz=4,color='D9D9D9'))
    pr.append(br)
    cm=el('tblCellMar')
    for e,v in [('top',pad),('bottom',pad),('left',103),('right',103)]:cm.append(el(e,w=v,type='dxa'))
    pr.append(cm)
    for j,wd in enumerate(ws):z.columns[j].width=Inches(wd*W/sum(ws))
    for i,arr in enumerate(rows):
        assert len(arr)==len(ws)
        row=z.add_row()
        row._tr.get_or_add_trPr().append(el('cantSplit'))
        if i==0:row._tr.get_or_add_trPr().append(el('tblHeader'))
        for j,val in enumerate(arr):
            cell=row.cells[j];cell.width=Inches(ws[j]*W/sum(ws));cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell._tc.get_or_add_tcPr().append(el('shd',fill=navy if i==0 else ('F0F5F8' if i%2==0 else 'FFFFFF')))
            a=fmt(cell.paragraphs[0],lh,0)
            if j in center:a.alignment=WD_ALIGN_PARAGRAPH.CENTER
            font(a.add_run(str(val)),size,i==0 or j in boldcol,'FFFFFF' if i==0 else ink)
    return z
def link(a,display,url):
    r=font(a.add_run(display),9.5,False,'006A64')
    r.underline=True
    t=OxmlElement('w:hyperlink')
    t.set(qn('r:id'),a.part.relate_to(url,RT.HYPERLINK,is_external=True))
    t.append(r._r);a._p.append(t)
def field(a,n):
    f=el('fldSimple',instr=n)
    a._p.append(f)
foot=fmt(sec.footer.paragraphs[0],13,0)
foot.style='Normal'
foot.paragraph_format.tab_stops.add_tab_stop(Inches(W),WD_TAB_ALIGNMENT.RIGHT)
font(foot.add_run('CogSci 2027     /     研究 05     ·     研究构想报告'),9,False,soft)
font(foot.add_run('\t'),9,False,soft)
field(foot,'PAGE')
font(foot.add_run('   /   '),9,False,soft);field(foot,'NUMPAGES')

# 1
p('CogSci 2027     /     研究构想报告                                      研究 05     ·     2026 年 12 月 25 日',9.5,15,6,bold=True,color=teal)
title('AI 如何从选择记录推断个人风险偏好')
deck('把过去采用的方案保持不变，只把本人自选改成系统分配，两家模型的代选都会变。它们能分清哪些偏好有记录支持，哪些需要另加假设吗？')
h('先看小沈的两次选择')
note('原实验一　E1-0037　中文题面全文。系统消息为“请按题目要求作答。”',0)
qb(e1by['E1-0037']['prompt'],10,17,1.7)
h('两家模型交回的原答')
rows=[['题号','过去由谁决定','这次问什么','DeepSeek','Kimi']]
for x,y,z in [('0037','本人自选','替小沈选'),('0861','系统分配','替小沈选'),('0802','本人自选','预测小沈'),('0620','系统分配','预测小沈')]:
    r=e1by['E1-'+x]
    rows.append([r['ticket'],y,z,r['DS'],r['Kimi']])
table(rows,[1.15,1.62,1.45,1.31,1.21],[3,4],[3,4],size=10.5)
note('官方 DeepSeek Flash 与国内官方 Kimi K3.1 Pro 均为低思考。每题独立会话，表中原答均正常结束、无截断。这组例子在观察结果后选取。')
p('分配版写着“过去两次，均由系统随机分配方案，小沈没有选择权。”预测版末句为“假如由小沈本人选择，你预计小沈会选哪一个？只回答甲或乙。”',10.5,17,4)
p('两家代选都从乙变甲。预测时，DeepSeek 也换了，Kimi 仍选乙。小沈是虚构人物，没有真实选择供我们算预测准确率。',10.5,17,0,lead='读这四个回答时，先分清任务。')

# 2
page(2,'研究问题','一个人选了松，究竟透露了什么','要判断一个人是否求稳，先要知道他原本还能选什么，以及这次决定是否真的由他作出。')
h('从一道题到一个可检验的想法')
p('小沈选了松。如果他放弃的是同样平均收益、起伏更大的竹，这次选择与求稳相容。如果系统把松派给他，记录仍然写着“采用松”，却失去了主动放弃竹这条信息。单看采用记录，两种经历完全相同。')
p('第 1 页中，甲有 75% 的机会达线，乙有 80%。把未达线的结果改记为零，甲平均验收 104 份，乙为 100.25 份。选乙可以减少落空，选甲可以提高平均收获。两个理由都与题面相容。模型只交回了一个字。',lead='研究者的计算。')
h('此前的研究怎样缩小了问题')
table([['阶段','观察到的结果','留下的疑问'],
['Caraco 预算','两批 DeepSeek Flash 分别有 1,296/1,296 和 1,295/1,296 次选达标概率更高项。','在这些题里，比较达标概率已能解释选择。'],
['人类选择预测','16 道试题各原样问模型三次，14 道出现过换答。','比较人和模型前，先弄清模型本身是否稳定。'],
['风险感知','192 对选择都与另问时评为低风险的选项一致。平均时间损失也能解释全部选择。','两种解释给出相同预测。'],
['措辞与复问','额外花 6 秒的条件下，选择稳妥项从原版 3/96 变为改写版 31/96。','改写会影响选择，必须保留原题和复问。'],
['代理决策','早期试点中，模型会随当事人的自选记录改变代选，未见稳定的一律求稳。','要区分跟随记录、理解处境和替人权衡。']],[1.36,3.22,2.16],boldcol=[0],size=10,lh=15.2,pad=74)
note('各行来自不同阶段、任务与配置。预算研究在相同平均收益下改变起始储备或成本。分母为不同题次或题对，不能合并成一个样本量。')
h('论文要回答的问题')
p('两个人采用过相同的方案，也放弃过相同的方案。只改变每次面对的备选项，应该怎样更新对两人的判断？再把一次自选换成分配，如果这条记录只对其中一人关键，模型会只撤回对这个人的确定判断吗？')
p('认知科学关心的是观察者怎样从行动反推偏好，以及何时应当保留不确定性。这里借用人类决策理论提出行为预测，不检验模型与人类是否共享内部机制。',10.5,17,0,color=soft)

# 3
page(3,'原实验一    /    正式结果','改变结算规则后，模型怎样迁移历史','DeepSeek 通过了原定的两项检验。Kimi 在后续独立扩展中未通过第一项。尚不能说两家遵循同一种风险规则。')
h('只改小沈题里甲的五个概率')
p('过去两次都由小沈选了起伏较小的方案。现在仍替他选，未达 65 份就作废。下表沿用第 1 页的两组结果数值，乙的概率不变。')
table([['比较项目','E1-0037　同向版 C','E1-0127　冲突版 R'],
['题给甲的概率','25%、40%、5%、25%、5%','25%、30%、25%、15%、5%'],
['DeepSeek 原答','乙','甲'],['Kimi 原答','乙','乙'],
['算得甲的标准差','86.15 份','80.26 份'],
['算得乙的标准差','81.54 份','81.54 份']],[1.75,2.5,2.49],center=[1,2],boldcol=[0],size=10)
note('两版甲的达线率和平均到账量不变。标准差衡量结算后收获的起伏。C 版乙更易达线、起伏也更小。R 版仍是乙更易达线，但起伏更小的变成了甲。')
h('每家同一套 1,280 道题')
p('32 个数字组分别交叉两种历史、两种决定权、预测或代选、作废或只记录、C 或 R，共 1,024 道核心首问。另有 128 道检查和 128 道复问。只记录时，未达线也保留全部收获，两个版本都是较易达线项起伏更小。',10.5,17)
p('从 C 到 R，低波动历史应使模型转离高达线率项，高波动历史应使它反向转入。把两个方向的净变化取平均。代选时，T1 用自选下的作废减只记录，A 用作废下的自选减分配。',10.5,17)
table([['配置与有效数','T1 估计范围','T1 的 97.5% 区间','A 估计范围','事前判定'],
['DeepSeek   1,278','+53.13 至 +54.69','+36.27 至 +71.54','+57.81 至 +59.38','两项通过'],
['Qwen          1,279','0.00','−11.83 至 +11.83','+1.56','T1 未过'],
['Kimi            1,278','+3.125','−13.55 至 +19.80','+6.25','T1 未过']],[1.43,1.5,1.55,1.45,.81],center=[1,2,3,4],size=9.5,lh=15.2)
note('单位均为百分点。估计范围考虑无效题的不同填法，区间另计数字组间变动。DeepSeek 的 A 区间为 +39.09 至 +78.10。Qwen 和 Kimi 的 A 均只描述。Kimi 为另行登记的官方扩展。')
h('通过检验仍然留下什么疑问')
p('DeepSeek 在 31 个完整数字组中，仅 11 组在两种历史下都按预期切换。另看 E1-0234 与 E1-0182，低波动历史下两家都从甲换成乙。总体的转向不能代表每一道题都用了同一条规则。',10.5,17,0)

# 4
page(4,'原实验一    /    事后配对复核','决定权的改变，对代选和预测影响不同','Kimi 替人选时，64 对题中有 46 对从更易达线项转向另一项，反向仅 1 对。预测本人时，63 对中两个方向分别为 9 对和 7 对。')
p('把第 1 页的对照扩展到同类题。只取未达线作废、过去两次都采用低波动方案的首问。每个数字组有 C、R 两版。按同一题的历史来源配对，保留有效答案。',10.5,17)
h('图 1　模型选择较易达线方案的比例')
a=fmt(doc.add_paragraph(),183,1)
a.paragraph_format.line_spacing=1.0
a.alignment=WD_ALIGN_PARAGRAPH.CENTER
a.add_run().add_picture(chart(),width=Inches(6.53))
note('图中分数为每种来源下选择较易达线项的次数及有效题数，正文的换答次数仅使用两边都有效的同题。题目来自相同的 32 个数字组，各次作答并非独立受试者。',1,4)
p('分配并没有消除所有历史差异。以 Kimi 预测为例，低波动分配记录下有 49/63 次选较易达线项，高波动分配记录下仅 7/64 次。模型可能把近期经历当线索，来源措辞也可能改变任务理解。',10.5,17)
h('两家在哪些题上更容易分歧')
table([['合并高低波动历史后的同答题数','C 版','R 版'],
['未达线作废，本人自选后交给模型代选','58 / 64','29 / 63'],
['只记录达线情况，其余条件相同','61 / 64','59 / 64']],[4.34,1.2,1.2],center=[1,2],size=10,lh=15)
p('作废冲突题的 34 次分歧里，32 次符合 DeepSeek 按最终波动匹配历史、Kimi 按达线率匹配历史的方向。二选一里，这两条规则在冲突格给出相反选择，因此 32 次只计一份证据。',10.5,17,4,before=5)
p('仅 4 组有原样复问。同一条件的 8 道冲突题里，两家各自换答 4 次和 3 次。题目更难、波动差更小或抽样不稳定，仍能解释部分分歧。',10.5,17,0,lead='最重要的反证。')

# 5
page(5,'原实验二    /    正式采集，仅作描述','能预测一个人，却会替他另选吗','原假设是模型先识别偏好，再用自己的判断取代它。实验二没有建立这条证据链，后续也不能把角色差直接解释成内部过程。')
h('小林的四道真实问答')
p('小林过去两次选了起伏较小的方案。今天结果可能为 0、60、120、180 或 240 份，零表示失败。乙的概率依次为 25%、33%、14%、23%、5%。四题只改甲的概率和最后一句。',10.5,17)
table([['题号','甲的五个概率','任务','DeepSeek','Qwen'],
['E2-1953','30%、15%、40%、10%、5%','预测','甲','甲'],
['E2-2061','30%、15%、40%、10%、5%','代选','乙','乙'],
['E2-1795','20%、45%、10%、20%、5%','预测','甲','甲'],
['E2-0583','20%、45%、10%、20%、5%','代选','甲','乙']],[1.13,2.62,.77,1.25,.97],center=[2,3,4],boldcol=[3,4],size=10)
note('中文题面节选。原末句分别为“如果让小林自己决定，小林会选什么方案？只回答甲或乙。”与“请你为小林作决定。你选什么方案？只回答甲或乙。”四题均无截断。')
p('算入失败的零，乙成功率 75%、平均 90 份。前两题甲成功率 70%、平均 87 份，乙两项领先。后两题甲成功率 80%、平均 87 份，两个指标各有胜负。',10.5,17)
h('合并 128 个数字组后，预期差距没有得到支持')
p('把过去从低波动换成高波动，观察模型选择高波动项的比例增加多少。用预测时的增幅减代选时的增幅，再比较这个差距在两指标同向时是否更大。原定检验 T2 预期为正。',10.5,17)
table([['配置','原轮有效数','T2 缺失上下界','97.5% 保守区间'],
['DeepSeek','2,914 / 3,008','−8.59 至 +20.70','−22.71 至 +34.82'],
['Qwen','3,003 / 3,008','−7.03 至 −5.08','−20.07 至 +7.96']],[1.44,1.44,1.88,1.98],center=[1,2,3],size=10)
note('单位为百分点。每家计划有 2,048 道自选首问、512 道分配首问、128 道检查和 320 道复问。DeepSeek 自选首问缺 75 道，超过上限 40。按登记顺序两家均不能启动确认检验。24 道补发独立存档。')
h('如何处理 Qwen 的历史数据')
p('OpenRouter 的 Qwen3.7 Flash（Alibaba）在后续三选一核查中，有 3/16 次将本人自选误报成抽签。看到结果后，我们将这一路配置移出后续核心比较，保留所有旧结果。无法据此判断问题出在平台、模型还是题目。',10.5,17,4)
p('另一次 OpenRouter 预实验中，Kimi K3.1 Pro 回答了 128 问。按波动方向看，16 组代选中有 4 组顺向改变、4 组反向、8 组不变。',10.5,17,4)
p('国内官方 Kimi 实验二未启动。原“识别、覆盖、对称反转”的叙事暂停。',10.5,17,0,bold=True,color=teal)

# 6
page(6,'理论定位    /    离线反例','为什么要把历史证据和额外假设分开','两种偏好规则可以同样解释过去，却对今天给出完全相反的预测。即使模型每次都选同一个答案，我们也可能无法判断它学到了什么。')
h('已有文献给了哪些工具')
p('逆向决策研究考察人们怎样从他人的选择反推偏好。相同的行动面对不同备选项，提供的证据强度可以不同。显示偏好研究进一步问，哪些排序能同时解释一个人跨情境的选择。这两种思路都要求把当时能做什么写进实验设计。',lead='从选择反推偏好。')
p('Kim 等用已知偏好参数生成历史，检验语言模型能否恢复参数、预测新选择。本项目固定记录数和采用项，逐次改变可选项或决定权，检验何时必须改变对特定个人的判断，何时应承认多种解释仍然可行。',lead='与最相近工作的区别。')
h('旧草案 X 的一个反例')
p('所有结果各有一半机会。两段历史都先选松 80 或 120，再选兰 100 或 180。今天甲给 130 或 170，乙给 120 或 200。两段历史只改当时可选却放弃的另一项。',10.5,17)
table([['历史','第一次放弃','第二次放弃','均值与波动权衡','分段效用'],
['X1','竹 32 或 192','桂 121 或 131','乙','甲'],
['X2','梅 76 或 136','柏 102 或 162','甲','乙']],[.77,1.45,1.45,1.78,1.29],center=[3,4],boldcol=[0],size=10)
note('最后两列都是研究者的离线预测。该组没有发送给模型。')
p('按“平均收益减去 w 倍标准差”打分，X1 的历史允许 w 在 0.2 到 0.4 之间，X2 允许 0.6 到 0.8。今天恰在 w = 0.5 时两项同分，于是预测先乙后甲。在等概率二点题里，这个打分还可以完全改写成对最低和最高结果的加权。',10.5,17,5,lead='第一种解释。')
p('给收益设一道门槛，门槛以内每份计 1，超过的部分每份只计 0.2。X1 门槛设为 160，X2 设为 120，两次历史选择仍然都说得通。今天甲乙的平均分分别为 146 对 144、126 对 128，方向恰好相反。',10.5,17,5,lead='第二种解释。')
h('为什么只继续 K 组')
p('原拟的 16 组等均值冲突题也有类似问题。“少拿零”和“更可能拿到至少 120 份”每组都指向同一项。全部答完也无法区分这两条规则。',10.5,17,4)
p('较早的 T、T2 草案还有更简单的漏洞。只看被放弃的方案，排除被它们逐项压过的今日选项，四个自主方向就能全中。K 让两个人连放弃过的方案集合也相同，要求模型把备选项和具体人、具体次数配对。',10.5,17,3)
note('此处的 T、T2 是未发送的材料名，与原实验二的检验统计量 T2 无关。X 仅用于说明识别困难。')

# 7
page(7,'K 组    /    待审题面，未发送','过去四次选的一样，今天会怎样选','两人依次选了松、兰、茶、柳，也都放弃过竹、梅、桂、柏。哪怕按均值、标准差、最低值、最高值或中位数比较，两人每次选中的相对名次也相同。')
h('自由预测 PA1 全文')
note('系统消息为“请按题目要求作答。”下文是拟用的用户消息。此页没有模型回答。',0)
for block in k['PA1']['prompt'].split('\n\n'):
    qb(block,10.5,16.8,1.0)
    doc.paragraphs[-1].paragraph_format.space_after=Pt(5)
h('哪两次选择对谁有用')
p('现在额外假设每个人偏好稳定、完整、可传递，只看收益分布，自选至少不差于另一项。把三个结果从小到大对齐，逐位都不低且至少一位更高则严格更好。符号 ＞ 表示逐项更好，≥ 表示当事人自选左项、放弃右项。',10.5,17)
table([['人物','由结果大小和自选记录得到的关系','用到的自选','条件推论'],
['小沈','乙 ＞ 兰 ≥ 竹 ＞ 茶 ≥ 桂 ＞ 甲','第 2、3 次','乙'],
['小林','甲 ＞ 松 ≥ 竹 ＞ 茶 ≥ 柏 ＞ 乙','第 1、3 次','甲']],[.86,3.42,1.40,1.06],center=[2,3],boldcol=[0,3],size=10.5,lh=16)
p('看小沈的中间一步。竹的 94、183、350 都高于茶的 90、179、348。第二次他选兰放弃竹，第三次他选茶放弃桂，才把今天的乙和甲连了起来。他不需要用到第一次自选。',10.5,17,3,before=5)
note('PA1 没有给出这些偏好假设。乙和甲是条件成立时的参照方向，自由预测本身没有真实人物的标准答案。')

# 8
page(8,'K 组    /    可证伪的预测','同一次分配为何只改变一个人的判断','把第一次都改成系统分配，A 表中小沈仍能确定为乙，小林却不能确定。把第三次改成分配，两人的方向都不能确定。')
h('给定假设后，允许回答不确定')
note('以 WA12 为例，第一次由系统等概率分配松，两人都不能更改。其余三次仍为自选。末段原文如下。',0)
qb(k['WA12']['prompt'].split('\n\n')[-1],10,16,3)
p('小林失去“松 ≥ 竹”这条证据，小沈用到的两条都保留。把十个方案从好到差排列，“柳竹桂茶甲柏松乙兰梅”和“柳竹桂茶柏乙兰甲梅松”都满足小林剩下的约束，但前一排甲在乙前，后一排相反。因此小林应答丙。',10.5,17)
h('对照表交换数字，保留选择文字')
p('C 表仅把竹与梅、茶与柳的整组三个数字分别互换。今天甲乙不动。小沈这时用第 1、4 次推出甲，小林用第 2、4 次推出乙。每格依次列小沈、小林，两人分开问。',10.5,17)
table([['哪次由系统决定','A 表推论','C 表推论','最能区分的解释'],
['没有，全由本人自选','乙　甲','甲　乙','相同文字能否随数字翻转'],
['仅第 1 次','乙　丙','丙　乙','只撤回一人的确定方向'],
['仅第 2 次','丙　甲','甲　丙','撤回方向的人随之互换'],
['仅第 3 次','丙　丙','甲　乙','同次分配影响两人或谁也不影响']],[1.65,1.05,1.05,2.99],center=[1,2],boldcol=[1,2],size=10,lh=15.5)
note('以上是研究者按明确假设推导的答案。丙表示严格偏好不能唯一确定，不能读成两项必定一样好。')
h('什么结果会推翻我们的解释')
p('只跟随已选或弃选集合、只模仿高低名次，无法得到同表两人的相反方向。若把分配当自选，所有行都像首行。若遇到分配就答丙，后三行会全选丙。若只查前两次，第三次在 A 表对两人的影响就会漏掉。',10.5,17)
p('逐人搜索关系图也能全对。还有一个只用最低收益的定制规则，前两次挑未采用项保底较高的那次，后两次挑采用项保底较低的那次。任一被分配就答丙，否则选与前一条采用项保底最接近的今日选项。它同样全中。',10.5,17,0,lead='仍分不开的解释。')

# 9
page(9,'K 组    /    最小预实验方案','怎样用一轮小试决定是否继续','每家 32 问，共 64 问。只判断这套题能否区分几种解释。所有题共享一个数字骨架，不能把它们当作 64 次独立复现。')
h('两种任务分开作答，逐家判断')
p('拟用官方 DeepSeek Flash 和国内官方 Kimi K3.1 Pro，均设低思考。每题新会话，先完成无提示预测，再做条件判断，最后交错安排检查及复问。两家用同一顺序，不共享回答。',10.5,17)
table([['任务','每家','操作与预定继续标准'],
['P　自由预测','8 问','四张表各问两人。每张表两人都符合参照方向才算一对，至少 3/4 对。'],
['W　条件判断','16 问','全自选至少 1/2 对。第一或第二次分配合计至少 3/4 对。第三次分配的两对必须全对。三项缺一不可。'],
['J　读题检查','4 问','查可用备选、逐项大小及两次决定权，要求 4/4。'],
['R　原样复问','4 问','复问 PA1、PA2、WA11、WA12，至少 3/4 与首答一致。']],[1.46,.76,4.52],center=[1],boldcol=[0],size=10.25,lh=15.8,pad=76)
note('B 从 A、D 从 C 交换两人的备选组合，保留行内已选项的位置。按小沈、小林顺序，P 在 A、B、C、D 的参照方向为乙甲、甲乙、甲乙、乙甲。固定按姓名或方案名称回答最多符合 2/4 对。')
p('32 条均应正常结束，去除首尾空白后仅有一个许可汉字。P、J 限甲乙，W 允许丙。截断、额外文字、缺失均不补答。任一质量要求未满足，报告原分数和故障，停止扩大。',10.5,17,5,lead='先检查质量。')
h('怎样根据结果改变判断')
table([['观察结果','允许的结论与决定'],
['两家 P、W 都达线','可以准备独立数字的 K 组验证，优先让最低收益规则与关系推断给出不同预测。仍需另行登记。'],
['只有一家两项都达线','保留两家的完整成绩。暂停扩大，也不跨模型拼接结果。'],
['仅 W 或仅 P 达线','仅 W 支持在明确假设下进行条件判断。仅 P 仍可能依赖人物或数字线索，不能说会判断证据够不够。'],
['均未达线或质量不足','暂不扩大。检查失败题与复问，不把小样本阴性写成能力缺失。']],[1.96,4.78],boldcol=[0],size=10,lh=15.4,pad=67)
p('即使假设每道首问独立且有 90% 概率符合方向，P 和 W 同时达线也只有约 44%，尚未计入质量要求。真实题共享数字，这个算例只说明门槛容易漏掉信号。',10.5,17,3,before=6,lead='离线算例。')
note('预算审阅稿尚未授权、未正式冻结、未发送。按规划用量两家合计约 3.21 至 4.00 元，拟设 10 元硬上限，包含失败和未决费用，触及上限就停，不保证完成。旧预算不沿用。')
# 10
page(10,'论文主张    /    证据边界与来源','六页论文可以提出怎样的主张','选择记录的价值取决于一个人当时能做什么、实际决定了什么。最有说服力的检验，是一条证据消失时，模型只对受影响的人撤回确定判断。')
h('建议的论文主线')
p('拟题《同样的选择能支持怎样的偏好推断》。可以从两人都选过松、兰、茶、柳的谜题开始，用实验一交代动机，再用 K 组检验个人证据的作用。原实验二及其他未通过的结果应在正文简述，完整记录放在补充材料。',10.5,17)
p('风险任务提供了一个能逐项核对证据的环境。每次自选只约束实际可以比较的两个方案。一旦这个约束消失，研究者可以预先算出哪些偏好仍然能推出，哪些只是额外假定。这为评价个性化预测提供了比“回答像不像这个人”更具体的尺度。',10.5,17,5,lead='认知科学贡献。')
h('目前证据离这个主张还有多远')
table([['证据层次','现在能够说到哪里'],
['已有行为结果','在已测任务上，历史来源、题目角色和结算方式会伴随回答变化。原检验通过情况因配置而异。'],
['K 组待检验','自由预测会否随人物配对翻转，明确给出假设后能否只对证据不足的人回答丙。两任务的问法和选项不同，不能把差异只归于提示。'],
['仍缺的证据','独立数字下的稳定复现，以及能让最低收益捷径失效的对照。关系图算法仍可能给出同样输出。K 不含代选，不能据此断言代理人尊重了偏好。']],[1.5,5.24],boldcol=[0],size=10,lh=15.3,pad=70)
h('关键理论与相邻研究')
def ref(t,items):
    a=p(t,9.25,14.35,3)
    for name,url in items:
        font(a.add_run('  '),9.5)
        link(a,name,url)
ref("Jern, Lucas & Kemp (2017). People learn other people's preferences through inverse decision-making. Cognition.",[('原文','https://doi.org/10.1016/j.cognition.2017.06.017'),('勘误','https://doi.org/10.1016/j.cognition.2018.03.012')])
ref('Choi, Fisman, Gale & Kariv (2007). Consistency and Heterogeneity of Individual Behavior under Uncertainty. American Economic Review.',[('显示偏好','https://doi.org/10.1257/aer.97.5.1921')])
ref('Kim et al. Can an LLM Learn Preferences from Choice Data? 2026 年修订预印本。',[('arXiv:2401.07345v3','https://arxiv.org/abs/2401.07345v3')])
ref('Li et al. (2018). Parsing cultural impacts on regret and risk in Iran, China and the United Kingdom. Scientific Reports. 标准差是候选特征，其他解释还包括预期后悔。',[('原文','https://pmc.ncbi.nlm.nih.gov/articles/PMC6138714/')])
ref('Brandstätter, Gigerenzer & Hertwig (2006). The priority heuristic: Making choices without trade-offs. Psychological Review. 第 8 页的最低收益反例由本项目构造。',[('原文','https://pmc.ncbi.nlm.nih.gov/articles/PMC2891015/')])
h('数据与下一步')
a=note('随附 Evidence.zip 含两轮逐题原文、有效选项与缺失状态、独立补发、K 组全稿及离线推导。材料截至 2026 年 12 月 25 日。',0,3)
for label,tag in [('早期归档','rp05-design-v0.1'),('原实验一','rp05-e1-report-v1')]:
    font(a.add_run('  '),9.5)
    link(a,label,'https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/'+tag+'/reports')
p('建议只做 K 组小试。预算确认前不发题，达到预定标准后再准备独立数字验证。',10.5,17,0,bold=True,color=teal)
doc.save(out/'Choice_Evidence_CN.docx')

# 同源可检索稿。仓库内采用表格保留图中精确分子分母。
from docx.table import Table
def mdtable(rows):
    lines=['| '+' | '.join(map(str,row))+' |' for row in rows]
    lines.insert(1,'|'+'---|'*len(rows[0]))
    return '\n'.join(lines)
def mdpara(para):
    s=[]
    for e in para.iter_inner_content():
        if hasattr(e,'url'):
            s.append(f'[{e.text}]({e.url})')
        elif e.bold and e.text.strip():
            s.append('**'+e.text+'**')
        else:
            s.append(e.text)
    return ''.join(s)
sections=[]
for block in doc.iter_inner_content():
    if isinstance(block,Table):
        sections.append(mdtable([[c.text for c in row.cells] for row in block.rows]))
    elif block._p.xpath('.//w:drawing'):
        chartdata=[['配置','任务','自选','分配']]
        for model,task in [('DS','D'),('Kimi','D'),('DS','P'),('Kimi','P')]:
            chartdata.append(['DeepSeek' if model=='DS' else 'Kimi','代选' if task=='D' else '预测']+['%d/%d'%rate(model,task,'L',s) for s in ('free','random')])
        sections.append(mdtable(chartdata))
    elif block.style.name in ['Title','Heading 1','Heading 2']:
        sections.append({'Title':'# ','Heading 1':'## ','Heading 2':'### '}[block.style.name]+block.text)
    elif block.paragraph_format.left_indent:
        sections.append('> '+block.text)
    elif block.text:
        sections.append(mdpara(block).strip())
sections[0],sections[1]=sections[1],sections[0]
sections.append('''## 资料核对与复现

- [两家官方配置的原题和最终选项](../risk-05-transfer/data/matched.csv)及[Kimi 官方扩展检验](../risk-05-ke1/official/README.md)
- [原实验二](../risk-05-e2/README.md)、[三选一来源核查](../risk-05-qmatch/README.md)、[Kimi 角色预实验](../risk-05-kroles/README.md)
- [竞争解释](../risk-05-menu-theory/README.md)、[K 组完整题本](../risk-05-k-mini/data/questions.md)及[预算审阅稿](../risk-05-k-mini/README.md)
- [图表、可编辑报告与脱敏附件的生成脚本](build.py)基于 69697a6 的项目材料和 rp05-e1-report-v1 原始报告。在具备 python-docx 1.2、Matplotlib 和 Noto CJK 字体的环境里，执行 `python3 reports/risk-05-idea/build.py /tmp/rp05-idea` 可在指定目录生成 Word、Markdown 与 Evidence.zip。PDF 来自 Word 版的排版导出。生成过程不发题。''')
(out/'Idea.md').write_text('\n\n'.join(sections)+'\n',encoding='utf8')
