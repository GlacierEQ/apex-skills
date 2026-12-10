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
    def test_migrated_ledger_rejects_stale_legacy_writer(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "ledger.db"
            def append(payload):
                return subprocess.run([sys.executable, str(SCRIPT), "ledger-append",
                    "--db", str(db), "--event-type", "EVAL", "--actor", "worker",
                    "--payload", payload], check=True, capture_output=True, text=True,
                    timeout=30)
            # Build a populated pre-upgrade database with the old schema.
            seed_time = "2026-12-09T00:00:00+00:00"
            genesis = "0" * 64
            seed_hash = hashlib.sha256(
                f"{genesis}|EVAL|legacy|seed|{seed_time}".encode()
            ).hexdigest()
            with sqlite3.connect(db) as old_db:
                old_db.execute(
                    "CREATE TABLE receipts (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "event_type TEXT NOT NULL, actor TEXT NOT NULL, payload TEXT NOT NULL, "
                    "recorded_at TEXT NOT NULL, parent_hash TEXT NOT NULL, event_hash TEXT NOT NULL)"
                )
                old_db.execute(
                    "INSERT INTO receipts (event_type, actor, payload, recorded_at, "
                    "parent_hash, event_hash) VALUES (?, ?, ?, ?, ?, ?)",
                    ("EVAL", "legacy", "seed", seed_time, genesis, seed_hash),
                )
                self.assertEqual(old_db.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger'"
                ).fetchone()[0], 0)
            # The former CLI selected the head outside the INSERT transaction.
            # Keep its real SQL ordering, and deterministically interleave a
            # current CLI writer between the read and the attempted insertion.
            with sqlite3.connect(db) as legacy:
                stale = legacy.execute(
                    "SELECT event_hash FROM receipts ORDER BY id DESC LIMIT 1"
                ).fetchone()[0]
                append("current")
                timestamp = "2026-12-10T00:00:00+00:00"
                digest = hashlib.sha256(
                    f"{stale}|EVAL|legacy|stale|{timestamp}".encode()
                ).hexdigest()
                with self.assertRaises(sqlite3.IntegrityError):
                    legacy.execute(
                        "INSERT INTO receipts (event_type, actor, payload, recorded_at, "
                        "parent_hash, event_hash) VALUES (?, ?, ?, ?, ?, ?)",
                        ("EVAL", "legacy", "stale", timestamp, stale, digest),
                    )
            append("after-rejection")
            checked = subprocess.run([sys.executable, str(SCRIPT), "ledger-verify",
                "--db", str(db)], check=True, capture_output=True, text=True, timeout=30)
            self.assertEqual(json.loads(checked.stdout)["count"], 3)
            self.assertTrue(json.loads(checked.stdout)["valid"])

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
