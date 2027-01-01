from auxiliary import *
from diagnostics import diagnostics
from itertools import product
from collections import Counter
def directly(d):
    data=rows(d/'replacement/questions_answers.csv')
    first=rows(d/'first_attempt/questions_answers.csv')
    for source,folder in [(data,'replacement'),(first,'first_attempt')]:
        target={r['effect']:r for r in rows(d/folder/'effects.csv')}
        for f in ['C','C_A','C_B']:
            qb=[r for r in source if r['kind']=='prediction' and r['test']==('1'if f=='C' else '2') and r['arm']!='orig']
            gp=sorted({t['group']for t in qb});m=[t for t in qb if not t['response']]
            if len(m)>12:continue
            def pm(t):
                if f=='C':return 1 if t['arm']=='near'else -1
                if f=='C_A':return 1 if t['h']==t['A']else -1
                return 1 if t['B']=='0'else -1
            a=[];p=[]
            for zz in product([0,1],repeat=len(m)):
                fill={t['index']:v for t,v in zip(m,zz)};s=Counter()
                for u in qb:s[u['group']]+=pm(u)*fill.get(u['index'],int(u['response']=='X'))
                gs=[s[g]for g in gp];arr=np.array([k for k in gs if k])
                signs=list(product([-1,1],repeat=len(arr)))
                pv=sum(abs(sum(u*v for u,v in zip(arr,z)))>=abs(sum(gs))for z in signs)/len(signs)
                p.append(pv);a.append(sum(gs)*200/len(qb))
            assert max(p)==float(target[f]['p'])
            assert abs(min(a)-float(target[f]['lo_pp']))<1e-8 and abs(max(a)-float(target[f]['hi_pp']))<1e-8
    print('Independent exact sign flips and all four-missing allocations verified.')
def rerun():
    d=C/'data';directly(d)
    with tempfile.TemporaryDirectory()as td:
        p=Path(td)
        for f in ['attempts.csv','audit.json']:shutil.copy2(d/f,p/f)
        for sub in ['replacement','first_attempt']:
            (p/sub).mkdir()
            for f in ['answers.csv','questions_answers.csv']:shutil.copy2(d/sub/f,p/sub/f)
        assessments(p);extra(p);diagnostics(p)
        files=[f for f in p.rglob('*') if f.is_file()]
        for f in files:assert f.read_bytes()==(d/f.relative_to(p)).read_bytes(),f.name
        print('Matched files',len(files))
if __name__=='__main__':rerun()
