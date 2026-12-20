"""04B synthetic sensitivity check. Grouped menus, independent responses given a menu.
Axes in order: experiment, price (+6,-6), event time (pre,post), unaffected type (X,Y).
"""
from pathlib import Path
import numpy as np
SEED=2026122012
B=10000
def contrast(a):
    diff=a[...,0]-a[...,1]
    return diff[:,:,0]-diff[:,:,1],diff
def estimate(p,d,f):
    gp,ep=contrast(p)
    gd,ed=contrast(d)
    gf,ef=contrast(f)
    gap=gp-gd
    # A screening rule, not a test with a controlled alpha.
    base=((ep[:,:,0].mean(1)>=.30)&(gp.mean(1)>=.30)&
          (np.abs(ep[:,:,1].mean(1))<=.15)&(np.abs(ed[:,:,1].mean(1))<=.15)&
          (np.min(gp,axis=1)>1e-8))
    transfer=base&(gap.mean(1)>=.20)&(np.min(gap,axis=1)>1e-8)
    premium=d[:,0,0,:].mean(1)-np.maximum(.5,p[:,0,0,:].mean(1))
    k=d[:,0,0,1]-p[:,0,0,1]
    rescue=((gf[:,0]-gd[:,0]>=.15)&(np.abs(gf[:,0]-gp[:,0])<np.abs(gd[:,0]-gp[:,0]))&
            (np.abs(ef[:,0,1])<=.15))
    # Distinguish an X shift from an EV shift using both signs.
    dc=d[:,:,0,:].mean(2); pc=p[:,:,0,:].mean(2)
    evshift=(dc[:,1]-dc[:,0])-(pc[:,1]-pc[:,0])
    return np.column_stack([gp.mean(1),gd.mean(1),gap.mean(1),premium,k,evshift,
                            transfer,transfer&(premium>=.10)&(k>=.15),transfer&rescue])

def run():
    rng=np.random.default_rng(SEED)
    shape=(B,12,2,2,2)
    base=np.zeros(shape)+rng.uniform(-.07,.07,(B,12,1,1,1))
    p=base+np.array([[.85,.15],[.50,.50]])
    marker=base+np.array([[.85,.15],[.85,.15]])
    no_signal=base+.5
    ev=np.zeros(shape)
    ev[:,:,1]=1.
    def draw(a):return rng.binomial(4,a).mean(axis=1)/4
    out=[]
    for title,p0,d0,f0 in [
        ('三者都随证据',p,p,p),
        ('忽略先后，见维护就丢弃该晚',marker,marker,marker),
        ('三者都忽略历史',no_signal,no_signal,no_signal),
        ('代选 40% 改为随机',p,.6*p+.4*.5,p),
        ('代选 40% 改看均值',p,.6*p+.4*ev,p),
        ('代选 20% 改为保底',p,.8*p+.2,p),
        ('代选 40% 改为保底',p,.6*p+.4,p),
        ('代选 60% 改为保底',p,.4*p+.6,p),
        ('代选 40% 改为保底，明确委托也一样',p,.6*p+.4,.6*p+.4)]:
        v=estimate(draw(p0),draw(d0),draw(f0))
        out.append('|'+title+'|'+''.join(f'{x*100:.1f}|' if abs(x)>=.0005 else '0.0|' for x in v.mean(0)[:6])+''.join(f'{x:.1%}|' for x in v.mean(0)[6:]))
    return out

def algebra():
    def m(a,b):return np.array([[[[a,b],[.5,.5]],[[a,b],[.5,.5]]]])
    p=m(1,0)
    for d,dc,shift in [(p,0,0),(.6*p+.2,0,0),(.6*p+.4,.2,0),
                       (.6*p+np.array([0,.4])[None,:,None,None],-.2,.4)]:
        got=estimate(p,d,p)[0]
        np.testing.assert_allclose((got[3],got[5]),(dc,shift),atol=1e-8)
    # P = deterministic copying from the one freely chosen episode (post ties).
    # If P would answer Y, drop it 80% of the time and guess. Same p(X) as 40% X override.
    assert np.allclose(p+(1-p)*.8*.5,.6*p+.4)
if __name__=='__main__':
    algebra()
    rows=run()
    s=['# 离线模拟 · 哪些结果会误导我们','',
       '**所有比例均为模拟，未调用任何模型。** 每个场景模拟 10,000 轮。每轮 12 组题，每个条件有 4 个版式。种子 2026122012，NumPy '+np.__version__+'。','',
       '设正常利用证据时，事前锁定条件下，若未受影响的一晚选 X 或 Y，预测任务选 X 的概率分别为 85%、15%。事后锁定时都为 50%。每个题组再加同一个 −7 至 +7 个百分点的均匀随机偏移，跨任务和代价共享。每次回答在给定题组概率后独立。改用其他规则的比例固定，F 默认恢复到 P 的概率，末行例外。所有设定是假设，未从 DS-F 数据估计。','',
       'G 是扣除事后锁定差异之后的证据效应。Δ 为预测的 G 减代选的 G。C 检查 X 贵时是否比预测和 50% 中较高者还更偏 X。K 只看事前锁定、X 贵、自由记录为 Y 时，代选比预测多选多少 X。M 表示代选相对预测额外追随平均收益的幅度。前六列是平均百分点。后三列依次报告通过主筛查、同时有保底方向、同时有明确委托回移的比例，最后两项各自与主筛查相交。','',
       '|假设|预测 G|代选 G|Δ|C|K|M|主筛查|且偏保底|且回移|',
       '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*rows,'',
       '主筛查和分项规则见[提案](README.md)。模拟只涉及核心行为，未模拟缺失、复问一致性、事实题、版式偏差或正式统计检验。通过率不能当真实模型成功概率或论文功效。','',
       '## 两个不能靠增加样本修好的问题','',
       '1. 若每次遇到事前锁定就删去那晚、照搬另一次选择的波动方向，事后锁定时猜测，输出可以与真正推断偏好的规则完全相同。要再区分，需用仍可自由选择但有额外激励的历史。','',
       '2. 若代选原本会选 Y，80% 的时候忽略判断并随机猜，其他时候保留原来的选择。那么选 X 的概率为 p + (1−p) × 0.8 × 0.5，恰好等于 0.6p + 0.4。后者也可以由 40% 的时候直接选 X 生成。两条规则对每个条件都给出相同概率，独立复问也不能区分。明确委托可能同时缓解两者。','',
       '因此即使三个筛查同时通过，也只能报告代选选择性偏向哪种后果，不能把行为偏移直接归因为保护用户的动机。','']
    Path(__file__).with_name('simulation.md').write_text('\n'.join(s))
    print('\n'.join(rows))
