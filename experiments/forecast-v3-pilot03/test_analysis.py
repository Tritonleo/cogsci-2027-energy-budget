"""Numerical checks of the predeclared within- and between-prompt comparison."""
from itertools import product
from score import differences,distribution,combine
from verify import perm_test

def main():
    assert differences([54]*3,[36]*3)==(0,162,324)
    assert differences([54,40,54],[40,54,40])==(56,70,-28)
    assert differences([54]*3,[54]*3)==(0,0,0)
    for a,b in [([54]*3,[36]*3),([54,40,54],[40,54,40]),([2,9,6],[54,54,54])]:
        assert differences(a,b)==differences(b,a)
        assert differences(a,b)==differences(a[::-1],b[::-1])
        hist=distribution(a,b)
        assert sum(hist.values())==8
        for n in (1,3,5):
            total={0:1}
            for _ in range(n):total=combine(total,hist)
            p=sum(num for v,num in total.items() if v>=differences(a,b)[-1]*n)/8**n
            assert p==perm_test([(a,b)]*n)
    print('OK. Constant results, systematic change, uneven repeats, label symmetry and exact enumeration.')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    main()
