"""Make a compact descriptive comparison with denominators on the dots."""
from pathlib import Path
import json,sys
def run(p):
    z=json.loads((p/'summary.json').read_text())
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 644" width="1100" height="644" role="img" aria-label="作废条件下的历史记录与达线项选择率">',
           '<rect width="1100" height="644" fill="#f8f7f2"/>',
           '<g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif" fill="#183730">']
    def text(x,y,s,sz=17,anchor='start',color='#183730',w='normal'):
        parts.append(f'<text x="{x}" y="{y}" font-size="{sz}" text-anchor="{anchor}" fill="{color}" font-weight="{w}">{s}</text>')
    def line(x,y,x1,y1,color='#d6e0da',width=1):
        parts.append(f'<path d="M{x} {y}L{x1} {y1}" stroke="{color}" stroke-width="{width}"/>')
    def dot(x,y,col):
        parts.append(f'<circle cx="{x}" cy="{y}" r="7.5" stroke="#fff" stroke-width="2" fill="{col}"/>')
    c1,c2='#007864','#ac4e1a'
    text(34,48,'过去两次的记录怎样影响预测和代选？',27,w='bold')
    text(34,83,'实验一  ·  未达线全部作废  ·  每格 32 组 × 2 个分布版本',17)
    dot(650,77,c1);text(668,83,'过去两次低波动',16)
    dot(850,77,c2);text(868,83,'过去两次高波动',16)
    for pos,(s,title) in enumerate([('free','过去由本人选择'),('random','过去由系统分配')]):
        x=250+pos*438
        text(x+165,132,title,20,'middle',w='bold')
        for i in range(5):
            xx=x+82.5*i
            text(xx,165,str(i*25)+'%',14,'middle','#516660')
            line(xx,176,xx,547)
    for j,(m,name) in enumerate([('DS','DeepSeek'),('Q','Qwen'),('K','Kimi')]):
        top=185+125*j
        line(34,top,1065,top)
        text(34,top+67,name,20,w='bold')
        for i,(r,label) in enumerate([('P','预测'),('D','代选')]):
            y=top+35+58*i
            text(155,y+5,label,16)
            for pos,s in enumerate(('free','random')):
                data=z[m]['supplement']['strata'][s+'_'+r]['F']
                def at(t):
                    n,d=data[t]
                    return round(250+pos*438+330*n/d,3)
                a,b=at('L'),at('H')
                line(a,y,b,y,'#94a9a4',3)
                for xx,t,clr,sign in [(a,'L',c1,-1),(b,'H',c2,1)]:
                    dot(xx,y+sign*3,clr)
                    n,d=data[t]
                    text(xx,y+(-14 if sign<0 else 25),f'{n}/{d}',15,'middle',clr,'bold')
    line(34,562,1065,562)
    text(34,592,'横轴为选择更易达线方案的比例。分数保留各格有效回答数，缺失未插补。各组的两版并非独立样本。',16)
    text(34,620,'Kimi K3.1 Pro 低思考为本轮新采集。DeepSeek Flash 与 Qwen3.7 Flash 为同题历史对照。图中均为描述性结果。',15,color='#48635c')
    with (p/'comparison.svg').open('x') as f:f.write('\n'.join(parts+['</g></svg>'])+'\n')
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[3]/'reports/risk-05-ke1/replay')
