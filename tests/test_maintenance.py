"""No root or live hosts. Synthetic API state for release safety checks."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('maintenance',Path(__file__).resolve().parents[1]/'maintenance.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class API:
    def __init__(self):
        self.row = dict(port=23123,country='DE',targets=['mesh-1','mesh-2'],open=0,
                        blocked=None,revision='first',options=dict(protected=True,maxOpen=0,limitMiB=0))
        self.now = dict(running=False,waiting=[],inputs=[self.row],
                        targets={key:dict(country='DE',fresh=True) for key in self.row['targets']})
        self.actions=[]

    def status(self):
        return copy.deepcopy(self.now)

    def request(self, op, **args):
        self.actions.append(op)
        if op=='ha-intake':
            if self.row['revision']!=args['revision']:
                raise m.Refused('stale')
            self.row['blocked']='paused' if args['paused'] else None
            self.row['revision']=str(len(self.actions))
        elif op=='ha-bind':
            if self.now['inputs'] or args['revision']!='new':
                raise m.Refused('occupied')
            self.now['inputs'].append(self.row)
        return self.status()


class Maintenance(unittest.TestCase):
    def setUp(self):
        self.api=API()
        self.plans=m.snapshot(self.api.status(),m.CURRENT)

    def test_timeout_unpauses_without_cutting(self):
        self.api.row['open']=2
        with self.assertRaisesRegex(m.Refused,'timed out'):
            m.drain(self.api,self.plans,0)
        self.assertEqual(self.api.row['open'],2)
        self.assertIsNone(self.api.row['blocked'])
        self.assertEqual(self.api.actions,['ha-intake','ha-intake'])

    def test_no_drain_on_changed_policy(self):
        self.api.row['targets'].reverse()
        with self.assertRaises(m.Refused):
            m.drain(self.api,self.plans,0)
        self.assertFalse(self.api.actions)

    def test_restore_idempotently(self):
        self.api.now['inputs'].clear()
        for _ in range(2):
            m.recreate(self.api,self.plans)
        self.assertEqual(self.api.actions,['ha-bind'])

    def test_legacy_capacity_guard(self):
        self.api.row['options']['maxOpen']=50
        with self.assertRaises(m.Refused):
            m.snapshot(self.api.status(),m.PREVIOUS)

    def test_block_reset_of_consumed_quota(self):
        self.api.row['options']['limitMiB']=1000
        with self.assertRaises(m.Refused):
            m.snapshot(self.api.status(),m.CURRENT)

    def test_no_restore_to_another_country(self):
        self.api.now['inputs'].clear()
        self.api.now['targets']['mesh-1']['country']='NL'
        with self.assertRaises(m.Refused):
            m.recreate(self.api,self.plans)
        self.assertFalse(self.api.actions)

    def test_no_restore_to_unhealthy_target(self):
        self.api.now['inputs'].clear()
        self.api.now['targets']['mesh-2']['fresh']=False
        with self.assertRaises(m.Refused):
            m.recreate(self.api,self.plans)
        self.assertFalse(self.api.actions)

    def test_journal_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            f=root/'pending.sealed'
            (root/'.vault').write_text(json.dumps({'seal':'ec'*32}))
            with patch.object(m,'ROOT',root),patch.object(m,'PENDING',f),patch.object(m,'managed'):
                m.record(m.PREVIOUS,self.plans)
                self.assertEqual(m.pending()['plans'],self.plans)
                self.assertNotIn(b'mesh-1',f.read_bytes())
                with self.assertRaises(m.Refused):
                    m.record(m.CURRENT,[])
                f.write_bytes(f.read_bytes()[:-1])
                from cryptography.exceptions import InvalidTag
                with self.assertRaises(InvalidTag):
                    m.pending()


if __name__=='__main__':
    unittest.main(verbosity=2)
