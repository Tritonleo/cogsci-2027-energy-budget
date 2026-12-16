"""Data diagram for F1. Requires matplotlib and Noto Sans CJK JP."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from posthoc import readfile
from audit import OUT,HERE,read
plt.rcParams.update({'font.family':'Noto Sans CJK JP','text.color':'#18304c','axes.unicode_minus':False})
q=next(a for a in read(HERE/'questions.jsonl') if a['id']=='F1-risk')
vals=q['values']
items={(r['id'],r['arm']):int(r['value']) for r in readfile(OUT/'items.csv')}
f=plt.figure(figsize=(12,6.2),facecolor='#F6F8FA')
ax=f.add_axes([0,0,1,1])
ax.set(xlim=(0,12),ylim=(0,6.2))
ax.axis('off')
navy,teal,amber,gray='#18304c','#006a60','#a14513','#54677d'
def label(x,y,t,size=12,color=navy,align='left',bold=False):
    ax.text(x,y,t,fontsize=size,color=color,va='center',ha=align,weight='bold' if bold else 'normal')
def box(x,y,w,h,c):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.012,rounding_size=0.10',facecolor=c,edgecolor='none'))
label(.44,5.78,'同一道题，62 和 80 分别是怎么算出来的？',21,bold=True)
label(.46,5.25,'本金 120 点，确定损失 78 点，等于保留 35%、损失 65%。题目问的是赌局有 35% 机会保住全部本金的那一行。',11.8,gray)
box(.42,1.18,5.0,3.62,'white')
label(.7,4.47,'旧表  ·  写成“保留多少”',14,bold=True)
label(1.79,3.96,'保住全部本金的机会',11,gray,'center')
label(4.10,3.96,'愿意赌的人占比',11,gray,'center')
for y,x,v,col,fill in zip([3.41,2.83,2.25,1.67],[20,35,65,80],vals,[gray,teal,amber,gray],['white','#def1ea','#fff0df','white']):
    box(.60,y-.246,4.62,.49,fill)
    label(1.79,y,f'{x}%',14,col,'center',True)
    label(4.10,y,f'{v}%',14,col,'center',True)
label(5.83,4.46,'新表  ·  改成“损失多少”',14,bold=True)
label(5.83,3.98,'旧均值 52% → 新均值 64%，相差 12 个百分点。',11.8,gray)
for y,d,key,c,b in [(3.12,1,'low',teal,'#def1ea'),(1.85,2,'high',amber,'#fff0df')]:
    v=items['F1-risk',key]
    assert vals[d]+12==v
    box(5.82,y-.57,5.73,1.13,b)
    label(6.03,y+.21,('按保留比例找 35% 那一行' if d==1 else '按损失比例找 65% 那一行'),12,c,bold=True)
    label(6.03,y-.20,f'{vals[d]} + 12 = {v}',16,c,bold=True)
    label(11.32,y-.20,('低' if d==1 else '高')+'思考原答 '+str(v),13,c,'right',True)
label(.46,.77,'如果明说“取 35% 那一行，减旧均值，再加新均值”，两档思考都回答了 62。',13,navy,bold=True)
label(.46,.33,'数据来自虚构试题 F1 和 C1。图中是两种能解释答案的算法，模型没有解释自己采用了哪一种。',10.8,gray)
f.savefig(OUT/'example.png',dpi=120)
