"""Offline only. Qwen continuation must not authorize any other payment."""
import unittest
from unittest.mock import patch
import collect_e2 as c
import resume_e2 as r

class QResume(unittest.TestCase):
    def test_window(self):
        for t,ok in [('14:48:59',False),('14:49:00',True),('16:38:59',True),('16:39:00',False)]:
            ts='2026-12-23T'+t+'+08:00'
            self.assertEqual(c.allowed('Q',ts),ok)
            self.assertFalse(c.allowed('DS',ts))
            with patch.object(c,'now',return_value=ts):
                if ok:
                    r.window()
                else:
                    with self.assertRaises(SystemExit):
                        r.window()

    def test_no_credentials_for_other_checkpoints(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp, patch.object(c,'now',return_value=c.Q_START.isoformat()), \
             patch.object(c,'verify',return_value=[]),patch.object(c,'RAW',Path(tmp)/'e2-data'):
            c.RAW.mkdir()
            (Path(tmp)/'e2-reissues').mkdir()
            for case in [(['DS'],72251953),(['Q'],71726841),(['Q'],65082581),(['Q'],72251953)]:
                with patch.object(r,'inspect',return_value=case), self.assertRaises(SystemExit):
                    r.run('collect',lambda _:self.fail('credential access'))

    def test_reviewed_error_is_immutable(self):
        if not (c.RAW/'Q-answers.jsonl').is_file():
            self.skipTest('No local data')
        h,a,_=c.recover(c.RAW,c.verify())
        r.check_handoff(c.RAW,h,a)
        for t in ('E2-0544','E2-0545','E2-2410','E2-2448'):
            if ('Q',t) not in a:
                continue
            wrong={**a,('Q',t):dict(a['Q',t],error='redacted',micro_cny=1)}
            with self.assertRaises(SystemExit):
                r.check_handoff(c.RAW,h,wrong)
