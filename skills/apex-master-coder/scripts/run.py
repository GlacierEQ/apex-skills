#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", ".mypy_cache", ".ruff_cache", "dist", "build"}
HARDCODED_PATH_RE = re.compile("(?:" + "/" + "root/" + "|" + "/" + "home/[A-Za-z0-9_.-]+/)")
STUB_RE = re.compile(r"\bunimplemented!\s*\(|\bTODO:\s*implement\b|panic\(\s*\"unimplemented\"\s*\)")

WORKLOAD_MAP: dict[str, dict[str, Any]] = {
    "compute": {
        "primary": ["zig", "c", "rust"],
        "fallback": ["node", "python"],
        "binaries": {"zig": "zig", "c": "gcc", "rust": "rustc", "node": "node", "python": sys.executable},
        "flags": {"zig": "-O ReleaseFast", "c": "-O3 -std=c17 -lm", "rust": "-O"},
        "rationale": "Compiled native SIMD/FPU loops outperform interpreted Python by 10x-260x on symplectic, FFT, and FDTD kernels.",
    },
    "crypto": {
        "primary": ["rust", "go", "zig"],
        "fallback": ["python"],
        "binaries": {"rust": "rustc", "go": "go", "zig": "zig", "python": sys.executable},
        "flags": {"rust": "-O", "go": "go build", "zig": "-O ReleaseFast"},
        "rationale": "Memory-safe native SHA-256/512 and custody-chain verifiers run at wire speed with zero GC pauses.",
    },
    "concurrency": {
        "primary": ["go", "rust"],
        "fallback": ["python"],
        "binaries": {"go": "go", "rust": "rustc", "python": sys.executable},
        "flags": {"go": "go build", "rust": "-O"},
        "rationale": "Go goroutine worker pools and Rust async/rayon saturate CPU cores cleanly for scanning and multi-repo audits.",
    },
    "sandbox": {
        "primary": ["wasm", "node"],
        "fallback": ["python"],
        "binaries": {"wasm": "zig", "node": "node", "python": sys.executable},
        "flags": {"wasm": "zig build-exe -target wasm32-freestanding -fno-entry -rdynamic -O ReleaseSmall"},
        "rationale": "WebAssembly provides a capability-limited, architecture-independent 1.4 KiB binary across OS/CPU boundaries.",
    },
    "web": {
        "primary": ["node"],
        "fallback": ["python"],
        "binaries": {"node": "node", "python": sys.executable},
        "flags": {"node": "node (native TypeScript execution)"},
        "rationale": "Node 24 executes TypeScript natively with WebAssembly and crypto built in, requiring zero node_modules.",
    },
    "formal": {
        "primary": ["lean"],
        "fallback": [],
        "binaries": {"lean": "lean"},
        "flags": {"lean": "lean <proof.lean>"},
        "rationale": "Machine-checked dependent type proofs verify monotonicity and invariants; fail closed if lean is absent.",
    },
    "orchestration": {
        "primary": ["python"],
        "fallback": ["python"],
        "binaries": {"python": sys.executable},
        "flags": {"python": "python3 stdlib + sqlite3 WAL"},
        "rationale": "Pure Python stdlib coordinates polyglot subprocesses, SQLite WAL ledgers, and stdio MCP JSON-RPC everywhere.",
    },
}


def _skills_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _run_sibling_json(skill: str, args: list[str], timeout: int = 90) -> tuple[int, dict[str, Any]]:
    script = _skills_root() / skill / "scripts" / "run.py"
    if not script.is_file():
        return 1, {"error": f"sibling skill script not found: {script}"}
    proc = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, timeout=timeout, check=False)
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        payload = {"raw_stdout": proc.stdout.strip()[:500], "raw_stderr": proc.stderr.strip()[:500]}
    return proc.returncode, payload


def _scan_stubs_and_paths(root: Path) -> list[dict[str, Any]]:
    files = [root] if root.is_file() else []
    if root.is_dir():
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for fname in sorted(filenames):
                fpath = Path(dirpath) / fname
                if fpath.suffix in {".py", ".rs", ".c", ".h", ".go", ".zig", ".ts", ".js", ".lean"}:
                    files.append(fpath)
    findings: list[dict[str, Any]] = []
    for fpath in files:
        if fpath.resolve() == Path(__file__).resolve():
            continue
        try:
            text = fpath.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            if STUB_RE.search(line):
                findings.append({"file": str(fpath), "line": lineno, "kind": "forbidden_stub"})
            if HARDCODED_PATH_RE.search(line):
                findings.append({"file": str(fpath), "line": lineno, "kind": "hardcoded_user_path"})
    return findings


def cmd_recommend(args: argparse.Namespace) -> int:
    spec = WORKLOAD_MAP[args.workload]
    availability: dict[str, bool] = {}
    for floor, binary in spec["binaries"].items():
        availability[floor] = os.path.isabs(binary) or (shutil.which(binary) is not None)
    selected = next((f for f in spec["primary"] if availability.get(f)), None)
    mode = "native_primary"
    if selected is None:
        selected = next((f for f in spec["fallback"] if availability.get(f)), "BLOCKED_TOOLCHAIN_MISSING")
        mode = "portable_fallback" if selected != "BLOCKED_TOOLCHAIN_MISSING" else "blocked"
    report = {
        "workload": args.workload,
        "selected_floor": selected,
        "mode": mode,
        "available_floors": availability,
        "flags": spec["flags"],
        "rationale": spec["rationale"],
    }
    print(json.dumps(report, indent=2))
    return 0 if mode != "blocked" else 1


def cmd_inspect(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    _, toolchains = _run_sibling_json("polyglot-rosetta", ["detect"])
    _, repo_map = _run_sibling_json("apex-architecture-foundry", ["polyglot-map", str(root)])
    _, dep_graph = _run_sibling_json("apex-architecture-foundry", ["dep-graph", str(root)])
    report = {
        "epistemic_tier": "E0",
        "target": str(root),
        "toolchains": toolchains.get("toolchains", {}),
        "polyglot_map": repo_map,
        "dependency_graph": {
            "modules": dep_graph.get("modules", 0),
            "edges": dep_graph.get("edges", 0),
            "circular_dependencies": dep_graph.get("circular_dependencies", []),
        },
    }
    print(json.dumps(report, indent=2))
    return 0


def cmd_gate(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    _, ast_rep = _run_sibling_json("apex-architecture-foundry", ["ast-audit", str(root), "--max-complexity", str(args.max_complexity)])
    _, dep_rep = _run_sibling_json("apex-architecture-foundry", ["dep-graph", str(root)])
    _, sec_rep = _run_sibling_json("apex-cloud-security", ["secret-scan", str(root)])
    _, hard_rep = _run_sibling_json("apex-cloud-security", ["hardening-audit", str(root)])
    stub_hits = _scan_stubs_and_paths(root)

    ast_v = int(ast_rep.get("violations_count", 0))
    cycles = len(dep_rep.get("circular_dependencies", []))
    secrets = int(sec_rep.get("findings_count", 0))
    hardening = int(hard_rep.get("issues_count", 0))
    stubs = len(stub_hits)
    passed = (ast_v == 0 and cycles == 0 and secrets == 0 and hardening == 0 and stubs == 0)

    report = {
        "epistemic_tier": "E0",
        "target": str(root),
        "verdict": "PASS" if passed else "FAIL",
        "gates": {
            "ast_complexity_and_soundness": {"violations": ast_v, "typed_ratio": ast_rep.get("typed_ratio"), "max_complexity": ast_rep.get("max_complexity")},
            "tarjan_scc_cycles": {"cycles_count": cycles, "cycles": dep_rep.get("circular_dependencies", [])},
            "secret_scan": {"engine": sec_rep.get("engine"), "findings_count": secrets},
            "security_hardening": {"issues_count": hardening},
            "stubs_and_hardcoded_paths": {"findings_count": stubs, "findings": stub_hits[:20]},
        },
    }
    print(json.dumps(report, indent=2))
    return 0 if (passed or not args.strict) else 1


def cmd_polyglot_prove(args: argparse.Namespace) -> int:
    rc, bench = _run_sibling_json("polyglot-rosetta", ["benchmark", "--orbit-days", str(args.orbit_days)], timeout=120)
    print(json.dumps(bench, indent=2))
    return rc


def cmd_ship_receipt(args: argparse.Namespace) -> int:
    root = Path(args.target).resolve()
    _, ast_rep = _run_sibling_json("apex-architecture-foundry", ["ast-audit", str(root)])
    _, sec_rep = _run_sibling_json("apex-cloud-security", ["secret-scan", str(root)])
    stubs = _scan_stubs_and_paths(root)
    ok = (ast_rep.get("violations_count", 1) == 0 and sec_rep.get("findings_count", 1) == 0 and len(stubs) == 0)
    if not ok:
        print(json.dumps({"status": "REFUSED_GATE_FAILED", "ast_violations": ast_rep.get("violations_count"), "secrets": sec_rep.get("findings_count"), "stubs": len(stubs)}, indent=2))
        return 1
    payload = json.dumps({"target": str(root), "summary": args.summary, "secret_engine": sec_rep.get("engine"), "typed_ratio": ast_rep.get("typed_ratio")}, sort_keys=True)
    rc1, app = _run_sibling_json("apex-orchestration-continuity", ["ledger-append", "--db", args.db, "--event-type", "MASTER_CODER_SHIP", "--actor", args.actor, "--payload", payload])
    rc2, ver = _run_sibling_json("apex-orchestration-continuity", ["ledger-verify", "--db", args.db])
    print(json.dumps({"status": "SEALED" if (rc1 == 0 and rc2 == 0 and ver.get("valid")) else "ERROR", "receipt": app, "chain": ver}, indent=2))
    return 0 if (rc1 == 0 and rc2 == 0 and ver.get("valid")) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex-master-coder", description="Unified Polyglot + Double-Helix Master Coder CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_rec = sub.add_parser("recommend", help="Select optimal polyglot floor and flags for a workload")
    p_rec.add_argument("--workload", choices=sorted(WORKLOAD_MAP), required=True)
    p_rec.set_defaults(func=cmd_recommend)

    p_ins = sub.add_parser("inspect", help="Inspect host compilers, polyglot repo map, and Tarjan SCC dependency graph")
    p_ins.add_argument("path")
    p_ins.set_defaults(func=cmd_inspect)

    p_gate = sub.add_parser("gate", help="Run unified AST, Tarjan SCC, native Go secret, security hardening, and stub/path gate")
    p_gate.add_argument("path")
    p_gate.add_argument("--max-complexity", type=int, default=15)
    p_gate.add_argument("--strict", action="store_true")
    p_gate.set_defaults(func=cmd_gate)

    p_prv = sub.add_parser("polyglot-prove", help="Execute 7-floor Tower of Babel cross-language parity proof")
    p_prv.add_argument("--orbit-days", type=int, default=30)
    p_prv.set_defaults(func=cmd_polyglot_prove)

    p_shp = sub.add_parser("ship-receipt", help="Run quality gates and seal a SHA-256 SQLite WAL delivery receipt")
    p_shp.add_argument("--db", required=True)
    p_shp.add_argument("--target", required=True)
    p_shp.add_argument("--summary", required=True)
    p_shp.add_argument("--actor", default="apex-master-coder")
    p_shp.set_defaults(func=cmd_ship_receipt)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
