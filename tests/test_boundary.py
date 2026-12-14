import unittest
import numpy as np
from scipy.stats import binom
from design import D
from boundary_check import bootstrap_above,crossing_mass,scenario

class TestBoundaries(unittest.TestCase):
    def test_exact_tail(self):
        rng=np.random.default_rng(7216)
        for r in (3,4,6):
            x=rng.integers(0,r+1,size=(10,12))
            probs=bootstrap_above(x,r)
            for row,p in zip(x,probs):
                v=np.array([1.])
                for item in row:
                    v=np.convolve(v,binom.pmf(np.arange(r+1),r,item/r))
                self.assertAlmostEqual(p,v[6*r+1:].sum(),places=11)

    def test_unique_crossing(self):
        x=np.array([[0,0,1,1],[0,1,0,1],[1,1,1,1],[1,0,0,0],[0,0,0,0]])
        np.testing.assert_array_equal(crossing_mass(x).sum(axis=1),[1,0,0,0,0])
        self.assertAlmostEqual(crossing_mass(np.full(9,.5)).sum(),8/512)

    def test_ideal(self):
        for pair in D['pairs']:
            for shift in (True,False):
                v=scenario(np.array(pair['s']),pair['cost'],36,1.,shift,987,25)
                self.assertEqual(v['correct_classification'],1)
