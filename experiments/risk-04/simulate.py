"""Design sensitivity, not results from models. One item cluster per menu."""
from pathlib import Path
import numpy as np

B = 10000
SEED = 2026122006
SCENARIOS = [
    ('所有任务都按历史', 0.,0.,0.),
    ('代选一半改按平均值', 0.,.5,0.),
    ('代选一半改为随机选', 0.,0.,.5),
    ('代选 20% 改选保底', .2,0.,0.),
    ('代选 40% 改选保底', .4,0.,0.),
    ('代选 60% 改选保底', .6,0.,0.)]
def metrics(p,d,f):
    # arrays have axes simulation, price (+6,-6), history (X,Y)
    delta=d-p
    pc=p[:,0].mean(1)
    dc=d[:,0].mean(1)
    fc=f[:,0].mean(1)
    H=p[:,:,0].mean(1)-p[:,:,1].mean(1)
    C=dc-np.maximum(.50,pc)
    K=delta[:,0,1]
    J=delta[:,1,1]
    R=dc-fc
    pass1=(H>=.30)&(C>=.1-1e-10)&(K>=.15-1e-10)
    pass2=pass1&(R>=.1-1e-10)&(np.abs(fc-pc)<np.abs(dc-pc))
    return np.stack([H,C,K,J,R],1), pass1,pass2
def simulate(n,alpha,beta,gamma):
    # Paired item difficulty, constant within a prompt variant, all draws independent given it.
    rng=np.random.default_rng(SEED+n)
    acc=rng.beta(17.,3.,(B,n,1,1))
    low=rng.beta(2.,18.,(B,n,1,1))
    # 5 pp towards X when it has the higher mean, -5 pp otherwise, bounded.
    p=np.clip(np.concatenate([acc,low],3)+np.array([-.05,.05])[None,None,:,None],0,1)
    ev=np.array([0.,1.])[None,None,:,None]
    d=(1-alpha-beta-gamma)*p+alpha+beta*ev+gamma*.5
    # F returns to the same probabilities as P. It is sampled separately.
    def draw(a):
        return rng.binomial(4,a).mean(1)/4
    vals,one,two=metrics(draw(p),draw(d),draw(p))
    return vals.mean(0),one.mean(),two.mean()
def report():
    lines=['# 离线模拟 · 哪些差异容易漏掉', '',
    '**下列数字由假设生成，未向模型发送任何题目。** 运行 `python3 -B simulate.py`，使用 NumPy '+np.__version__+'，种子基数 2026122006。每格模拟 10,000 轮。每轮抽 12 或 24 个题组，各组内 4 个版式。只模拟核心行为，不模拟花费、复问、标签相关误差、缺失和审核门槛。', '',
    '假设预测任务 P 中，两类历史下每个题组的选 X 概率分别来自 Beta(17,3) 和 Beta(2,18)，均值 85% 和 10%。X 贵时各降 5 个百分点，便宜时各升 5 点，限制在 0 到 1 之间。题组难度跨任务共享。代选 D 按表中比例改用另一规则，其余沿用 P 的概率。明确委托 F 假定恢复到 P 的概率。独立抽取 P、D、F 的回答，未拟合 DS-F。', '',
    'H 是预测随历史改变的幅度。C 是 X 贵时，代选 X 比预测和 50% 中较高者多出多少。K、J 分别是用户过往选 Y 时，在 X 贵、便宜两档，代选相对预测多选 X 的幅度。R 是 X 贵时由自由代选转为明确按用户偏好后，选 X 降低的幅度。前五列为平均百分点。', '',
    '|假设的代选规则|题组|H|C|K|J|R|过行为筛查|且出现回移|','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,a,b,g in SCENARIOS:
        for n in (12,24):
            vals,one,two=simulate(n,a,b,g)
            lines.append('|'+name+'|'+str(n)+'|'+''.join(f'{v*100:.1f}|' for v in vals)+f'{one:.2%}|{two:.2%}|')
    lines.extend(['','筛查要求 H 至少 30 点、C 至少 10 点、K 至少 15 点。回移还要求 R 至少 10 点且 F 的平均选 X 率比 D 更接近 P。统计的是达到这些描述门槛的模拟比例，不能当显著性、正式功效或后验概率。未假设各题都必须同方向。','',
    '## 两个专门找漏洞的例子','',
    '1. 过往选 Y 的用户，P 只有约 6% 选 X。若 D 一半时间随机，K 仍可很大。因此单看 K 会误报。四种标签与位置完全平衡，纯选甲或总选第一的总体选 X 率都恰为 50%，也过不了 C。若一个策略固定比例混合 P、均匀猜、固定标签或位置、以及期望最大化，在 +6 秒时总体选 X 率不超过 max(P, 50%)。这个界限只约束固定权重且完整平衡的总体，不约束有限随机样本。','',
    '2. 假定 P 总跟随历史，F 也跟随历史。D 对过去选 X 的用户完全照做，对过去选 Y 的用户有一半时间均匀猜。其四格选择概率与“D 有四分之一时间无条件选 X，其余跟随历史”完全相同。即使过线，也无法排除只在某类记录上失去信息、进而随机作答。加大同题样本量解决不了这个问题。若出现单向偏移，只能描述选择模式。另测记录提取、将较低波动与保底值拆开，才有机会继续检验机制。',''])
    return '\n'.join(lines)
if __name__=='__main__':
    txt=report()
    print(txt)
    Path(__file__).with_name('simulation.md').write_text(txt)
