"""Point-in-time repair verification for an actual local Git checkout and consumer.

Command arguments are supplied by the trusted caller, never loaded from evidence.
This deliberately does not certify remote branch state or external deployments.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sqlite3
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any, Callable

if __package__:
    from .mission_run import append, invoke
else:
    from mission_run import append, invoke


def _run(repo: Path, spec: dict[str, Any], timeout: float) -> dict[str, Any]:
    try:
        result = invoke(spec, repo, timeout)
        status = "timeout" if result["timed_out"] else ("pass" if result["exit"] == 0 else "fail")
        return {**result, "attempted": True, "status": status, "exit_code": result["exit"]}
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        return {"attempted": True, "status": "unavailable", "exit_code": None, "error": str(exc)}


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    argv = ["git", "-C", str(repo), *args]
    try:
        return subprocess.run(argv, capture_output=True, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        # A missing or unavailable Git executable cannot prove integration,
        # but it must not prevent independent regression and consumer probes.
        return subprocess.CompletedProcess(argv, 1, b"", str(exc).encode("utf-8", errors="replace"))


def _revision(repo: Path, ref: str) -> str | None:
    p = _git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    return p.stdout.decode("ascii").strip() if p.returncode == 0 else None


def _checkout(repo: Path, target: str) -> dict[str, Any]:
    head = _revision(repo, "HEAD")
    tip = _revision(repo, target)
    status = _git(repo, "status", "--porcelain", "--untracked-files=all")
    root = _git(repo, "rev-parse", "--show-toplevel")
    exact_root = root.returncode == 0 and Path(root.stdout.decode("utf-8").strip()).resolve() == repo
    clean = status.returncode == 0 and not status.stdout
    return {"head": head, "target": tip, "clean": clean, "exact_root": exact_root,
            "pass": bool(head and tip and head == tip and clean and exact_root),
            "git_error": root.stderr.decode("utf-8", errors="replace").strip() if root.returncode else None}


def _source_digest(repo: Path, commit: str | None, source: str) -> str | None:
    if not commit:
        return None
    p = _git(repo, "show", f"{commit}:{source}")
    return hashlib.sha256(p.stdout).hexdigest() if p.returncode == 0 else None


def _consumer_digest(path: Path) -> str | None:
    try:
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError:
        return None


def _worktree_digest(repo: Path, source: str) -> str | None:
    path = repo / source
    try:
        if path.is_symlink() or not path.resolve().is_relative_to(repo) or not path.is_file():
            return None
        return _consumer_digest(path)
    except OSError:
        return None


def _spec(raw: str) -> dict[str, Any]:
    value = json.loads(raw)
    if not isinstance(value, dict) or not isinstance(value.get("path"), str) or not isinstance(value.get("sha256"), str):
        raise ValueError("expected pinned executable spec with path, sha256, args")
    return value


def _validate(args: argparse.Namespace) -> tuple[dict[str, Any], dict[str, Any]]:
    source = PurePosixPath(args.source)
    if source.is_absolute() or ".." in source.parts or not source.parts:
        raise ValueError("source must be a repository-relative file path")
    if not args.target.startswith(("refs/heads/", "refs/remotes/")):
        raise ValueError("target must be an explicit local or remote-tracking Git ref")
    if not math.isfinite(args.timeout) or not 0 < args.timeout <= 300:
        raise ValueError("timeout must be positive and no greater than 300 seconds")
    if Path(args.db).resolve().is_relative_to(Path(args.repo).resolve()):
        raise ValueError("receipt ledger must be outside the target worktree")
    return _spec(args.regression_json), _spec(args.probe_json)


def inspect_repair(args: argparse.Namespace) -> dict[str, Any]:
    regression, probe = _validate(args)
    repo = Path(args.repo).resolve()
    consumer = Path(args.consumer).resolve()
    before = _checkout(repo, args.target)
    repair = _revision(repo, args.repair)
    tip = before["target"]
    integrated = bool(repair and tip and _git(repo, "merge-base", "--is-ancestor", repair, tip).returncode == 0)
    expected = _source_digest(repo, repair, args.source)
    target_source = _source_digest(repo, tip, args.source)
    source_before = _worktree_digest(repo, args.source)
    consumer_before = _consumer_digest(consumer)
    # Run independent checks even when another gate fails. A failed integration
    # is not a reason to omit useful regression or consumer diagnostics.
    reg = _run(repo, regression, args.timeout)
    between = _checkout(repo, args.target)
    source_between = _worktree_digest(repo, args.source)
    consumer_between = _consumer_digest(consumer)
    op = _run(repo, probe, args.timeout)
    after = _checkout(repo, args.target)
    source_after = _worktree_digest(repo, args.source)
    observed = _consumer_digest(consumer)
    stable_checkout = before["pass"] and between["pass"] and after["pass"] and before["target"] == between["target"] == after["target"]
    matching_source = bool(expected and target_source == expected == source_before == source_between == source_after)
    propagated = bool(target_source and consumer_before == consumer_between == target_source == observed)
    checks = {
        "git_evidence": {"pass": bool(repair and tip), "repair": repair, "target": tip},
        "integration": {"pass": integrated, "ref": args.target},
        "checkout": {"pass": bool(stable_checkout), "before": before, "between": between, "after": after},
        "source": {"pass": matching_source, "path": args.source,
                   "repair_sha256": expected, "target_sha256": target_source,
                   "worktree_before_sha256": source_before, "worktree_between_sha256": source_between,
                   "worktree_after_sha256": source_after},
        "consumer": {"pass": propagated, "path": str(consumer), "sha256": observed,
                     "before_sha256": consumer_before},
        "regression": reg,
        "operational": op,
    }
    next_actions = []
    for ok, action in (
        (bool(repair and tip), "recover_git_evidence"),
        (integrated, "integrate_repair"),
        (stable_checkout, "reconcile_checkout"),
        (matching_source, "reconcile_repair_source"),
        (propagated, "propagate_consumer"),
        (reg["status"] == "pass", "repair_regression"),
        (op["status"] == "pass", "repair_operational_behavior"),
    ):
        if not ok:
            next_actions.append(action)
    return {"schema": "apex.repair-verification/v1", "scope": "local_checkout_and_named_consumer",
            "remote_verified": False, "status": "OPEN" if next_actions else "LOCAL_VERIFIED",
            "repo": str(repo), "checks": checks, "next_actions": next_actions}


def verify_and_record(args: argparse.Namespace, connect: Callable[..., sqlite3.Connection], compute_hash: Callable[..., str]) -> int:
    try:
        report = inspect_repair(args)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        report = {"schema": "apex.repair-verification/v1", "status": "OPEN",
                  "scope": "local_checkout_and_named_consumer", "remote_verified": False,
                  "checks": {}, "next_actions": ["recover_verification_inputs"], "error": str(exc)}
    try:
        conn = connect(Path(args.db))
        try:
            report["receipt"] = {"event_hash": append(conn, compute_hash, "REPAIR_VERIFICATION", report)}
        finally:
            conn.close()
    except (OSError, ValueError, sqlite3.Error) as exc:
        report["status"] = "OPEN"
        report["next_actions"].append("recover_receipt_persistence")
        report["receipt_error"] = str(exc)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "LOCAL_VERIFIED" else 1

