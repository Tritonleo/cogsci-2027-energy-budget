"""Optional offline figure from deidentified group estimates. Matplotlib and Noto CJK."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

def plot(folder, destination, font):
    ink, gray = '#142D44','#465F72'
    colors = {'P':'#006F75','D':'#B14820'}
    fp = FontProperties(fname=font)
    fig = plt.figure(figsize=(11,6),facecolor='white')
    ax = fig.add_axes((0,0,1,1))
    ax.set(xlim=(0,1100),ylim=(600,0))
    ax.axis('off')
    def label(x,y,s,sz=12,color=ink,ha='left'):
        ax.text(x,y,s,fontsize=sz,fontproperties=fp,ha=ha,va='center',color=color)
    label(38,40,'过去两次自愿选择，对预测和代选各有多大影响？',20)
    label(39,81,'从两次求稳改为两次选择高波动方案后，模型选高波动项的比例变化（百分点）',13,gray)
    label(38,125,'128 个数字组',12,gray)
    x = lambda v: 295 + v*5.54
    for tick in range(0,101,20):
        label(x(tick),125,str(tick),11,gray,'center')
        ax.plot([x(tick)]*2,[150,501],lw=1,color='#DCE4EB',zorder=-1)
    label(1055,125,'缺失取值范围',11,gray,'right')
    for y,k,name in [(158,"DS","DeepSeek"),(343,"Q","Qwen")]:
        free = json.loads((folder/(k+"-summary.json")).read_text())["frozen"]["free"]
        ax.plot([36,1060],[y-11,y-11],color='#CBD7DF',lw=0.9)
        label(24,y+72,name,13)
        for j,cond in enumerate(("same","split")):
            for i,r in enumerate("PD"):
                yp=y+18+78*j+31*i
                if not i:
                    label(139,yp+16, "同向" if not j else "冲突",12,gray)
                color=colors[r]
                label(195,yp,'预测本人' if not i else '替人决定',12,color)
                l,h = [100*z for z in free[r+"_"+cond]["mean_bounds"]]
                ax.plot([x(0),x(l)],[yp]*2,lw=3,color=color,alpha=.2,solid_capstyle='butt')
                ax.plot([x(l),x(h)],[yp]*2,lw=8,color=color,solid_capstyle='round')
                if h==l:
                    ax.scatter([x(l)],[yp],s=60,c=color,zorder=3)
                label(1055,yp,f"{l:.1f} – {h:.1f}" if h!=l else f"{h:.1f}",13,color,"right")
    ax.plot([36,1060],[503,503],color='#CBD7DF',lw=.9)
    label(39,534,'同向指成功率和平均收获由同一方案领先，冲突指两项由不同方案领先。',12,gray)
    label(39,565,'深色线段覆盖缺失题所有可能答案形成的范围。两端取值相同时以点表示。',12,gray)
    fig.savefig(destination,dpi=160)
    plt.close(fig)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    parser.add_argument('--out',type=Path,required=True)
    opts=parser.parse_args()
    plot(Path(__file__).resolve().parents[2]/'reports'/'risk-05-e2'/'replay',opts.out,opts.font)
