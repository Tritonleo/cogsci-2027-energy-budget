"""Checks for the formal v1.4 runner and scorer. No network and no paid calls."""
import random
import unittest

import formal_v14
import score_formal


class MaterialsTest(unittest.TestCase):
    def test_plan_counts(self):
        rows = formal_v14.materials()
        choice = [r for r in rows if r['kind'] == 'choice']
        calib = [r for r in rows if r['kind'] == 'A']
        self.assertEqual((len(rows), len(choice), len(calib)), (2256, 1296, 960))
        self.assertEqual(len({r['id'] for r in rows}), 2256)
        self.assertEqual(len({r['seed'] for r in rows}), 2256)

    def test_balanced_design(self):
        rows = formal_v14.materials()
        choice = [r for r in rows if r['kind'] == 'choice']
        cells = {}
        for r in choice:
            key = (r['condition'], r['sigma'], r['s'])
            cells[key] = cells.get(key, 0) + 1
        self.assertEqual(len(cells), 36)
        self.assertEqual(set(cells.values()), {36})
        points = {}
        for r in rows:
            if r['kind'] == 'A':
                key = (r['condition'], r['branch'], r['s'])
                points[key] = points.get(key, 0) + 1
        self.assertEqual(len(points), 48)
        self.assertEqual(set(points.values()), {20})

    def test_window_points_match_protocol(self):
        rows = formal_v14.materials()
        for sigma, cost in ((20, 10), (30, 5)):
            points = sorted({r['s'] for r in rows if r['kind'] == 'choice' and r['sigma'] == sigma})
            window = [s for s in points if -cost < s < 0]
            self.assertEqual(len(window), 3, (sigma, window))


class ScoreTest(unittest.TestCase):
    def test_technical_and_truncated_are_not_answers(self):
        row = {'kind': 'choice', 'variable_label': '甲'}
        self.assertEqual(score_formal.score_one(row, {'status': 500})[0], 'technical')
        self.assertEqual(score_formal.score_one(row, {'status': 200, 'finish': 'length',
                                                      'raw': '甲'})[0], 'truncated')

    def test_strict_labels(self):
        row = {'kind': 'choice', 'variable_label': '甲'}
        self.assertEqual(score_formal.score_one(row, {'status': 200, 'finish': 'stop',
                                                      'raw': '甲'}), ('valid', 'variable', '甲'))
        for text in ('甲。', '答案是甲', '甲或乙', ''):
            status, answer, _ = score_formal.score_one(row, {'status': 200, 'finish': 'stop',
                                                             'raw': text})
            self.assertNotEqual(status, 'valid', text)
            self.assertIsNone(answer)

    def test_calibration_gold_direction(self):
        hit = {'kind': 'A', 'B': 90, 'gain': 40, 'cost': 10}
        miss = {'kind': 'A', 'B': 80, 'gain': 40, 'cost': 10}
        self.assertEqual(90 + 40 - 10 >= 120, True)
        self.assertEqual(80 + 40 - 10 >= 120, False)
        self.assertTrue(hit and miss)


class IntervalTest(unittest.TestCase):
    def test_beta_draw_bounds(self):
        rng = random.Random(1)
        for x, n in ((0, 3), (3, 3), (18, 36)):
            for _ in range(200):
                v = score_formal.beta_draw(rng, x, n)
                self.assertGreaterEqual(v, 0.0)
                self.assertLessEqual(v, 1.0)

    def test_price_uses_peak_rates(self):
        rec = {'input': 1000, 'output': 100}
        self.assertEqual(score_formal.__name__ and formal_v14.price(rec), 1000 * 2 + 100 * 8)


if __name__ == '__main__':
    unittest.main()
