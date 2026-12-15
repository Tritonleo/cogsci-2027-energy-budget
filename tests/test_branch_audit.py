import unittest

import branch_audit as audit


class BranchAuditTest(unittest.TestCase):
    def test_only_complete_endings(self):
        for text in ('50% 可能', '50\n后面还有解释', '0 或 50', '答 100', '', '\\boxed{50}', '50\n```'):
            self.assertEqual(audit.ending(text), ('unparsed', None))
        self.assertEqual(audit.ending('正文有50\n99'), ('integer', '99'))
        self.assertEqual(audit.ending('**答案：** 0'), ('answer', '0'))
        self.assertEqual(audit.ending('正文\n```text\n50\n```'), ('code', '50'))
        self.assertEqual(audit.ending('\\[\n\\boxed{100}\n\\]'), ('boxed', '100'))

    def test_runs(self):
        rows, differences = audit.compare()
        self.assertEqual([d['id'] for d in differences], ['plan-2123'])
        self.assertEqual([r['correct'] for r in rows], [1296,1295])
        self.assertEqual([r['C_30'] for r in rows], [108,107])
        for r in rows:
            self.assertEqual((r['N_20'], r['N_30'], r['C_20']), (0,0,108))
            self.assertEqual((r['outside_changes'], r['equal_matched_rates']), (0,5))
            self.assertEqual(r['calibration_correct'], 960)

    def test_scoring_separated(self):
        rows = audit.v3()
        self.assertEqual(sum(r['strict_valid'] for r in rows), 0)
        self.assertEqual(sum(r['final_correct'] for r in rows), 24)
        self.assertEqual(sum(r['consistent'] for r in rows), 9)
        self.assertEqual(sum(r['both_correct'] for r in rows), 9)
