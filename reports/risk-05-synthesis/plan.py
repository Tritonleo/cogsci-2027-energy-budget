"""Planning sensitivity only. Two-sided alpha .025 per configuration, positive tail."""
import random
from math import sqrt
from statistics import mean, stdev
rng=random.Random(251225)
# Paired item contrasts, two targets, two draws per target per condition.
for n,crit in [(16,2.490),(32,2.356),(64,2.297)]:
 for effect in (0,.15,.30):
    hits=0
    for _ in range(3000):
        scores=[]
        for i in range(n):
            shift=effect+rng.choice([-.2,.2])
            base=rng.choice([.3,.7])
            def draws(p):
                return sum(rng.random()<p for j in range(4))/4
            scores.append(draws(base+shift/2)-draws(base-shift/2)-draws(base)+draws(base))
        hits+=mean(scores)>crit*stdev(scores)/sqrt(n)
    print(n,effect,round(hits/3000,3))
