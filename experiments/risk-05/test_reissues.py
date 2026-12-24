"""All requests here are local synthetic responses, including failure scenarios."""
import gzip
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import collect_e2 as c
import resume_e2 as r
import retry_e2 as retry
from report_reissues import augmented


class RetryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=c.read(c.BASE/'e2-frozen.jsonl')

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)/"e2-data"
        self.root.mkdir()
        self.holds={("DS",p["ticket"]):dict(sha256=p["sha256"],body_sha256=c.sha(c.payload("DS",p)))
                    for p in self.plan}
        self.answers={t:dict(sent=True,response_ids=["old"+t[1]]) for t in self.holds if t not in retry.GAP}
        self.calls=[]
        self.cost=62500000
        old=c.recover
        def recover(root,plan):
            if root==self.root:return self.holds,self.answers,self.cost
            return old(root,plan)
        for guard in [patch.object(c,"recover",side_effect=recover),
                      patch.object(c,"now",return_value=c.NOON_START.isoformat()),
                      patch.object(c,"connect",side_effect=AssertionError("network disabled"))]:
            guard.start()
            self.addCleanup(guard.stop)

    def fake(self,k,p,key):
        self.calls.append(p["ticket"])
        data=dict(id="fake-"+p["ticket"],model=c.MODEL[k],choices=[dict(
            delta={"content":"乙"},finish_reason="stop")],usage=dict(prompt_tokens=500,completion_tokens=300))
        raw=b'data: '+c.encode(data)+b'\n\ndata: [DONE]\n'
        record=dict(configuration=k,run_id=c.RUN,ticket=p["ticket"],sha256=p["sha256"],
                    body_sha256=c.sha(c.payload(k,p)),http=200,sent=True,raw_sha256=c.sha(raw),
                    begin=c.now(),end=c.now())
        c.parse(k,record,raw)
        return record,gzip.compress(raw)

    def test_only_exact_gap(self):
        batch=retry.packets(self.plan,self.holds,self.answers)
        self.assertEqual(len(batch),24)
        self.assertEqual(len(set(retry.ORIGINAL)),24)
        for p,t in zip(batch,retry.ORIGINAL):
            self.assertEqual(c.payload("DS",p),c.payload("DS",self.plan[int(t[3:])-1]))
        self.answers["DS",retry.ORIGINAL[0]]=dict(sent=True)
        with self.assertRaises(SystemExit): retry.packets(self.plan,self.holds,self.answers)

    def test_one_shot_and_secondary_projection(self):
        extra,bill,ids=retry.dispatch(self.root,self.plan,"",request=self.fake)
        self.assertEqual(set(self.calls),set(retry.MAPPING))
        self.assertEqual(len(self.calls),24)
        self.assertEqual(bill["reserved_micro"],24*1700)
        self.assertEqual(len(ids),24)
        with self.assertRaises(SystemExit):retry.dispatch(self.root,self.plan,"",request=self.fake)
        self.assertEqual(len(self.calls),24)
        primary={t:dict(sent=False,sha256=extra[a]["sha256"]) for a,t in retry.MAPPING.items()}
        copy=augmented(primary,extra)
        self.assertTrue(all(not row["sent"] for row in primary.values()))
        self.assertTrue(all(copy[t]["ticket"]==t and copy[t]["answer"]=="乙" for t in primary))
        with self.assertRaises(SystemExit):augmented(copy,extra)
        with patch.object(c,"RAW",self.root),patch.object(c,"collect",return_value={"stop":"complete"}) as collect:
            r.run_stage("Q","",self.plan,self.holds,self.answers,self.cost)
            self.assertEqual(collect.call_args.kwargs["limit"],c.LIMIT-24*1700)
            self.assertEqual(collect.call_args.kwargs["prior_ids"],ids)

    def test_cap_and_interruption(self):
        self.cost=c.LIMIT-c.HOLD["DS"]+1
        with self.assertRaises(SystemExit):retry.dispatch(self.root,self.plan,"",request=self.fake)
        self.assertEqual(self.calls,[])
        self.cost=c.LIMIT-c.HOLD["DS"]
        with self.assertRaises(SystemExit):retry.dispatch(self.root,self.plan,"",request=self.fake)
        self.assertEqual(self.calls,["R1-0001"])
        with self.assertRaises(SystemExit):retry.dispatch(self.root,self.plan,"",request=self.fake)
        self.assertEqual(len(self.calls),1)

    def test_inflight_hold_and_lost_response(self):
        def crash(k,p,key):
            self.calls.append(p["ticket"])
            raise RuntimeError("simulated crash")
        with self.assertRaises(RuntimeError):retry.dispatch(self.root,self.plan,"",request=crash)
        with self.assertRaises(SystemExit):retry.dispatch(self.root,self.plan,"",request=self.fake)
        self.assertEqual(self.calls,["R1-0001"])
        held=c.read(self.root.parent/retry.DATA/"DS-holds.jsonl")
        self.assertEqual(held[0]["micro_cny"],140000)

    def test_previous_id(self):
        self.answers["DS","E2-0001"]["response_ids"]=["fake-R1-0001"]
        with self.assertRaises(SystemExit):retry.dispatch(self.root,self.plan,"",request=self.fake)
        self.assertEqual(self.calls,["R1-0001"])

    def test_corrupt_raw_frame(self):
        retry.dispatch(self.root,self.plan,"",request=self.fake)
        with (self.root.parent/retry.DATA/"DS-frames-00.gz").open("ab") as f:f.write(b'x')
        with self.assertRaises(ValueError):retry.audit(self.root,self.plan,self.holds,self.answers,self.cost)
