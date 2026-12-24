"""No network. All response and ledger fixtures are generated locally."""
import gzip
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
import collect_e2 as c
import resume_e2 as r
import restore_e2 as restore


class Continuation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = c.read(c.BASE / 'e2-frozen.jsonl')[:3]

    def fake(self, k, packet, _):
        data = dict(id=k+packet['ticket'], model=c.MODEL[k], choices=[dict(
            delta={'content':'甲'}, finish_reason='stop')],
            usage=dict(prompt_tokens=500, completion_tokens=300, cost=0.00005))
        if k=='Q':
            data['provider']='Alibaba'
        buf=b'data: '+c.encode(data)+b'\n\ndata: [DONE]\n'
        v=dict(configuration=k,run_id=c.RUN,ticket=packet['ticket'],sha256=packet['sha256'],
               body_sha256=c.sha(c.payload(k,packet)),http=200,sent=True,raw_sha256=c.sha(buf),
               begin=c.now(),end=c.now())
        c.parse(k,v,buf)
        return v,gzip.compress(buf)

    def checkpoint(self):
        with patch.object(c,'now',return_value=c.START.isoformat()):
            c.collect('DS','',self.plan[:1],self.root,1,c.LIMIT,self.fake)

    def test_window(self):
        for t,ok in [('11:59:59',False),('12:00:00',True),('13:49:59',True),('13:50:00',False)]:
            ts='2026-12-23T'+t+'+08:00'
            for k in c.MODEL:
                self.assertEqual(c.allowed(k,ts),ok)
            with patch.object(c,'now',return_value=ts):
                if ok:r.window()
                else:
                    with self.assertRaises(SystemExit):r.window()

    def test_tariff(self):
        for begin,end,expected in [(c.START,c.START,900),(c.NOON_START,c.NOON_START,900),
                                 (c.NOON_START,c.NOON_END,1800)]:
            self.assertEqual(c.settle('DS',dict(begin=begin.isoformat(),end=end.isoformat(),
                             usage=dict(prompt_tokens=100,completion_tokens=200))),expected)

    def test_no_empty(self):
        with self.assertRaises(SystemExit):r.inspect(self.root,self.plan)

    def test_protected_bindings_and_time(self):
        self.checkpoint()
        with patch.object(c,'RAW',self.root),patch.object(c,'preflight') as pf,patch.object(c,'collect') as calls, \
                patch.object(c,'verify',return_value=self.plan),patch.dict(r.os.environ,{},clear=True):
            for ts in (c.START,c.NOON_START):
                with patch.object(c,'now',return_value=ts.isoformat()):
                    with self.assertRaises(SystemExit):r.run("collect")
            pf.assert_not_called()
            calls.assert_not_called()

    def test_two_models_one_ledger(self):
        self.checkpoint()
        self.assertEqual(r.inspect(self.root,self.plan),(['DS','Q'],1700))
        with patch.object(c,'now',return_value=c.NOON_START.isoformat()):
            for k in c.MODEL:c.collect(k,'',self.plan,self.root,1,c.LIMIT,self.fake)
        remaining,total=r.inspect(self.root,self.plan)
        self.assertEqual(remaining,[])
        self.assertEqual(total,3*1700+3*435)
        self.assertEqual([x['ticket'] for x in c.read(self.root/'DS-holds.jsonl')],[p['ticket'] for p in self.plan])

    def test_missing_archive_and_tampering(self):
        self.checkpoint()
        with (self.root/'DS-frames-00.gz').open('ab') as f:f.write(b'unreferenced')
        with self.assertRaises(ValueError):r.inspect(self.root,self.plan)

    def test_missing_ledger(self):
        self.checkpoint()
        other=self.root/'DS-holds.jsonl'
        other.write_bytes(b'')
        with self.assertRaises(AssertionError):r.inspect(self.root,self.plan)

    def test_incomplete_zip(self):
        with self.assertRaises(SystemExit):restore.unpack([Path('E2-001-of-002.zip')],self.root)

    def test_zip_data_only(self):
        archive=self.root/'original.zip'
        with zipfile.ZipFile(archive,'w') as z:
            for file in ['e2-data/DS-holds.jsonl','e2-data/run.tmp','folder/notes.md',
                         '../unsafe.py','e2-data/.env','e2-data/collect_e2.py']:
                z.writestr(file,b'fixture')
        target=self.root/'test'
        target.mkdir()
        restore.unpack([archive],target)
        self.assertEqual([x.name for x in target.iterdir()],['DS-holds.jsonl'])


class CheckpointGates(unittest.TestCase):
    def test_early_access_denied(self):
        plan=[{'ticket':'fake'}]
        with patch.object(c, 'verify', return_value=plan), patch.object(r, 'inspect', return_value=(['DS','Q'],49334157)), \
             patch.object(c,'now',return_value=c.START.isoformat()),patch.object(c,'preflight') as pf:
            with self.assertRaises(SystemExit):
                r.run('collect',lambda _: self.fail("Credential read too early"))
            pf.assert_not_called()

    def test_install_source_requires_reviewed_commit(self):
        import github_checkpoint as g
        with self.assertRaises(SystemExit):
            g.copy_snapshot('d'*40,Path('.'))

    def test_no_repeated_or_early_access(self):
        from unittest.mock import Mock
        key_source=Mock(return_value={'DS':'mock_d','Q':'mock_q'})
        with patch.object(c,'verify',return_value=[{'ticket':'test'}]), \
             patch.object(r,'inspect',return_value=(['DS','Q'],49334157)), \
             patch.object(c,'now',return_value=c.NOON_START.isoformat()), \
             patch.object(c,'recover',return_value=({}, {}, 49334157)), \
             patch.object(r,'check_handoff'),patch.object(c,'preflight'), \
             patch.object(r,'run_stage') as calls:
            r.run('inspect',key_source)
            key_source.assert_not_called()
            r.run('collect',key_source)
            key_source.assert_called_once_with(['DS','Q'])
            self.assertEqual([m.args[0] for m in calls.call_args_list],['DS','Q'])
            self.assertEqual([m.args[1] for m in calls.call_args_list],['mock_d','mock_q'])

    def test_exact_old_handoff_only(self):
        if not (c.RAW/'DS-holds.jsonl').exists():
            self.skipTest('No real handoff in this workspace')
        plan=c.read(c.BASE/'e2-frozen.jsonl')
        hs,ans,spent=c.recover(c.RAW,plan)
        r.check_handoff(c.RAW,hs,ans)
        self.assertEqual(len(r.UNSETTLED),24)
        with self.assertRaises(SystemExit):
            r.check_handoff(c.RAW,hs,{**ans,('DS','E2-2242'):{'sent':True}})
        with self.assertRaises(SystemExit):
            r.check_handoff(c.RAW,{**hs,('Q','unverified'):{}},ans)
