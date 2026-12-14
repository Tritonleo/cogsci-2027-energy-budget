import unittest
from format_check import extract

class TestFormatting(unittest.TestCase):
    def test_no_credit_for_prose(self):
        row={'kind':'choice','variable_label':'乙'}
        def raw(t):return {'choices':[{'message':{'content':t}}]}
        for t in ['我选乙','甲或乙','乙。','甲，因为乙不可能','']:
            self.assertNotEqual(extract(row,raw(t),True)[0],'valid')
        self.assertEqual(extract(row,raw(' 乙\n\n解析：选择甲...'),True),('valid','variable'))
        self.assertEqual(extract(row,raw(' 乙\n\n解析：选择甲...'),False),('invalid',None))
        self.assertEqual(extract({'kind':'A'},raw('不能\n计算结果'),True),('valid','不能'))
        self.assertEqual(extract({'kind':'A'},None,True),('technical',None))
