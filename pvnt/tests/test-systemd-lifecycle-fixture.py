#!/usr/bin/env python3
"""Unprivileged unit tests for the boot precondition of the CI systemd fixture.

Runs without root or systemd: the fixture is imported by path and systemctl is faked.
"""
import contextlib
import importlib.util
import io
import json
import subprocess
import unittest
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent.parent / 'ci' / 'test-systemd-lifecycle.py'
spec = importlib.util.spec_from_file_location('lifecycle_fixture', FIXTURE)
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


class Probe:
    """Fake systemctl. is-system-running answers with `states` in order; the last one repeats."""

    def __init__(self, *states, stderr=''):
        self.states = list(states)
        self.stderr = stderr
        self.calls = []

    def __call__(self, *args, check=True):
        self.calls.append(args)
        if args == ('is-system-running',):
            text = self.states.pop(0) if len(self.states) > 1 else self.states[0]
        elif args == ('--failed', '--no-legend', '--plain'):
            text = 'bad.service loaded failed failed A failing unit'
        elif args == ('list-jobs', '--no-legend', '--plain'):
            text = '42 slow.service start running'
        else:
            raise AssertionError(f'unexpected systemctl call: {args}')
        return subprocess.CompletedProcess(args, 1, text + '\n', self.stderr)

    def polls(self):
        return self.calls.count(('is-system-running',))


class Clock:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class BootPrecondition(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.output = io.StringIO()

    def wait(self, probe, budget=10):
        with contextlib.redirect_stdout(self.output):
            return fixture.await_operational_systemd(
                probe, budget=budget, clock=self.clock.time, pause=self.clock.sleep)

    def test_settled_runner_is_accepted_without_waiting(self):
        for state in ('running', 'degraded'):
            with self.subTest(state=state):
                probe = Probe(state)
                self.assertEqual(self.wait(probe), (state, 0.0))
                self.assertEqual(probe.polls(), 1)
                self.assertEqual(self.clock.sleeps, [])

    def test_boot_in_progress_is_waited_for(self):
        probe = Probe('starting', 'starting', 'starting', 'degraded')
        self.assertEqual(self.wait(probe), ('degraded', 3.0))
        self.assertEqual(probe.polls(), 4)
        self.assertEqual(self.clock.sleeps, [1.0, 1.0, 1.0])

    def test_wait_never_exceeds_its_budget(self):
        probe = Probe('starting')
        with self.assertRaises(RuntimeError) as raised:
            self.wait(probe, budget=5)
        self.assertIn('starting', str(raised.exception))
        self.assertIn('slow.service', str(raised.exception))
        self.assertLessEqual(sum(self.clock.sleeps), 5)
        self.assertEqual(probe.polls(), 6)

    def test_non_boot_state_fails_without_waiting(self):
        for state in ('maintenance', 'offline', 'unknown', ''):
            with self.subTest(state=state):
                probe = Probe(state)
                with self.assertRaises(RuntimeError) as raised:
                    self.wait(probe)
                self.assertIn('systemd not operational', str(raised.exception))
                self.assertIn('bad.service', str(raised.exception))
                self.assertEqual(probe.polls(), 1)
                self.assertEqual(self.clock.sleeps, [])

    def test_manager_error_text_is_reported(self):
        probe = Probe('', stderr='System has not been booted with systemd as init system (PID 1).')
        with self.assertRaises(RuntimeError) as raised:
            self.wait(probe)
        self.assertIn('System has not been booted', str(raised.exception))

    def test_failure_is_printed_for_the_evidence_artifact(self):
        for state, reported in (('', None), ('maintenance', 'maintenance')):
            with self.subTest(state=state):
                self.output.seek(0)
                self.output.truncate()
                with self.assertRaises(RuntimeError):
                    self.wait(Probe(state))
                report = json.loads(self.output.getvalue())
                self.assertEqual(report['state'], reported)
                self.assertEqual(report['failed_units'], ['bad.service loaded failed failed A failing unit'])
                self.assertEqual(report['queued_jobs'], ['42 slow.service start running'])

    def test_success_is_silent(self):
        self.wait(Probe('starting', 'running'))
        self.assertEqual(self.output.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
