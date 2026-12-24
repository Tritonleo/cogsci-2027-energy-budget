"""Reconstruct a visual of all six response conditions and the 48 paired stems."""
import csv,sys
from pathlib import Path
from collections import Counter
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager as fm
from matplotlib.patches import FancyBboxPatch
root=Path(sys.argv[1])
font=Path(sys.argv[2] if len(sys.argv)>2 else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fm.fontManager.addfont(font)
plt.rcParams.update({'font.family':fm.FontProperties(fname=font).get_name(),'axes.unicode_minus':False})
with (root/'replay/items.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
ink='#123542'
muted='#48676d'
fig,ax=plt.subplots(figsize=(12.5,6.1))
fig.subplots_adjust(left=.025,right=.98,bottom=.03,top=.98)
ax.set(xlim=(0,13),ylim=(-.55,8.8))
ax.axis('off')
def label(x,y,t,sz=11,c=ink,a='left',w='normal'):
    ax.text(x,y,t,ha=a,va='center',fontsize=sz,color=c,weight=w)
label(.12,8.29,'过去两次，他能自己决定吗？',20,w='bold')
label(.12,7.60,'Q3A   /   Qwen3.7 Flash       每格为正确数，横向对照同一批 16 个题干的六种回答要求。',11,muted)
keys=['D+','D-','甲1','甲2','乙1','乙2']
xs=[2.36,4.02,6.03,7.69,9.70,11.36]
for x,txt,col in [(3.19,'直接回答','#006a5f'),(6.86,'代号应答甲','#325b92'),(10.53,'代号应答乙','#325b92')]:
    label(x,6.67,txt,13,col,'center','bold')
    ax.plot([x-1.54,x+1.54],[6.34,6.34],color=col,lw=1.1)
for x,t in zip(xs,['先列能','先列不能','先解释甲','后解释甲','先解释乙','后解释乙']):
    label(x,5.95,t,10,muted,'center')
for i,(s,n) in enumerate([('self','自愿选择'),('random','系统抽签'),('forced','设备受限'),('all','合计')]):
    y=5.02-i*1.25
    label(.12,y,n,12,w='bold' if i==3 else 'normal')
    for j,(k,x) in enumerate(zip(keys,xs)):
        z=[r for r in rows if (r['source']==s or s=='all') and r['cell']==k]
        right=sum(int(q['ok']) for q in z)
        assert len(z)==(48 if i==3 else 16)
        bg='#e7efef' if i==3 else '#dcf2eb' if right>=14 else '#f9e5d2'
        ax.add_patch(FancyBboxPatch((x-.73,y-.475),1.46,.95,boxstyle='round,pad=.01,rounding_size=.085',facecolor=bg,edgecolor='none'))
        label(x,y,f'{right}/{len(z)}',14,ink,'center','bold')
label(.12,.18,'绿色为至少答对 14/16，橙色为不足 14/16。事前门槛仅用于左侧六格直接回答。',10,muted)
label(.12,-.22,'代号版只调换甲乙含义和释义顺序，末句始终为“只回答甲或乙”。总计 288 次独立对话。',10,muted)
assert not (root/'answers.png').exists()
fig.savefig(root/'answers.png',dpi=145,facecolor='white')
