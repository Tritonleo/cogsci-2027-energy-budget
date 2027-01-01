import copy
import itertools
import unittest
import build
from score import *

class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q=load(HERE/"prompts.jsonl")
        cls.plan=load(HERE/"plan.jsonl")
        cls.bank={z["id"]:z for z in cls.q}

    def mock(self,arm_x):
        for s in self.plan:
            q=self.bank[s["id"]]
            if q["key"]:
                a=q["key"]
            else:
                a=("甲乙甲乙"if q["arm"]in arm_x else "乙甲乙甲")["ABCD".index(q["form"])]
            yield dict(index=s["index"],body_sha256=s["body_sha256"],
                       http_status="200",finish_reason="stop",error="",content=a)

    def test_frozen(self):
        self.assertEqual(build.make_prompts(),self.q)
        self.assertEqual(build.plan(self.q),self.plan)
        self.assertEqual(json.loads((HERE/"params.json").read_text()),build.PARAMS)
        validate(self.q,self.plan,build.PARAMS)

    def test_leak_even_after_rehash(self):
        q=copy.deepcopy(self.q)
        z=next(f for f in q if f["arm"]=="M0")
        z["messages"][1]["content"]=z["messages"][1]["content"].replace("□","松",1)
        z["sha256_messages"]=build.sha(build.encode(z["messages"]))
        with self.assertRaises(AssertionError):
            validate(q,build.plan(q),build.PARAMS)

    def test_signflip(self):
        v=np.array([0,1,2,-2,1,-1,4,-3,2,-5,7,3,0,1,5,0])
        all_signs=np.array(list(itertools.product((-1,1),repeat=16)))
        self.assertEqual(exact(v[None])[0],np.mean(abs(all_signs@v)>=abs(v.sum())))

    def test_menus(self):
        r=score(self.mock({"N"}),100)
        self.assertEqual(r["effects"]["menus0"]["pp_min"],100)
        self.assertEqual(r["effects"]["disclose0"]["decision"],"small")
        self.assertEqual(r["effects"]["menus0"]["BA_minus_AB"]["pp_min"],0)
        self.assertEqual((r["pairs_complete"],r["flips"]),(320,0))

    def test_disclose(self):
        r=score(self.mock({"N","M0","M1","H1"}),100)
        self.assertEqual(r["effects"]["disclose0"]["decision"],"positive")
        self.assertEqual(r["effects"]["selectivity"]["pp_min"],-100)

    def test_missing(self):
        t=list(self.mock({"N"}))
        i=next(i for i,s in enumerate(self.plan)if self.bank[s['id']]['arm']=='N')
        t[i]["finish_reason"]="length"
        r=score(t,100)
        self.assertFalse(r["eligible"])
        self.assertEqual(r["effects"]["total0"]["pp_min"],100-100/128)
        self.assertEqual(r["effects"]["total0"]["pp_max"],100)
        self.assertNotIn("decision",r["effects"]["total0"])
        self.assertEqual(r["flips_max"],1)
        with self.assertRaises(ValueError):
            score(t+[t[0]],100)
        t[0]["body_sha256"]="bad"
        with self.assertRaises(ValueError):
            score(t,100)

    def test_formula(self):
        r=score([],100)
        self.assertEqual(r['effects']['selectivity']['pp_min'],-200)
        self.assertEqual(r['effects']['selectivity']['pp_max'],200)
        self.assertEqual(r['effects']['total0']['BA_minus_AB']['pp_max'],200)

    def test_invalid(self):
        r=dict(http_status="200",finish_reason="stop",error="",content=" 甲 ")
        self.assertEqual(valid(r),"甲")
        for changes in [dict(http_status='503'),dict(finish_reason='length'),dict(error='broken'),dict(content="乙。")]:
            self.assertIsNone(valid({**r,**changes}))

if __name__=="__main__":
    unittest.main()
