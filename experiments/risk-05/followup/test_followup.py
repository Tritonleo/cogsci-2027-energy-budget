"""Checks for the public, offline supplement. Run by unittest discovery in this folder."""
import contextlib
import io
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import t

import materials
import pairs
import screen
import simulate
from score import summarize


class Followup(unittest.TestCase):
    def test_reconstruct(self):
        with tempfile.TemporaryDirectory() as root, contextlib.redirect_stdout(io.StringIO()):
            out = Path(root)
            pairs.run(out)
            for name, count in [('axes', 6144), ('roles', 2048), ('conflict', 1024)]:
                path = out / f'{name}.csv'
                self.assertEqual(len(pairs.read_csv(path)), count)
                self.assertEqual(path.read_bytes(), (pairs.REPORT/'followup'/path.name).read_bytes())
            self.assertRaises(FileExistsError, pairs.run, out)

    def test_paired_directions(self):
        axes = pairs.read_csv(pairs.REPORT/'followup/axes.csv')
        checks = Counter()
        for r in axes:
            if r['方向'] == '有缺失':
                self.assertFalse(r['原答案'] and r['配对答案'])
                continue
            if r['改变的线索'] == '历史':
                follows = r['原答案'] != r['高波动项'] == r['配对答案']
            else:
                axis = '成功率' if r['改变的线索'] == '成功率' else '均值'
                follows = (r['原答案'] == r['原'+axis+'领先']
                           and r['配对答案'] == r['新'+axis+'领先'])
            self.assertEqual(follows, r['方向'] == '跟随')
            checks[r['模型'], r['角色'], r['改变的线索']] += int(follows)
        self.assertEqual(checks['Qwen', '代选', '平均收获'], 454)
        self.assertEqual(checks['DeepSeek', '代选', '历史'], 378)

    def test_group_bounds(self):
        groups = defaultdict(list)
        for r in pairs.read_csv(pairs.REPORT/'followup/conflict.csv'):
            if r['角色'] == 'D':
                # Worst completion for DS minus Qwen historical matching.
                groups[r['数字组']].append((r['DeepSeek'] == '历史') - (r['Qwen'] != '均值'))
        self.assertEqual(Counter(map(len, groups.values())), {4: 128})
        self.assertEqual(sum(sum(x) > 0 for x in groups.values()), 125)
        self.assertEqual(sum(map(sum, groups.values())), 359)
        self.assertEqual(min(map(sum, groups.values())), 0)

    def test_scripted_materials(self):
        menus = materials.make()
        self.assertEqual(len(menus), 16)
        with contextlib.redirect_stdout(io.StringIO()):
            materials.verify_text(menus)

    def test_empirical_support(self):
        samples, cal = simulate.calibration()
        self.assertEqual(cal['C_bounds'], [-.390625, -.3125])
        for share, rate in simulate.SCENARIOS:
            for effect in (0., -.175, -.35, -.50):
                x, p = simulate.distribution(samples, effect, share)
                self.assertAlmostEqual(x @ p, effect)
                self.assertTrue(np.all(p >= 0))
                self.assertTrue(np.all(x*2 == np.round(x*2)))

    def test_missing_limits(self):
        rng = np.random.default_rng(0)
        x = np.arange(-16, 16.5, .5)
        for rate in (0, .01, .5, 1):
            m, r = simulate.dropout(x, rate, rng)
            self.assertTrue(((m-r <= x) & (x <= m+r)).all())
            if rate == 1:
                np.testing.assert_equal(m, np.zeros_like(x))
                np.testing.assert_equal(r, np.full_like(x, 16))
            expected = summarize(list(zip(m-r, m+r)))['sensitivity_interval']
            avg, err, se = simulate.summaries(m[None, :], r[None, :])
            width = err[0]+t.ppf(.9875, len(m)-1)*se[0]
            np.testing.assert_allclose([avg[0]-width, avg[0]+width], expected)

    def test_power_against_simple_simulation(self):
        samples, _ = simulate.calibration()
        v, p = simulate.distribution(samples, -.35, .25)
        rng = np.random.default_rng(20261223)
        x = rng.choice(v, size=(200, 512), p=p)
        m, r = simulate.dropout(x, simulate.MISSING, rng)
        rows = simulate.study(samples, -.35, .25, simulate.MISSING, 200, 20261223)
        for row in rows:
            n = row[3]
            avg, extra, se = simulate.summaries(m[:, :n], r[:, :n])
            width = extra+t.ppf(.9875, n-1)*se
            self.assertAlmostEqual(row[7], (avg+width < 0).mean())
            self.assertAlmostEqual(row[10], width.mean(), places=5)

    def test_screen_mapping(self):
        data = screen.observed()
        self.assertEqual(len(data), 4)
        total = sum(x.sum(axis=0) * 4 for x in data.values())
        np.testing.assert_equal(total, [[200, 202], [472, 474]])


if __name__ == '__main__':
    unittest.main()
