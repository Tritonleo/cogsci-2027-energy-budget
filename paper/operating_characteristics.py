"""Illustrative sensitivity for the *future* four-cell design. No empirical inputs."""
from math import comb
from fractions import Fraction

def upper_tail(n, threshold, p):
    return sum(comb(n,k)*p**k*(1-p)**(n-k) for k in range(threshold,n+1))

def diagonal(a,b):
    # Probability the observed X count is strictly greater in the first cell.
    return sum(comb(6,i)*a**i*(1-a)**(6-i)*comb(6,j)*b**j*(1-b)**(6-j)
               for i in range(7) for j in range(i))

def sensitivity():
    threshold=next(k for k in range(25) if upper_tail(24,k,Fraction(1,2))<=Fraction(1,20))
    assert threshold==17
    print('Illustration only. Passing groups required:',threshold)
    print('Single response concordance, joint group success, 17+ groups')
    for n in [50,55,60,65,70,75,80]:
        p=Fraction(n,100)
        one=diagonal(p,1-p)
        assert one==upper_tail(12,7,p)
        joint=one**2
        print(float(p),round(float(joint),6),round(float(upper_tail(24,threshold,joint)),6))
    # Equal mean concordance, heterogeneous groups, p=0.50 or 0.90 with equal probability.
    hetero=sum(diagonal(Fraction(n,10),1-Fraction(n,10))**2 for n in (5,9))/2
    print('Mean 0.70 with group heterogeneity',float(hetero),float(upper_tail(24,threshold,hetero)))

if __name__=='__main__':sensitivity()
