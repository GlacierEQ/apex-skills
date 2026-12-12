"""Real CLI controls for self-checking executable and copied executable rejection."""
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / 'skills/apex-orchestration-continuity/scripts/run.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class IndependentExecutable(unittest.TestCase):
    def exercise(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            work = root / 'work'
            work.mkdir()
            (work / 'artifact').write_text('broken\n')
            action = root / 'action.sh'
            action.write_text('#!/bin/sh\nif [ "$1" = check ]; then grep -qx fixed artifact; exit $?; fi\nprintf "ran\\n" >> calls\nprintf "fixed\\n" > artifact\n')
            checker = root / 'checker.sh'
            checker.write_text('#!/bin/sh\ngrep -qx fixed artifact\n' if mode == 'independent' else action.read_text())
            if mode == 'same':
                checker = action
            for executable in (action, checker):
                executable.chmod(0o755)
            def spec(path, arg):
                return {'path': str(path), 'sha256': sha(path), 'args': [arg]}
            plan = root / 'plan.json'
            plan.write_text(json.dumps({'version': 1, 'mission_id': 'independent-check', 'steps': [
                {'id': 'step', 'cwd': str(work), 'artifact': 'artifact', 'timeout_seconds': 5,
                 'check': spec(checker, 'check'), 'action': spec(action, 'action')}
            ]}))
            db = root / 'ledger.sqlite'
            command = [sys.executable, str(CLI), 'mission-run', '--db', str(db), '--plan', str(plan), '--plan-sha256', sha(plan)]
            first = subprocess.run(command, capture_output=True, text=True, timeout=20)
            report = json.loads(first.stdout)
            with sqlite3.connect(db) as conn:
                events = conn.execute('SELECT event_type FROM receipts ORDER BY id').fetchall()
            print(json.dumps({'mode': mode, 'exit': first.returncode, 'status': report['steps'][0]['status'], 'events': events,
                              'action_calls': (work/'calls').read_text() if (work/'calls').exists() else ''}), flush=True)
            if mode == 'independent':
                self.assertEqual(first.returncode, 0)
                self.assertEqual(report['new_advancements'], 1)
                self.assertEqual((work/'calls').read_text(), 'ran\n')
                replay = subprocess.run(command, capture_output=True, text=True, timeout=20)
                self.assertEqual(json.loads(replay.stdout)['steps'][0]['status'], 'REPLAYED')
                self.assertEqual((work/'calls').read_text(), 'ran\n')
            else:
                self.assertEqual(first.returncode, 1)
                self.assertEqual(report['steps'][0]['status'], 'STEP_ERROR')
                self.assertIn('independent executable', report['steps'][0]['error'])
                self.assertEqual(events, [('MISSION_DIAGNOSTIC',)])
                self.assertFalse((work/'calls').exists())
                self.assertEqual((work/'artifact').read_text(), 'broken\n')
            verified = subprocess.run([sys.executable, str(CLI), 'ledger-verify', '--db', str(db)], capture_output=True, text=True, timeout=20)
            self.assertTrue(json.loads(verified.stdout)['valid'])

    def test_same_path(self): self.exercise('same')
    def test_byte_identical_copy(self): self.exercise('copy')
    def test_independent_control(self): self.exercise('independent')


if __name__ == '__main__':
    unittest.main()
