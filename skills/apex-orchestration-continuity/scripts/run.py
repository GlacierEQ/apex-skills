#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import importlib
import types
import json
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GENESIS_HASH = "0" * 64


def _attach_sibling_memory() -> bool:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[2] / "apex-memory" / "scripts",
        here.parents[1] / "apex-memory" / "scripts",
    ]
    for cand in candidates:
        if (cand / "apex_memory").is_dir() and str(cand) not in sys.path:
            sys.path.insert(0, str(cand))
    try:
        __import__("apex_memory")
        return True
    except ImportError:
        return False


def _connect_ledger(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    # journal-mode negotiation can return SQLITE_BUSY immediately when
    # independent processes open a fresh or legacy database concurrently.
    # Retry only pre-write negotiation; never resubmit an uncertain append.
    deadline = time.monotonic() + 10.0
    try:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise sqlite3.OperationalError("WAL negotiation timed out")
            conn.execute("PRAGMA busy_timeout=250")
            try:
                mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
                if mode.lower() != "wal":
                    mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
                if mode.lower() == "wal":
                    break
            except sqlite3.OperationalError as exc:
                if getattr(exc, "sqlite_errorcode", 0) & 0xff not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                    raise
            time.sleep(min(0.05, max(0.0, deadline - time.monotonic())))
        conn.execute("PRAGMA busy_timeout=5000")
    except BaseException:
        conn.close()
        raise
    conn.execute(
        "CREATE TABLE IF NOT EXISTS receipts ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "event_type TEXT NOT NULL, "
        "actor TEXT NOT NULL, "
        "payload TEXT NOT NULL, "
        "recorded_at TEXT NOT NULL, "
        "parent_hash TEXT NOT NULL, "
        "event_hash TEXT NOT NULL)"
    )
    # Enforce the chain at the database boundary, including writers from
    # older releases that selected the head before acquiring a write lock.
    # Installation is idempotent and does not rewrite existing receipts.
    conn.execute(
        "CREATE TRIGGER IF NOT EXISTS receipts_require_current_parent "
        "BEFORE INSERT ON receipts FOR EACH ROW "
        "WHEN NEW.parent_hash != COALESCE("
        "(SELECT event_hash FROM receipts ORDER BY id DESC LIMIT 1), "
        f"'{GENESIS_HASH}') "
        "BEGIN SELECT RAISE(ABORT, 'stale receipt parent'); END"
    )
    conn.commit()
    return conn


def _compute_hash(parent: str, event_type: str, actor: str, payload: str, recorded_at: str) -> str:
    raw = f"{parent}|{event_type}|{actor}|{payload}|{recorded_at}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def cmd_ledger_append(args: argparse.Namespace) -> int:
    conn = _connect_ledger(Path(args.db))
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT event_hash FROM receipts ORDER BY id DESC LIMIT 1").fetchone()
            parent = row[0] if row else GENESIS_HASH
            ts = datetime.now(timezone.utc).isoformat()
            digest = _compute_hash(parent, args.event_type, args.actor, args.payload, ts)
            conn.execute(
                "INSERT INTO receipts (event_type, actor, payload, recorded_at, parent_hash, event_hash) VALUES (?, ?, ?, ?, ?, ?)",
                (args.event_type, args.actor, args.payload, ts, parent, digest),
            )
    finally:
        conn.close()
    print(json.dumps({"status": "APPENDED", "parent_hash": parent, "event_hash": digest, "recorded_at": ts}, indent=2))
    return 0



def cmd_ledger_project(args: argparse.Namespace) -> int:
    """Atomically append a uniquely keyed terminal projection, or replay its receipt."""
    if not args.projection_key.strip():
        raise ValueError("projection key must not be empty")
    conn = _connect_ledger(Path(args.db))
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS receipt_projections ("
                "projection_key TEXT PRIMARY KEY NOT NULL, "
                "receipt_id INTEGER NOT NULL UNIQUE REFERENCES receipts(id))"
            )
            previous = conn.execute(
                "SELECT p.receipt_id, r.event_type, r.actor, r.payload, "
                "r.recorded_at, r.parent_hash, r.event_hash "
                "FROM receipt_projections p LEFT JOIN receipts r ON r.id=p.receipt_id "
                "WHERE p.projection_key=?", (args.projection_key,)
            ).fetchone()
            if previous is not None:
                _, event_type, actor, payload, ts, parent, digest = previous
                if digest is None or digest != _compute_hash(parent, event_type, actor, payload, ts):
                    raise ValueError("projected receipt missing or corrupt")
                if (event_type, actor, payload) != (args.event_type, args.actor, args.payload):
                    raise ValueError("projection key conflicts with existing receipt")
                status = "REPLAYED"
            else:
                row = conn.execute("SELECT event_hash FROM receipts ORDER BY id DESC LIMIT 1").fetchone()
                parent = row[0] if row else GENESIS_HASH
                ts = datetime.now(timezone.utc).isoformat()
                digest = _compute_hash(parent, args.event_type, args.actor, args.payload, ts)
                inserted = conn.execute(
                    "INSERT INTO receipts (event_type, actor, payload, recorded_at, parent_hash, event_hash) VALUES (?, ?, ?, ?, ?, ?)",
                    (args.event_type, args.actor, args.payload, ts, parent, digest),
                )
                conn.execute("INSERT INTO receipt_projections (projection_key, receipt_id) VALUES (?, ?)",
                             (args.projection_key, inserted.lastrowid))
                status = "APPENDED"
    finally:
        conn.close()
    print(json.dumps({"status": status, "projection_key": args.projection_key,
                      "parent_hash": parent, "event_hash": digest, "recorded_at": ts}, indent=2))
    return 0


def cmd_ledger_verify(args: argparse.Namespace) -> int:
    conn = _connect_ledger(Path(args.db))
    rows = conn.execute("SELECT id, event_type, actor, payload, recorded_at, parent_hash, event_hash FROM receipts ORDER BY id ASC").fetchall()
    conn.close()
    expected_parent = GENESIS_HASH
    broken: list[int] = []
    for rid, etype, actor, payload, ts, parent, digest in rows:
        calc = _compute_hash(expected_parent, etype, actor, payload, ts)
        if parent != expected_parent or digest != calc:
            broken.append(rid)
        expected_parent = digest
    valid = len(broken) == 0
    print(json.dumps({"valid": valid, "count": len(rows), "head_hash": expected_parent, "broken_ids": broken}, indent=2))
    return 0 if valid else 1


def _git_output(repo: Path, git_args: list[str]) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *git_args], capture_output=True, text=True, check=False)
    return proc.stdout.strip()


def cmd_repo_audit(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    repos = [root] if (root / ".git").exists() else sorted(p.parent for p in root.glob("*/.git"))
    entries: list[dict[str, Any]] = []
    for repo in repos:
        branch = _git_output(repo, ["rev-parse", "--abbrev-ref", "HEAD"])
        head = _git_output(repo, ["rev-parse", "--short", "HEAD"])
        porcelain = _git_output(repo, ["status", "--porcelain"])
        dirty = len(porcelain.splitlines()) if porcelain else 0
        entries.append({"repo": repo.name, "path": str(repo), "branch": branch, "head": head, "dirty_files": dirty, "clean": dirty == 0})
    print(json.dumps({"root": str(root), "repos_count": len(entries), "repos": entries}, indent=2))
    return 0


def cmd_memory_bridge(args: argparse.Namespace) -> int:
    if not _attach_sibling_memory():
        print(json.dumps({"error": "apex_memory not found in sibling skill or PYTHONPATH"}))
        return 1
    from apex_memory.substrate.vector_store import VectorStore

    store = VectorStore(db_path=args.db, dimensions=64, use_ane=False)
    try:
        if args.action == "put":
            store.put(args.item_id, args.text, tags=args.tags)
            print(json.dumps({"status": "STORED", "item_id": args.item_id, "db": args.db}, indent=2))
        else:
            hits = store.search_hybrid(args.text, top_k=args.top_k)
            print(json.dumps({"query": args.text, "hits": hits}, indent=2))
    finally:
        store.close()
    return 0


def _local_runtime_module(name: str):
    """Resolve sibling modules per installed directory without changing sys.path."""
    directory = Path(__file__).resolve().parent
    namespace = "_apex_continuity_" + hashlib.sha256(str(directory).encode("utf-8")).hexdigest()
    package = types.ModuleType(namespace)
    package.__path__ = [str(directory)]
    package.__package__ = namespace
    existing = sys.modules.setdefault(namespace, package)
    if getattr(existing, "__path__", None) != [str(directory)]:
        raise ImportError("continuity runtime namespace collision")
    return importlib.import_module(f"{namespace}.{name}")


def cmd_mission_run(args: argparse.Namespace) -> int:
    run = _local_runtime_module("mission_run").run
    try:
        return run(args, _connect_ledger, _compute_hash)
    except sqlite3.Error as exc:
        # A partially committed mission may contain earlier successful results.
        # Do not report a zero advancement count when state is uncertain.
        print(json.dumps({"status": "MISSION_ERROR", "new_advancements": None,
                          "reconciliation_required": True, "error": str(exc)}))
        return 1
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "MISSION_ERROR", "new_advancements": 0, "error": str(exc)}))
        return 1


def cmd_repair_verify(args: argparse.Namespace) -> int:
    verify_and_record = _local_runtime_module("repair_completion").verify_and_record

    return verify_and_record(args, _connect_ledger, _compute_hash)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex-continuity", description="Portable SHA-256 receipt ledger, multi-repo continuity steward, and hybrid memory bridge")
    sub = parser.add_subparsers(dest="command", required=True)

    p_app = sub.add_parser("ledger-append", help="Append a SHA-256 chained event receipt to SQLite WAL ledger")
    p_app.add_argument("--db", required=True)
    p_app.add_argument("--event-type", required=True)
    p_app.add_argument("--actor", default="agent")
    p_app.add_argument("--payload", required=True)
    p_app.set_defaults(func=cmd_ledger_append)

    p_proj = sub.add_parser("ledger-project", help="Atomically append or replay a uniquely keyed receipt")
    p_proj.add_argument("--db", required=True)
    p_proj.add_argument("--projection-key", required=True)
    p_proj.add_argument("--event-type", required=True)
    p_proj.add_argument("--actor", default="agent")
    p_proj.add_argument("--payload", required=True)
    p_proj.set_defaults(func=cmd_ledger_project)

    p_ver = sub.add_parser("ledger-verify", help="Verify cryptographic SHA-256 chain integrity of receipt ledger")
    p_ver.add_argument("--db", required=True)
    p_ver.set_defaults(func=cmd_ledger_verify)

    p_mission = sub.add_parser("mission-run", help="Execute a pinned local plan and verify new advancement independently")
    p_mission.add_argument("--db", required=True)
    p_mission.add_argument("--plan", required=True)
    p_mission.add_argument("--plan-sha256", required=True)
    p_mission.set_defaults(func=cmd_mission_run)

    p_rep = sub.add_parser("repo-audit", help="Audit git branch, HEAD SHA, and cleanliness across one or more repositories")
    p_rep.add_argument("path")
    p_rep.set_defaults(func=cmd_repo_audit)

    p_mem = sub.add_parser("memory", help="Store or hybrid-recall via bundled apex_memory SQLite WAL engine")
    p_mem.add_argument("action", choices=["put", "recall"])
    p_mem.add_argument("--db", required=True)
    p_mem.add_argument("--item-id", default="item-1")
    p_mem.add_argument("--text", required=True)
    p_mem.add_argument("--tags", nargs="*", default=[])
    p_mem.add_argument("--top-k", type=int, default=5)
    p_mem.set_defaults(func=cmd_memory_bridge)
    p = sub.add_parser("repair-verify", help="Verify integration, propagation and behavior; persist unfinished actions")
    for name in ("repo", "repair", "target", "source", "consumer", "regression-json", "probe-json", "db"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--timeout", type=float, default=60)
    p.set_defaults(func=cmd_repair_verify)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except sqlite3.Error as exc:
        if args.command not in ("ledger-append", "ledger-project", "ledger-verify"):
            raise
        # Preserve the legacy diagnostic channel alongside machine-readable recovery.
        print(str(exc), file=sys.stderr)
        print(json.dumps({"status": "LEDGER_ERROR", "reconciliation_required": True,
                          "error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
