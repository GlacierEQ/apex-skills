#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", ".mypy_cache", ".ruff_cache", "dist", "build"}
BRANCH_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.ExceptHandler, ast.Assert, ast.IfExp)
DANGEROUS_CALLS = {"eval", "exec", "breakpoint"}


def _iter_files(root: Path, suffix: str | None = None) -> list[Path]:
    if root.is_file():
        return [root] if (suffix is None or root.suffix == suffix) else []
    results: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if suffix is None or fpath.suffix == suffix:
                results.append(fpath)
    return results


def _cyclomatic_complexity(node: ast.AST) -> int:
    score = 1
    for child in ast.walk(node):
        if isinstance(child, BRANCH_NODES):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(len(child.values) - 1, 0)
        elif isinstance(child, ast.comprehension):
            score += 1 + len(child.ifs)
    return score


def _is_annotated(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    args = list(fn.args.posonlyargs) + list(fn.args.args) + list(fn.args.kwonlyargs)
    if fn.args.vararg is not None:
        args.append(fn.args.vararg)
    if fn.args.kwarg is not None:
        args.append(fn.args.kwarg)
    for arg in args:
        if arg.arg in {"self", "cls"}:
            continue
        if arg.annotation is None:
            return False
    return fn.returns is not None


def _audit_python_file(fpath: Path, max_cc: int) -> dict[str, Any]:
    source = fpath.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(source, filename=str(fpath))
    violations: list[dict[str, Any]] = []
    fn_count = 0
    typed_count = 0
    max_seen = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn_count += 1
            cc = _cyclomatic_complexity(node)
            max_seen = max(max_seen, cc)
            if _is_annotated(node):
                typed_count += 1
            if cc > max_cc:
                violations.append({"file": str(fpath), "line": node.lineno, "kind": "complexity", "symbol": node.name, "value": cc})
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            violations.append({"file": str(fpath), "line": node.lineno, "kind": "bare_except"})
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in DANGEROUS_CALLS:
            violations.append({"file": str(fpath), "line": node.lineno, "kind": "dangerous_call", "symbol": node.func.id})
    return {"file": str(fpath), "functions": fn_count, "typed_functions": typed_count, "max_complexity": max_seen, "violations": violations}


def cmd_ast_audit(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    files = _iter_files(root, ".py")
    reports = [_audit_python_file(f, args.max_complexity) for f in files]
    total_fns = sum(r["functions"] for r in reports)
    typed_fns = sum(r["typed_functions"] for r in reports)
    all_violations = [v for r in reports for v in r["violations"]]
    summary = {
        "target": str(root),
        "files_scanned": len(files),
        "functions": total_fns,
        "typed_ratio": round(typed_fns / total_fns, 4) if total_fns else 1.0,
        "max_complexity": max((r["max_complexity"] for r in reports), default=0),
        "violations_count": len(all_violations),
        "violations": all_violations,
    }
    print(json.dumps(summary, indent=2))
    return 1 if (args.strict and all_violations) else 0


def _tarjan_scc(graph: dict[str, set[str]]) -> list[list[str]]:
    index = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def strongconnect(node: str) -> None:
        nonlocal index
        indices[node] = index
        lowlink[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)
        for nxt in sorted(graph.get(node, set())):
            if nxt not in indices:
                strongconnect(nxt)
                lowlink[node] = min(lowlink[node], lowlink[nxt])
            elif nxt in on_stack:
                lowlink[node] = min(lowlink[node], indices[nxt])
        if lowlink[node] == indices[node]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == node:
                    break
            sccs.append(sorted(comp))

    for n in sorted(graph):
        if n not in indices:
            strongconnect(n)
    return sccs


def _module_name(root: Path, fpath: Path) -> str:
    rel = fpath.relative_to(root).with_suffix("")
    parts = list(rel.parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts) or "__root__"


def _extract_imports(fpath: Path, known: set[str]) -> set[str]:
    tree = ast.parse(fpath.read_text(encoding="utf-8", errors="replace"), filename=str(fpath))
    deps: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                for cand in known:
                    if alias.name == cand or alias.name.startswith(cand + "."):
                        deps.add(cand)
        elif isinstance(node, ast.ImportFrom) and node.module:
            for cand in known:
                if node.module == cand or node.module.startswith(cand + "."):
                    deps.add(cand)
    return deps


def cmd_dep_graph(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    files = _iter_files(root, ".py")
    mod_map = {_module_name(root, f): f for f in files}
    known = set(mod_map)
    graph: dict[str, set[str]] = {m: set() for m in known}
    fan_in: Counter[str] = Counter()
    for mod, fpath in mod_map.items():
        deps = _extract_imports(fpath, known) - {mod}
        graph[mod] = deps
        for d in deps:
            fan_in[d] += 1
    cycles = [c for c in _tarjan_scc(graph) if len(c) > 1]
    report = {
        "target": str(root),
        "modules": len(known),
        "edges": sum(len(v) for v in graph.values()),
        "circular_dependencies": cycles,
        "top_fan_in": fan_in.most_common(10),
        "top_fan_out": sorted(((m, len(v)) for m, v in graph.items()), key=lambda x: (-x[1], x[0]))[:10],
    }
    print(json.dumps(report, indent=2))
    return 1 if (args.fail_on_cycles and cycles) else 0


def cmd_polyglot_map(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    files = _iter_files(root)
    ext_counts: Counter[str] = Counter()
    ext_bytes: dict[str, int] = defaultdict(int)
    tests: list[str] = []
    for fpath in files:
        ext = fpath.suffix.lower() or "<no_ext>"
        ext_counts[ext] += 1
        ext_bytes[ext] += fpath.stat().st_size
        if "test" in fpath.name.lower():
            tests.append(str(fpath.relative_to(root)))
    summary = {
        "target": str(root),
        "total_files": len(files),
        "total_bytes": sum(ext_bytes.values()),
        "test_files_count": len(tests),
        "by_extension": {k: {"files": ext_counts[k], "bytes": ext_bytes[k]} for k, _ in ext_counts.most_common(15)},
    }
    print(json.dumps(summary, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex-architecture", description="Portable AST, Tarjan SCC dependency, and polyglot repo analyzer")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ast = sub.add_parser("ast-audit", help="Audit Python AST complexity, type coverage, bare excepts, and dangerous calls")
    p_ast.add_argument("path", help="File or directory to audit")
    p_ast.add_argument("--max-complexity", type=int, default=15)
    p_ast.add_argument("--strict", action="store_true")
    p_ast.set_defaults(func=cmd_ast_audit)

    p_dep = sub.add_parser("dep-graph", help="Compute internal Python module dependency graph and Tarjan SCC cycles")
    p_dep.add_argument("path", help="Python source directory")
    p_dep.add_argument("--fail-on-cycles", action="store_true")
    p_dep.set_defaults(func=cmd_dep_graph)

    p_map = sub.add_parser("polyglot-map", help="Census repository languages, byte counts, and test surface")
    p_map.add_argument("path", help="Repository directory")
    p_map.set_defaults(func=cmd_polyglot_map)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
