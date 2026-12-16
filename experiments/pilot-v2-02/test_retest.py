from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from collections import Counter
import contextlib,io,unittest
import analyze,design,retest as p

def simulated(key,job):
    idx,body=job
    return dict(id=idx,status=200,served=p.MODEL,raw='A',finish='stop',response_hash=idx,
                payload_sha256=p.digest(p.encode(body).encode()),peak_micro_cny=10,
                input=1,output=1,cached=0,reasoning=0,elapsed_ms=1)

class Retest(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(design.build(),p.rows(p.ITEMS))
        for i in range(4):
            self.assertEqual(Counter(k[4:] for k,_ in p.schedule()[i::4]),{c:8 for c in p.CONFIGS})
        self.assertEqual(sum(p.reserve(b) for _,b in p.schedule()),3538944)
        for q in design.build():
            self.assertTrue(q['prompt'].splitlines()[1].startswith(q['sure'])==(q['first']=='sure'))
    def test_run(self):
        with TemporaryDirectory() as tmp,patch.object(p,'request_one',side_effect=simulated) as m,contextlib.redirect_stdout(io.StringIO()):
            p.collect('dummy',Path(tmp))
            results=analyze.analyze(Path(tmp))
            self.assertEqual(sum(x['validity']=='valid' for x in results),64)
            with self.assertRaises(SystemExit):p.collect('dummy',Path(tmp))
            self.assertEqual(m.call_count,128)
    def test_cap(self):
        with TemporaryDirectory() as tmp,patch.object(p,'request_one') as m,patch.object(p,'CAP',1):
            with self.assertRaises(SystemExit):p.collect('dummy',Path(tmp))
            m.assert_not_called()
