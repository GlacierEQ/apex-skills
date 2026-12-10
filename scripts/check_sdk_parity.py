#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

SDK_PAIRS: tuple[tuple[str, str, str], ...] = (
    ("apex_runtime", "apex-runtime/src/apex_runtime", "apex-runtime/scripts/apex_runtime"),
    ("apex_memory", "apex-memory-sdk/src/apex_memory", "apex-memory/scripts/apex_memory"),
    ("apex_cloud", "apex-cloud-sdk/src/apex_cloud", "apex-cloud-mesh/scripts/apex_cloud"),
    ("legal_sdk", "apex-legal-sdk/src/legal_sdk", "legal-forensics/scripts/legal_sdk"),
)


def _py_tree_digest(root: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for fname in sorted(filenames):
            if not fname.endswith(".py"):
                continue
            fpath = Path(dirpath) / fname
            rel = fpath.relative_to(root).as_posix()
            h.update(rel.encode("utf-8"))
            h.update(b"\0")
            h.update(fpath.read_bytes())
            h.update(b"\0")
            count += 1
    return h.hexdigest(), count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check or refresh SHA-256 parity between bundled apex-skills engines and sibling standalone SDK repos")
    parser.add_argument("--projects-root", default="", help="Parent directory holding sibling SDK repos (default: parent of apex-skills)")
    parser.add_argument("--sync", action="store_true", help="Copy clean .py trees from sibling SDK repos into apex-skills")
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parents[1]
    projects_root = Path(args.projects_root).resolve() if args.projects_root else repo_root.parent
    skills_root = repo_root / "skills"
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "*.egg-info")

    results: list[dict[str, Any]] = []
    all_match = True
    for name, upstream_rel, bundled_rel in SDK_PAIRS:
        upstream = projects_root / upstream_rel
        bundled = skills_root / bundled_rel
        if not upstream.is_dir():
            results.append({"sdk": name, "status": "UPSTREAM_NOT_PRESENT", "upstream": str(upstream)})
            continue
        if args.sync:
            if bundled.exists():
                shutil.rmtree(bundled)
            shutil.copytree(upstream, bundled, ignore=ignore)
        u_sha, u_cnt = _py_tree_digest(upstream)
        b_sha, b_cnt = _py_tree_digest(bundled)
        match = (u_sha == b_sha)
        if not match:
            all_match = False
        results.append({
            "sdk": name,
            "status": "IN_SYNC" if match else "DRIFT",
            "upstream_files": u_cnt,
            "bundled_files": b_cnt,
            "upstream_sha256": u_sha[:16],
            "bundled_sha256": b_sha[:16],
        })
    print(json.dumps({"all_in_sync": all_match, "sdks": results}, indent=2))
    return 0 if all_match else 1


if __name__ == "__main__":
    raise SystemExit(main())
