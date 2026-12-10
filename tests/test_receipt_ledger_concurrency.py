"""Process-level receipt ledger regression; no third-party dependencies."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/apex-orchestration-continuity/scripts/run.py"


class ConcurrentReceiptLedgerTests(unittest.TestCase):
    def test_concurrent_writers_preserve_chain(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "ledger.db"
            def command(payload):
                return [sys.executable, str(SCRIPT), "ledger-append", "--db", str(db),
                        "--event-type", "EVAL", "--actor", "worker", "--payload", payload]

            subprocess.run(command("seed"), check=True, capture_output=True, timeout=30)
            processes = []
            try:
                for i in range(24):
                    processes.append(subprocess.Popen(command(str(i)), stdout=subprocess.PIPE,
                                                      stderr=subprocess.PIPE, text=True))
                receipts = []
                for proc in processes:
                    stdout, stderr = proc.communicate(timeout=30)
                    self.assertEqual(proc.returncode, 0, stderr)
                    receipts.append(json.loads(stdout)["event_hash"])
            finally:
                for proc in processes:
                    if proc.poll() is None:
                        proc.kill()
                    proc.communicate()
            self.assertEqual(len(set(receipts)), 24)
            subprocess.run(command("restart"), check=True, capture_output=True, timeout=30)
            with sqlite3.connect(db) as conn:
                rows = conn.execute(
                    "SELECT event_type, actor, payload, recorded_at, parent_hash, event_hash "
                    "FROM receipts ORDER BY id"
                ).fetchall()
            self.assertEqual(len(rows), 26)
            self.assertEqual({row[2] for row in rows}, {"seed", "restart", *map(str, range(24))})
            self.assertEqual(set(receipts), {row[5] for row in rows[1:-1]})
            parent = "0" * 64
            broken = []
            for i, (event, actor, payload, stamp, recorded_parent, digest) in enumerate(rows):
                expected = hashlib.sha256(
                    f"{parent}|{event}|{actor}|{payload}|{stamp}".encode()
                ).hexdigest()
                if recorded_parent != parent or digest != expected:
                    broken.append(i + 1)
                parent = digest
            result = subprocess.run([sys.executable, str(SCRIPT), "ledger-verify", "--db", str(db)],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(broken, [], f"Independent chain failures; CLI={result.stdout}")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(json.loads(result.stdout)["valid"])


if __name__ == "__main__":
    unittest.main()
