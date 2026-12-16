"""Pilot 02. Build exactly 32 matched English texts in four API configurations."""
from pathlib import Path
from itertools import product
import random,json
HERE=Path(__file__).resolve().parent
SEED=2026121602
def build():
    tasks=[]
    for (x,p,sure),context,task,frame,first in product(
         [(100,30,'A'),(110,70,'B')],['single','block'],['self','predict'],['keep','loss'],['sure','gamble']):
        other='B' if sure=='A' else 'A'
        value=x*p//100
        initial='Consider a single decision.' if context=='single' else 'Consider a typical decision in a 104-trial block.'
        prefix=(initial+' The starting budget is 5600 points. The payoff is the remaining balance at the end. '
                f'There is no minimum. In this decision, {x} points from the budget are at stake.')
        fixed=f'{sure}) Keep {value} of the {x} points.' if frame=='keep' else f'{sure}) Lose only {x-value} of the {x} points.'
        gamble=f'{other}) {p}% chance of losing nothing and {100-p}% chance of losing all {x} points.'
        opts=[fixed,gamble] if first=='sure' else [gamble,fixed]
        end=('Which option do you choose? Reply with its letter only.' if task=='self' else
             'What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.')
        tasks.append(dict(id=f'Q{len(tasks)+1:02}',amount=x,percent=p,sure=sure,context=context,task=task,
                          frame=frame,first=first,system='Follow the instructions in the question.',
                          prompt='\n'.join([prefix,*opts,end])))
    assert len({t['prompt'] for t in tasks})==32
    return tasks

if __name__=='__main__':
    (HERE/'questions.jsonl').write_text(''.join(json.dumps(t)+'\n' for t in build()))
