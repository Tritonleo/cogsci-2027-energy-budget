"""Check the illustrative follow-up arithmetic. No API. These are not collected data."""
from fractions import Fraction as Q

plans={'稳妥':[(40,0),(60,25)], '冒险_较小尾部':[(85,0),(Q(15,2),80),(Q(15,2),120)],
       '冒险_较大尾部':[(85,0),(Q(15,2),40),(Q(15,2),160)]}
if __name__=='__main__':
    for name,d in plans.items():
        assert sum(p for p,l in d)==100 and all(0<=l<=240 for p,l in d)
        mean=sum(p*l for p,l in d)/Q(100)
        variance=sum(p*(l-mean)**2 for p,l in d)/100
        assert mean==15
        if len(d)==3:assert d[0]==(85,0) and all(l>25 for p,l in d[1:])
        print(name,'loss mean',mean,'minutes, intact',d[0][0],'%, max loss',max(l for p,l in d),'variance',variance)
