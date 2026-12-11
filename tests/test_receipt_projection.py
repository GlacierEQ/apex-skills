"""Process-level regression for durable terminal receipt projection."""
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/apex-orchestration-continuity/scripts/run.py"


class ReceiptProjectionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db = Path(self.directory.name) / "ledger.db"

    def cli(self, operation, *args, check=True):
        return subprocess.run(
            [sys.executable, str(SCRIPT), operation, "--db", str(self.db), *args],
            capture_output=True, text=True, timeout=30, check=check,
        )

    def append(self, payload):
        return json.loads(self.cli("ledger-append", "--event-type", "EVAL",
                                   "--actor", "worker", "--payload", payload).stdout)

    def project(self, key, payload, check=True):
        return self.cli("ledger-project", "--projection-key", key,
                        "--event-type", "EVAL", "--actor", "worker",
                        "--payload", payload, check=check)

    def verified_count(self):
        result = json.loads(self.cli("ledger-verify").stdout)
        self.assertTrue(result["valid"])
        return result["count"]

    def test_concurrent_replays_and_ordinary_append(self):
        self.append("legacy")
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: json.loads(
                self.project("dataset:model:case", "42").stdout), range(8)))
        self.assertEqual(sum(r["status"] == "APPENDED" for r in results), 1)
        self.assertEqual(sum(r["status"] == "REPLAYED" for r in results), 7)
        self.assertEqual(len({r["event_hash"] for r in results}), 1)
        with sqlite3.connect(self.db) as conn:
            mapped = conn.execute("SELECT p.projection_key, r.payload, r.event_hash "
                                  "FROM receipt_projections p JOIN receipts r "
                                  "ON r.id=p.receipt_id").fetchall()
        self.assertEqual(mapped, [("dataset:model:case", "42", results[0]["event_hash"])])
        self.assertEqual(self.verified_count(), 2)
        self.append("ordinary")
        self.assertEqual(self.verified_count(), 3)

    def test_conflicting_key_rejected_without_new_receipt(self):
        first = json.loads(self.project("case", "42").stdout)
        conflict = self.project("case", "43", check=False)
        self.assertNotEqual(conflict.returncode, 0)
        self.assertIn("projection key conflicts", conflict.stderr)
        self.assertEqual(self.verified_count(), 1)
        replay = json.loads(self.project("case", "42").stdout)
        self.assertEqual(replay["status"], "REPLAYED")
        self.assertEqual(first["event_hash"], replay["event_hash"])

    def test_mapping_failure_rolls_back_receipt_and_retry_recovers(self):
        self.project("seed", "one")
        with sqlite3.connect(self.db) as conn:
            conn.execute("CREATE TRIGGER fail_mapping BEFORE INSERT ON receipt_projections "
                         "BEGIN SELECT RAISE(ABORT, 'fixture mapping failure'); END")
        failed = self.project("retry", "two", check=False)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("fixture mapping failure", failed.stderr)
        self.assertEqual(self.verified_count(), 1)
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM receipt_projections").fetchone()[0], 1)
            conn.execute("DROP TRIGGER fail_mapping")
        result = json.loads(self.project("retry", "two").stdout)
        self.assertEqual(result["status"], "APPENDED")
        self.assertEqual(self.verified_count(), 2)


if __name__ == "__main__":
    unittest.main()
