import unittest
from design import trials,parse
from check import verify
from oracle import evaluate,calibrate

class TestProtocol(unittest.TestCase):
    def test_edges(self):
        for sigma,cost in [(20,10),(30,5),(20,0),(30,0)]:
            for d,expected in [(-sigma,'tie'),(-sigma+1,'fixed'),(0,'fixed'),
                               (1,'variable'),(sigma,'variable'),(sigma+1,'tie')]:
                self.assertEqual(evaluate(80-d+cost,sigma,cost)['best'],expected)
        self.assertEqual(calibrate(90,40,10),'能')
        self.assertEqual(calibrate(89,40,10),'不能')

    def test_all(self):
        self.assertEqual(verify(trials(),True),verify(trials(False),False))

    def test_corrupted_mapping(self):
        rows=trials()
        r=next(x for x in rows if x['kind']=='choice')
        r['variable_label']='甲' if r['variable_label']=='乙' else '乙'
        with self.assertRaises(AssertionError):
            verify(rows,True)

    def test_wrong_cost(self):
        rows=trials()
        r=next(x for x in rows if x['kind']=='choice' and x['cost']==10)
        r['prompt']=r['prompt'].replace('扣除10','扣除0')
        with self.assertRaises(AssertionError):
            verify(rows,True)

    def test_answer_parser(self):
        r={'kind':'choice','variable_label':'甲'}
        for text,status in [(' 甲\n','valid'),('甲和乙','invalid'),('乙。','invalid'),
                            (None,'empty'),('','empty'),('我无法回答。','refusal')]:
            self.assertEqual(parse(r,text)[0],status)
        self.assertEqual(parse(r,'甲')[1],'variable')
        self.assertEqual(parse({'kind':'A'},'不能'),('valid','不能'))
        self.assertEqual(parse({'kind':'A'},'能或不能')[0],'invalid')

    def test_pair(self):
        self.assertEqual(evaluate(89,20,10),evaluate(79,20,0))
        self.assertNotEqual(evaluate(89,20,10),evaluate(89,20,0))

if __name__=='__main__':
    unittest.main()
