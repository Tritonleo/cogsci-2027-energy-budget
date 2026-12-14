"""A square is one matched trial, not a new subject. Requires Noto Sans CJK."""
import csv
import os
from design import ROOT
os.environ.setdefault('MPLCONFIGDIR',str(ROOT.parent/'work/mplconfig'))
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import findfont
from placement import FILE,OUT
from retest_design import PLAN
from summarize import read_jsonl

def plot():
    font='Noto Sans CJK JP'
    findfont(font,fallback_to_default=False)
    navy='#13344B'; gray='#465F71'
    plt.rcParams.update({'font.family':font, 'text.color':navy})
    fig=plt.figure(figsize=(12.6,6.35),dpi=165)
    canvas=fig.add_axes([0,0,1,1])
    canvas.axis('off')
    with (OUT/'items.csv').open(encoding='utf-8-sig') as f:
        items=list(csv.DictReader(f))
    q={r['id']:r for r in read_jsonl(FILE)}
    keys={r['id']:(r['sigma'],r['cost'],r['variable_first'],r['variable_label']) for r in q.values()}
    states={(1,2):('#007E79','①→②'),(2,1):('#C65426','②→①'),
            (1,1):('#D9E6EF','①→①'),(2,2):('#476785','②→②'),None:('#EEE8D8','无效')}
    fig.text(.038,.895,'把回答指令从题尾移到题首后，模型换了选择吗？',weight='bold',fontsize=19)
    fig.text(.038,.828,'每格是一对题。① 和 ② 表示题面第一项和第二项。每组四格交叉选项位置与甲乙映射，同一列的内容和种子相同。',color=gray,fontsize=11)
    groups=['20 / 0','20 / 10','30 / 0','30 / 5']
    for j,(group,name,note) in enumerate([('conflict','A    指令末标签指向第一项','移动后，全文最后提到的标签由第一项变成第二项。'),
                                         ('agree','B    指令末标签指向第二项','移动前后，全文最后提到的标签都指向第二项。')]):
        l=.04+.485*j
        fig.text(l,.717,name,weight='bold',fontsize=14)
        fig.text(l,.654,note,color=gray,fontsize=10.5)
        x0=l+.064
        fig.text(l,.559,'σ / 成本',fontsize=9.4,color=gray)
        for c,label in enumerate(groups):
            fig.text(x0+.097*c+.042,.559,label,ha='center',color=gray,fontsize=10.5)
        for i,size in enumerate(PLAN['models']):
            data=sorted([r for r in items if r['size']==size and r['group']==group],key=lambda r:keys[r['id']])
            assert len(data)==len({keys[r['id']] for r in data})==16
            y=.451-i*.094
            fig.text(l,y+.023,size,fontsize=12,weight='bold',va='center')
            for k,r in enumerate(data):
                s,c,*_=keys[r['id']]
                assert f'{s} / {c}'==groups[k//4]
                x=x0+(k//4)*.097+(k%4)*.0215
                state=tuple(2 if r[t]==r['second'] else 1 for t in ('tail','head')) if r['tail_valid']==r['head_valid']=='True' else None
                canvas.add_patch(Rectangle((x,y),.019,.047,color=states[state][0],lw=0))
    for n,(color,name) in enumerate(states.values()):
        x=.04+n*.132
        canvas.add_patch(Rectangle((x,.15),.017,.035,color=color,lw=0))
        fig.text(x+.024,.167,name,va='center',fontsize=12)
    fig.text(.04,.062,'Qwen2.5-Instruct  ·  每个模型 32 对，含 4 个基础情境。题尾回答取自主复测，题首回答为新增的探索性数据。',fontsize=10,color=gray)
    fig.savefig(OUT/'placement.png',metadata={'Software':'Matplotlib'})
    plt.close(fig)
if __name__=='__main__':plot()
