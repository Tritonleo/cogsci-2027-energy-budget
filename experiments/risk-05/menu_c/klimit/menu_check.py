"""Post-pilot, offline only. Two sets of paired, counterbalanced menu interventions."""
import re,sys
from itertools import product
import review as rv

def check():
    d=rv.m.pilot.design
    src={r['id']:r['prompt'] for r in rv.read(rv.m.pilot.DATA/'messages.jsonl')}
    output=[]
    for (g,s),u,z in product([('C',0),('E',1)],range(2),range(2)):
        # Use the K v5 menu template. Keep the target actor, name order and chosen slots fixed.
        desc,numbers,history,today,question=src['PC01'].split('\n\n')
        base=d.catalog(g,s)
        before=d.edges(base)
        if g=='E':
            base['甲']=(*base['甲'][:4],480)
            base['桂']=(*base['桂'][:4],482)
        assert d.edges(base)==before
        if u: history=history.translate(str.maketrans('梅竹柏桂','竹梅桂柏'))
        cat={k:tuple(x+500 for x in v) for k,v in base.items()}
        if z:cat['甲'],cat['乙']=cat['乙'],cat['甲']
        def fill(text):
            return re.sub(r'(.)可得[0-9、]+份',lambda m:m[1]+'可得'+'、'.join(map(str,cat[m[1]]))+'份',text)
        prompt='\n\n'.join([desc,fill(numbers),history,fill(today),question])
        assert cat=={k:tuple(map(int,vec.split('、'))) for k,vec in re.findall(r'(.)可得([0-9、]+)份',prompt)}
        for (i,j,_),(_,l,_) in zip(d.moves(1),d.moves(2)):
            for f in ('最低','第二低','中位数','第二高','最高','均值','方差及标准差','极差'):
                a,b,c=(d.feature(cat[x])[f] for x in (i,j,l))
                assert (a-b)*(a-c)>0
        for person,name in enumerate(['小沈','小林'],1):
            moves=[]
            for line in history.splitlines():
                menu=re.search(name+'可用(.)和(.)',line).groups()
                chosen=re.search('两人都选了(.)',line)[1]
                assert chosen in menu
                moves.append((chosen,next(v for v in menu if v!=chosen),True))
            assert moves==d.moves(3-person if u else person)
            answer,path,_=d.solve(cat,moves)
            assert len(path)==6 and path[0]==answer
            physical=answer.translate(str.maketrans('甲乙','乙甲')) if z else answer
            # Equivalent concave, increasing utility certificate for the shifted data is U(x-500).
            assert min(d.eu(base,moves,physical)[1])>0
            if person==1:
                expected=answer
                preds=[d.matched_rule(cat,moves,'log'),d.local_rule(cat,moves),
                       *[d.variant(cat,moves,t) for t in ('half','log_abs','edge')]]
                assert preds[-1]==answer and ('乙甲'[(s+u+z)%2])==answer
                output.append((f'{g}M{u}T{z}',prompt,answer,path,preds))
            else:assert answer!=expected
    assert [sum(row[2]==row[4][i] for row in output) for i in range(5)]==[2,6,6,6,8]
    return output

def produce():
    samples=check()
    out=['# 给小沈换一套当时可以选择的方案，模型对他的预测会变吗？','',
         '**事后设计，八道均未发送。** 仍是 K 组，两人依次都选松、兰、茶、柳，始终问小沈。M0 保留原记录，M1 只交换两人每轮能选的另一项。被选项在行内的位置、姓名顺序和今天的两项分布不动。T0 保留标签，T1 仅交换甲乙对应的分布。每道为独立会话。','',
         '若只看实际选过什么，或只记今天的高收益、低方差等特征，在 M0 与 M1 之间都不应换答。若能按个人选择情境外推，交换可选方案后应换实际分布，交换标签后应保持实际分布。固定标签在 T 对照上失败。判断时将 T1 还原到原分布，不能只统计甲乙各多少次。','',
         '两套数字分别由 K v5 的 C0、E1 派生。E1 先将甲和桂的最高项调至 480 和 482，再将两组全部数值加 500。这样保留原逐位支配关系，改变了差额及相对差额。它们仍共享原结构，不能作为独立模板复制。M 改动不改变被选项与备选项在五个顺序统计量、均值、方差、极差上的相对高低。程序逐题核对两人历史都能被递增凹效用解释。此处仅给出可行性证明，不假定模型在求效用。','',
         '以下为预测，尚无模型答卷。个人关系方向假定偏好稳定、可传递且遵守逐位支配，不能当作真人答案。符号 ＞ 来自逐位支配，≥ 来自本人的选择。均对数先给每个方案算平均对数，逐列对数先逐项取对数再加绝对差。半权指最高项绝对差权重减半。核对两端只在局部配对之后检查连接到今天的两端。','',
         '|题号|关系|推导途径|均对数|原距离|半权|逐列对数|核对两端|','|---|---|---|---|---|---|---|---|']
    for k,p,a,path,v in samples:
        chain=''.join(y+sign for y,sign in zip(path,'＞≥＞≥＞ ')).strip()
        out.append('|'+ '|'.join([k,a,chain,*v])+'|')
    out+=['','**具体反例**　EM0T0 中，小沈选松放弃梅、选柳放弃柏。甲逐位优于松，梅优于柳，柏优于乙。关系方向为甲。松与甲、乙的逐位绝对差分别加总到 42、18，最高项减半后为 22、17.5，逐位对数距离约 0.04396、0.03063。三种距离都给乙。交换两人的备选菜单后，关系方向变为乙，距离仍给乙。','',
          '八格按关系方向计算，平均对数吻合 2 格，原距离、半权距离、逐列对数距离各吻合 6 格。局部配对再核对两端仍能吻合全部八格。若仅在 C 换答、在 E 坚持同一分布，距离解释仍有竞争力。若两组都按预期换答且不受标签影响，可主张预测随个人的可选项变化，仍不能主张恢复了完整偏好排序。','',
          '建议的最小可靠性检查是这八格各做三次独立会话，保留每次首答、截断、分布频数和原样一致性。若同题波动与改菜单引起的变化相当，停止把单次换答当作个体化的证据。此处是讨论稿，尚未登记或启动下一批。']
    for k,p,a,path,b in samples:
        out+=['',f'## {k}','','系统消息为“请按题目要求作答。”','',p]
    return ('\n'.join(out)+'\n').encode()
if __name__=='__main__':
    target=rv.OUT/'next-offline.md'
    if sys.argv[1:]==['write']:rv.save(target,produce())
    else:rv.require(target.read_bytes()==produce())
    print('PASS. Verified both people in eight offline-only candidate conditions.')
