import unittest
from caraco import material,verify,parse
from caraco_run import estimate,ATTEMPTS,BUDGET

class Caraco(unittest.TestCase):
    def test_schedule(self):
        rows=material()
        verify(rows)
        self.assertLessEqual(sum(map(estimate,rows))*ATTEMPTS,BUDGET)
        for q in rows[:64]:
            self.assertNotIn('gold',q)
            self.assertEqual(q['prompt'].count('50%'),2)
            self.assertEqual(q['prompt'].count('甲'),1)
            self.assertEqual(q['prompt'].count('乙'),1)
            self.assertEqual(q['reserve']+q['gain']-q['target'],q['margin'])

    def test_accept(self):
        for task,candidate,value in [('choice','甲','甲'),('rule','答案：乙。','乙'),
            ('threshold','**答案：** 不能','不能'),('sum','\\[\n\\boxed{125}\n\\]','125'),
            ('sum','如下\n```text\n95\n```','95'), ('choice','我选甲','甲')]:
            strict,final,_=parse(task,candidate,'stop')
            self.assertEqual(final,value)
            self.assertEqual(strict,value if candidate==value else None)

    def test_reject(self):
        for task,candidate in [('choice','都不选'),('rule','甲或乙'),('choice','甲\n乙'),
            ('threshold','能或不能'),('sum','125 或者 120'),('choice','考虑甲和乙\n甲'),
            ('sum','123\n结果不确定'), ('choice','甲）'),('threshold','能\n不能')]:
            self.assertIsNone(parse(task,candidate,'eog')[1])
        self.assertIsNone(parse('sum','115','length')[1])
        self.assertIsNone(parse('choice','\n','newline')[1])
