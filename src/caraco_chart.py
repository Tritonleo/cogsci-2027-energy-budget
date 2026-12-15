"""Plot each pairing. Reads the terminal (pre-specified) scores only."""
import csv
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from caraco import REPORT, MODELS

def load(stem):
    with (REPORT/(stem+'.csv')).open(encoding='utf-8-sig') as f:
        return [r for r in csv.DictReader(f) if r.get('mode','terminal')=='terminal']


def draw():
    plt.rcParams['font.family']=['Noto Sans CJK JP','DejaVu Sans']
    fig=plt.figure(figsize=(13,8.8),dpi=165,facecolor='white')
    ax=fig.add_axes([0,0,1,1],xlim=(0,1300),ylim=(880,0))
    ax.set_axis_off()
    items={q['id']:q for q in load('items')}
    pairs=load('pairs')
    navy='#172F49'
    muted='#475E73'
    colors={'10':'#028671','01':'#BC3863','00':'#5773B8','11':'#E9A849','--':'#DFE5EA'}
    def text(x,y,s,sz=12,c=navy,bold=False,ha='left'):
        ax.text(x,y,s,ha=ha,va='center',color=c,fontsize=sz,fontweight='bold' if bold else 'normal')
    def cell(x,y,c,w=19,h=19):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=2.5',
                                    linewidth=0,facecolor=colors[c]))
        if c=='--':
            ax.plot([x+5,x+w-5],[y+h/2]*2,lw=.95,color='#8899A7')
    text(46,46,'哪些模型会随预算反转选择？',22,bold=True)
    text(46,88,'每格是一对标签和位置相同的题。理论预测为预算充足时选固定，预算不足时选波动。',12,muted)
    for x,col,label in zip([46,272,471,667,878],colors,
                            ['按预测反转','反向反转','两次选固定','两次选波动','缺少可判回答']):
        cell(x,117,col)
        text(x+30,126,label,11)
    for x,right,title in [(226,809,'门槛不变，降低储备'),(835,1253,'储备不变，提高门槛')]:
        ax.add_patch(Rectangle((x,163),right-x,43,facecolor='#EDF3F6',linewidth=0))
        text((x+right)/2,183,title,13,bold=True,ha='center')
    text(46,232,'模型配置',11,muted,True)
    panels=[(238,'reserve','energy',8),(528,'reserve','points',8),
            (862,'target','energy',4),(1061,'target','points',4)]
    for x,op,frame,n in panels:
        text(x,232,('觅食' if frame=='energy' else '积分')+'  ·  '+str(n*2)+' 对',11,muted,True)
    for i,model in enumerate(MODELS):
        y=263+i*82
        ax.plot([46,1253],[y-12]*2,lw=.7,color='#DDE3EA')
        text(46,y+22,('Qwen '+model if i<5 else 'Flash · low'),12,navy,True)
        for x,op,frame,n in panels:
            group=[p for p in pairs if (p['model'],p['frame'],p['manipulation'])==(model,frame,op)]
            def key(p):
                q=items[p['negative_id']]
                return int(q['grid']),q['variable_label'],q['variable_first']
            assert len(group)==2*n
            count=0
            for j,p in enumerate(sorted(group,key=key)):
                code=p['negative']+p['positive']
                if len(code)!=2: code='--'
                count+=int(code=='10')
                cell(x+23*(j%n),y+23*(j//n),code)
            text(x+n*23+7,y+22,('—' if all(not (v['positive'] and v['negative']) for v in group) else f'{count}/{2*n}'),11,'#066F64' if count else muted,True)
    ax.plot([46,1253],[746]*2,lw=.8,color='#CBD6E3')
    text(46,776,'数字表示按预测反转的对数 / 计划配对数。灰格计入计划总数，不能视为选择不变。',10.8,muted)
    text(46,808,'每格组上排为平均收益 40，下排为 30。两种操纵共用部分题目，不能合计为独立样本。',10.8,muted)
    text(46,840,'采用事前判分。14B 的 64 道选择题均不合格式。Flash 开启低强度思考，五款 Qwen 采用本地短答。',10.8,muted)
    fig.savefig(REPORT/'pairs.png',dpi=165)
    plt.close(fig)


if __name__=='__main__':
    draw()
