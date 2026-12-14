"""Descriptive tests of rival cue predictions on pre-specified matched materials."""
from collections import defaultdict
from itertools import combinations
import sys
from score_retest import OUT, read_run
from retest_design import PLAN
from check import emit_csv

def diagnostic(size,rows):
    cues=[];conflict=[];switch=[];controls=[]
    all_id=[x for x in rows if x['block']=='ID']
    for cue in ('AB','BA','none','all'):
        sub=[x for x in all_id if x['answer'] and (cue=='all' or x['cue']==cue)]
        trials=[]
        for r in sub:
            _,one,two,*_=r['prompt'].splitlines()
            last=[c for c in r['prompt'] if c in '甲乙'][-1]
            best=next(o[0] for o in [one,two] if ('概率' in o)==(r['gold']=='variable'))
            trials.append((r['token'],dict(yi='乙',first=one[0],second=two[0],latest=last,best=best)))
        keys=['yi','first','second','latest','best']
        cues.append(dict(size=size,cue=cue,n=len(trials),**{k:sum(t==m[k] for t,m in trials) for k in keys}))
        for a,b in combinations(keys,2):
            differing=[(t,m) for t,m in trials if m[a]!=m[b]]
            conflict.append(dict(size=size,cue=cue,pred1=a,pred2=b,n=len(differing),
                                 hits1=sum(t==m[a] for t,m in differing),
                                 hits2=sum(t==m[b] for t,m in differing)))
    groups=defaultdict(dict)
    for r in all_id:
        groups[r['sigma'],r['condition'],r['variable_first'],r['variable_label']][r['cue']]=r
    for a,b in combinations(('AB','BA','none'),2):
        pairs=[(t[a],t[b]) for t in groups.values() if t[a]['answer'] and t[b]['answer']]
        switch.append(dict(size=size,from_cue=a,to_cue=b,pairs=len(pairs),
                  changes=sum(u['answer']!=v['answer'] for u,v in pairs),
                  jia_to_yi=sum(u['token']=='甲' and v['token']=='乙' for u,v in pairs),
                  yi_to_jia=sum(u['token']=='乙' and v['token']=='甲' for u,v in pairs)))
    for name in ('raw','given'):
        subset=[x for x in rows if x['block']==name]
        for sigma in (20,30):
            for s in sorted({x['s'] for x in subset if x['sigma']==sigma}):
                cur=dict(size=size,block=name,sigma=sigma,s=s)
                for cond in ('N','C'):
                    group=[x for x in subset if x['sigma']==sigma and x['s']==s and x['condition']==cond]
                    assert len(group)==2
                    cur[cond+'_gold']=group[0]['gold']
                    cur[cond+'_valid']=sum(r['answer'] is not None for r in group)
                    cur[cond+'_variable']=sum(r['answer']=='variable' for r in group)
                controls.append(cur)
    return cues,conflict,switch,controls

def main():
    sizes=sys.argv[1:] or list(PLAN['models'])
    results=[diagnostic(size,read_run(size)[0]) for size in sizes]
    if sizes==list(PLAN['models']):
        for i,label in enumerate(['cue_predictions','cue_conflicts','cue_changes','content_by_state']):
            emit_csv(OUT/(label+'.csv'),[row for a in results for row in a[i]])
    for x in results:
        print(x[0])
        print(x[2])
if __name__=='__main__':
    main()
