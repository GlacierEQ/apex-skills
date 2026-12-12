"""Real local CLI regression: verified absence is an observable state change."""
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


class VerifiedAbsence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.work = self.root / 'work'
        self.work.mkdir()
        self.artifact = self.work / 'artifact'
        self.db = self.root / 'ledger.sqlite'
        self.plan = self.root / 'plan.json'

    def call(self, *args):
        p = subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True, timeout=20)
        self.assertEqual(p.stderr, '')
        return p.returncode, json.loads(p.stdout)

    def configure(self, *, exists=True, check='[ ! -e artifact ]', action='rm -f artifact'):
        if exists:
            self.artifact.write_text('stale synthetic result\n')
        def script(name, body):
            p = self.root / name
            p.write_text('#!/bin/sh\nset -eu\n' + body + '\n')
            p.chmod(0o700)
            return {'path': str(p), 'sha256': sha(p), 'args': []}
        step = {'id': 'evict', 'cwd': str(self.work), 'artifact': 'artifact', 'timeout_seconds': 5,
                'check': script('check.sh', check), 'action': script('action.sh', 'printf "once\\n" >> calls\n' + action)}
        self.plan.write_text(json.dumps({'version': 1, 'mission_id': 'verified-absence', 'steps': [step]}))

    def invoke(self):
        return self.call('mission-run', '--db', self.db, '--plan', self.plan, '--plan-sha256', sha(self.plan))

    def assert_chain(self, expected_count):
        code, result = self.call('ledger-verify', '--db', self.db)
        self.assertEqual(code, 0)
        self.assertTrue(result['valid'])
        self.assertEqual(result['count'], expected_count)

    def assert_once(self):
        self.assertEqual((self.work/'calls').read_text(), 'once\n')

    def test_verified_deletion_replay_and_drift(self):
        self.configure()
        before = sha(self.artifact)
        code, first = self.invoke()
        self.assertFalse(self.artifact.exists())
        self.assert_once()
        self.assert_chain(2)
        print(json.dumps({'case':'delete','first':first}), flush=True)
        self.assertEqual(code, 0)
        self.assertEqual(first['new_advancements'], 1)
        row = first['steps'][0]
        self.assertEqual(row['status'], 'ADVANCED')
        self.assertEqual(row['artifact_before_sha256'], before)
        self.assertIsNone(row['artifact_after_sha256'])
        self.assertIsNone(row['postcheck']['artifact_sha256'])
        code, replay = self.invoke()
        self.assertEqual(code, 1)
        self.assertEqual(replay['steps'][0]['status'], 'REPLAYED')
        self.artifact.write_text('unexpected regenerated result\n')
        code, drift = self.invoke()
        self.assertEqual(code, 1)
        self.assertEqual(drift['steps'][0]['status'], 'DRIFT')
        self.assert_once()
        self.assert_chain(2)
        print(json.dumps({'case':'delete-replay-drift','replay':replay,'drift':drift}),flush=True)

    def test_deletion_recovery_after_failed_result_commit(self):
        self.configure()
        self.assertEqual(self.call('ledger-append','--db',self.db,'--event-type','SEED','--payload','fixture')[0],0)
        with sqlite3.connect(self.db) as c:
            c.execute("CREATE TRIGGER fixture_fail BEFORE INSERT ON receipts WHEN NEW.event_type='MISSION_RESULT' BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
        code, failed = self.invoke()
        self.assertEqual(code, 1)
        self.assertEqual(failed['status'], 'MISSION_ERROR')
        self.assertFalse(self.artifact.exists())
        self.assert_once()
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute('SELECT event_type FROM receipts ORDER BY id').fetchall(), [('SEED',),('MISSION_INTENT',)])
            c.execute('DROP TRIGGER fixture_fail')
        code, recovered = self.invoke()
        print(json.dumps({'case':'recover-delete','failed':failed,'recovered':recovered}),flush=True)
        self.assertEqual(code, 0)
        self.assertEqual(recovered['steps'][0]['status'], 'ADVANCED_AFTER_UNCERTAIN_ACTION')
        self.assertEqual(recovered['new_advancements'], 1)
        self.assertIsNone(recovered['steps'][0]['artifact_after_sha256'])
        self.assert_once()
        self.assert_chain(3)
        self.assertEqual(self.invoke()[1]['steps'][0]['status'], 'REPLAYED')
        self.assert_once()

    def test_unchanged_absence_not_advancement(self):
        self.configure(exists=False, check='[ -f marker ]', action='touch marker')
        code, result = self.invoke()
        print(json.dumps({'case':'unchanged-absence','result':result}),flush=True)
        self.assertEqual(code, 1)
        self.assertEqual(result['steps'][0]['status'], 'NO_ADVANCEMENT')
        self.assertEqual(result['new_advancements'], 0)
        self.assert_once()
        self.assert_chain(2)

    def test_unverified_deletion_not_advancement(self):
        self.configure(check='exit 1')
        code, result = self.invoke()
        print(json.dumps({'case':'unverified-delete','result':result}),flush=True)
        self.assertFalse(self.artifact.exists())
        self.assertEqual(code, 1)
        self.assertEqual(result['steps'][0]['status'], 'NO_ADVANCEMENT')
        self.assertEqual(result['new_advancements'], 0)
        self.assert_once()
        self.assert_chain(2)


if __name__ == '__main__':
    unittest.main()
