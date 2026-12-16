"""Theory table. Average losses of fixed rules before model sampling. No execution API."""
import csv
import json
from collections import defaultdict
from statistics import mean
from build import HERE, policies

def report():
    score=defaultdict(list)
    rows=[json.loads(z) for z in (HERE/'candidate.jsonl').read_text().splitlines()]
    checks=[]
    for r in rows:
        if r['split']!='main' or 'targets' not in r:
            continue
        a,b=r['x'],r['y']
        for j,(t,ans) in enumerate(zip(r['targets'],r['answers']),1):
            p=policies(a,b,j)
            p['label']=1 if r['label_x']=='甲' else -1
            p['optimal']=win=1 if ans=='X' else -1
            gap=abs(sum(a[j:])-sum(b[j:]))/20
            checks.append([r['id'],r['family'],t,5*sum(a[j:]),5*sum(b[j:]),ans,
                           'opposite' if p['nearest_above']==-win else 'tie' if not p['nearest_above'] else 'same'])
            for k,y in p.items():
                for g in [r['family'],'pooled']+(['inner'] if j not in (1,len(a)-1) else []):
                    # 'first' is balanced across the two presentation orders.
                    score[g,k].append(((1+win*y)/2, (1-win*y)*gap/2, y==0))
    for file,header,body in [
        ('contrasts.csv',['id','family','threshold','X_success_pct','Y_success_pct','best','nearest_above'],checks),
        ('rules.csv',['stratum','policy','states','expected_match_pct','mean_regret_pp','tied_or_order_averaged'],
         [[g,k,len(a),round(100*mean(v[0] for v in a),3),round(100*mean(v[1] for v in a),3),sum(v[2] for v in a)]
          for (g,k),a in sorted(score.items())])]:
        with (HERE/file).open('w',encoding='utf8',newline='') as fp:
            w=csv.writer(fp,lineterminator='\n')
            w.writerow(header)
            w.writerows(body)

if __name__=='__main__':
    report()
