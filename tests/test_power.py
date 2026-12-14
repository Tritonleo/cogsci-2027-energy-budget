import unittest
import numpy as np
from scipy.stats import beta
from power import beta_cumulants, center_shift, cf_interval, direct_interval, simulate

class TestDesignPower(unittest.TestCase):
    def test_logit_shifts(self):
        p=[.07,.4,.5,.9]
        for d in [0,.10,.20,.30]:
            x=center_shift(p,d)
            self.assertAlmostEqual((x[1]-x[0]).mean(),d)
            if d==0:
                np.testing.assert_allclose(x[0],p)
                np.testing.assert_allclose(x[0],x[1])
            self.assertTrue((x[1]>=x[0]).all())

    def test_cumulants_vs_scipy(self):
        for n in [3,4,6,36,72]:
            mean,var,skew,kurt=beta_cumulants(n)
            a=np.arange(n+1)+0.5
            ref=beta.stats(a,n+1-a,moments='mvsk')
            for x,y in zip((mean,var,skew/var**1.5,kurt/var**2),ref,strict=True):
                np.testing.assert_allclose(x,y,atol=1e-12)

    def test_symmetry(self):
        rng=np.random.default_rng(48161)
        for n,m in [(36,6),(3,72)]:
            x=rng.integers(n+1,size=(50,m))
            a,l,h=cf_interval(x,n)
            b,l2,h2=cf_interval(n-x,n)
            np.testing.assert_allclose(a,-b,atol=1e-12)
            np.testing.assert_allclose(h,-l2,atol=1e-12)
            np.testing.assert_allclose(l,-h2,atol=1e-12)
            self.assertTrue(np.all(h>l))
            ref=direct_interval(x[0],n,rng,20000)
            np.testing.assert_allclose([l[0],h[0]],ref,atol=.007)

    def test_simulation(self):
        for n in [36,48]:
            a,_=simulate([.5]*4,n,0,1567,2500)
            b,_=simulate([.5]*4,n,.20,1567,2500)
            self.assertLess(a[1]['detection'],.05)
            self.assertLess(abs(b[1]['raw_mean']-.2),.01)
            self.assertGreater(b[1]['detection'],.78)
            self.assertGreater(b[1]['coverage'],b[0]['coverage'])
