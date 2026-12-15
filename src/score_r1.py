"""Score and report the exploratory R1 qualification run."""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

from ability_screen import ROOT, dump
from check import emit_csv
from final_check import BASE, check_answers, questions

DIR=BASE/'r1-maas-01'
OUT=ROOT/'reports/final-check/r1-maas'
NAME='deepseek-r1-maas'


def main():
    rows=[json.loads(s) for s in (DIR/'check.jsonl').read_text().splitlines()]
    byid={r['id']:r for r in rows}
    assert len(byid)==len(questions())
    rows=[byid[q['id']] for q in questions()]  # align by id, not file order
    items,boards,pairs,summary=check_answers(NAME,[dict(id=r['id'],raw=r['raw']) for r in rows])
    byid={r['id']:r for r in rows}
    out=[]
    for i in items:
        r=byid[i['id']]
        out.append(dict(id=i['id'],board=i['board'],part=i['part'],gold=i['gold'],
                        answer=i['answer'],valid=int(i['valid']),correct=int(i['correct']),
                        relaxed=i['relaxed'],think_chars=r.get('think_chars'),
                        output_tokens=r['output'],elapsed_ms=r.get('elapsed_ms'),
                        finish=r['finish'],raw=r['raw']))
    emit_csv(OUT/'items.csv',out)
    emit_csv(OUT/'boards.csv',[{**dict(board=b['board'],gold=b['gold'],low=b['low'],
                                       high=b['high'],chance=b['chance'],
                                       all_correct=int(b['all_correct']),implied=b['implied'])}
                               for b in boards])
    # behaviour stats
    outs=[r['output'] for r in rows]
    thinks=[r.get('think_chars') or 0 for r in rows]
    elaps=[r.get('elapsed_ms') or 0 for r in rows]
    stats=dict(n=len(rows),finish=dict(Counter(r['finish'] for r in rows)),
               output_tokens=dict(mean=round(statistics.mean(outs),1),
                                  median=statistics.median(outs),max=max(outs)),
               think_chars=dict(mean=round(statistics.mean(thinks),1),
                                median=statistics.median(thinks),max=max(thinks)),
               elapsed_sec=dict(mean=round(statistics.mean(elaps)/1000,1),
                                median=round(statistics.median(elaps)/1000,1)),
               status=dict(Counter(r['status'] for r in rows)),
               estimated_cny=round(sum(r['input']*4+r['output']*16 for r in rows)/1e6,4))
    print(json.dumps(stats,ensure_ascii=False,indent=1))
    print('CHECK',json.dumps(summary,ensure_ascii=False))
    (OUT/'summary.json').write_text(json.dumps(dict(stats=stats,check=summary),ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    main()
