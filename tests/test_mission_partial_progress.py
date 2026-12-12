"""Regression: malformed step pins must not hide independent durable progress."""
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'skills/apex-orchestration-continuity/scripts/run.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class PartialProgress(unittest.TestCase):
    def scenario(self, invalid_position, invalid_value):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            action = root / 'action.sh'
            action.write_text('#!/bin/sh\nprintf "ran\\n" >> count\nprintf "fixed\\n" > artifact.txt\n')
            check = root / 'check.sh'
            check.write_text('#!/bin/sh\ngrep -qx fixed artifact.txt\n')
            for executable in (action, check):
                executable.chmod(0o755)
            steps = []
            for i in range(2):
                work = root / f'work-{i}'
                work.mkdir()
                (work / 'artifact.txt').write_text('broken\n')
                spec = lambda p: {'path': str(p), 'sha256': sha(p), 'args': []}
                steps.append({'id': f'step-{i}', 'cwd': str(work), 'artifact': 'artifact.txt',
                              'check': spec(check), 'action': spec(action), 'timeout_seconds': 5})
            steps[invalid_position]['check']['sha256'] = invalid_value
            plan = root / 'plan.json'
            plan.write_text(json.dumps({'version': 1, 'mission_id': 'partial-test', 'steps': steps}))
            db = root / 'ledger.sqlite'
            command = [sys.executable, str(CLI), 'mission-run', '--db', str(db), '--plan', str(plan),
                       '--plan-sha256', sha(plan)]
            valid = 1 - invalid_position
            first = subprocess.run(command, capture_output=True, text=True, timeout=15)
            report = json.loads(first.stdout)
            with sqlite3.connect(db) as conn:
                rows = conn.execute("SELECT event_type,payload FROM receipts ORDER BY id").fetchall()
            states = [(event, json.loads(payload).get('step_id'), json.loads(payload).get('status'))
                      for event, payload in rows]
            print(json.dumps({'invalid_position': invalid_position, 'invalid_value': invalid_value,
                              'first_exit': first.returncode, 'report': report, 'receipt_states': states}), flush=True)
            self.assertEqual(report['new_advancements'], 1, (report, states))
            self.assertEqual(first.returncode, 0)
            self.assertEqual(report['steps'][invalid_position]['status'], 'STEP_ERROR')
            self.assertEqual(report['steps'][valid]['status'], 'ADVANCED')
            self.assertIn(('MISSION_RESULT', f'step-{valid}', 'ADVANCED'), states)
            self.assertNotIn(('MISSION_INTENT', f'step-{invalid_position}', None), states)
            self.assertFalse((root / f'work-{invalid_position}' / 'count').exists())
            self.assertEqual((root / f'work-{valid}' / 'count').read_text(), 'ran\n')
            again = subprocess.run(command, capture_output=True, text=True, timeout=15)
            replay = json.loads(again.stdout)
            self.assertEqual(replay['new_advancements'], 0)
            self.assertEqual(replay['steps'][valid]['status'], 'REPLAYED')
            self.assertEqual((root / f'work-{valid}' / 'count').read_text(), 'ran\n')
            verify = subprocess.run([sys.executable, str(CLI), 'ledger-verify', '--db', str(db)],
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(verify.returncode, 0)
            self.assertTrue(json.loads(verify.stdout)['valid'])
            print(json.dumps({'replay': replay, 'chain': json.loads(verify.stdout)}), flush=True)

    def test_null_pin_after_valid_step(self):
        self.scenario(1, None)

    def test_null_pin_before_valid_step(self):
        self.scenario(0, None)

    def test_wrong_string_pin_control(self):
        self.scenario(1, '0' * 64)

    def test_numeric_pin_before_valid_step(self):
        self.scenario(0, 123)


if __name__ == '__main__':
    unittest.main()
