#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import json
import os
import re
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache"}
ROUTE_RE = re.compile(r"""@\w+\.(get|post|put|patch|delete|route)\(\s*['"]([^'"]+)['"]""", re.IGNORECASE)
TIER_RE = re.compile(r"\bE[0-4]\b")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
HEDGE_RE = re.compile(r"\b(?:probably|should work|looks good|seems to|likely passes)\b", re.IGNORECASE)


def _iter_python(root: Path) -> list[Path]:
    if root.is_file():
        return [root] if root.suffix == ".py" else []
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            if fname.endswith(".py"):
                files.append(Path(dirpath) / fname)
    return files


def _format_fn_sig(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    params = [a.arg for a in fn.args.args]
    prefix = "async def" if isinstance(fn, ast.AsyncFunctionDef) else "def"
    return f"{prefix} {fn.name}({', '.join(params)})"


def cmd_docgen(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    files = _iter_python(root)
    lines = [f"# Architectural Codex: {root.name}", ""]
    symbol_count = 0
    for fpath in files:
        rel = fpath.name if root.is_file() else str(fpath.relative_to(root))
        tree = ast.parse(fpath.read_text(encoding="utf-8", errors="replace"), filename=str(fpath))
        symbols: list[str] = []
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                symbol_count += 1
                doc = (ast.get_docstring(node) or "").splitlines()[:1]
                suffix = f" — {doc[0]}" if doc else ""
                symbols.append(f"- `class {node.name}` (L{node.lineno}){suffix}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                symbol_count += 1
                doc = (ast.get_docstring(node) or "").splitlines()[:1]
                suffix = f" — {doc[0]}" if doc else ""
                symbols.append(f"- `{_format_fn_sig(node)}` (L{node.lineno}){suffix}")
        if symbols:
            lines.append(f"## `{rel}`")
            lines.extend(symbols)
            lines.append("")
    output = "\n".join(lines)
    if args.out:
        Path(args.out).write_text(output + "\n", encoding="utf-8")
        print(json.dumps({"out": args.out, "files": len(files), "public_symbols": symbol_count}, indent=2))
    else:
        print(output)
    return 0


def cmd_openapi_scan(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    paths: dict[str, dict[str, Any]] = {}
    for fpath in _iter_python(root):
        text = fpath.read_text(encoding="utf-8", errors="replace")
        for match in ROUTE_RE.finditer(text):
            method = match.group(1).lower()
            route = match.group(2)
            http_method = "get" if method == "route" else method
            paths.setdefault(route, {})[http_method] = {
                "summary": f"Discovered in {fpath.name}",
                "responses": {"200": {"description": "OK"}},
            }
    spec = {
        "openapi": "3.1.0",
        "info": {"title": f"{root.name} API", "version": "1.0.0"},
        "paths": paths,
    }
    print(json.dumps(spec, indent=2))
    return 0


def cmd_epistemic_audit(args: argparse.Namespace) -> int:
    fpath = Path(args.file).resolve()
    text = fpath.read_text(encoding="utf-8", errors="replace")
    tiers = {t: 0 for t in ("E0", "E1", "E2", "E3", "E4")}
    for match in TIER_RE.findall(text):
        tiers[match] += 1
    hedges = [
        {"line": idx, "match": m.group(0)}
        for idx, line in enumerate(text.splitlines(), start=1)
        for m in HEDGE_RE.finditer(line)
    ]
    dead_links: list[str] = []
    for target in LINK_RE.findall(text):
        if target.startswith(("http://", "https://", "#", "file://", "mailto:")):
            continue
        resolved = fpath.parent / target.split("#")[0]
        if not resolved.exists():
            dead_links.append(target)
    report = {
        "file": str(fpath),
        "tier_counts": tiers,
        "hedges_count": len(hedges),
        "hedges": hedges[:20],
        "dead_local_links": dead_links,
    }
    print(json.dumps(report, indent=2))
    return 1 if (args.strict and dead_links) else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex-research", description="Portable AST architectural codex generator, OpenAPI scanner, and E0-E4 epistemic auditor")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("docgen", help="Extract public classes, signatures, and docstrings into a Markdown codex")
    p_doc.add_argument("path")
    p_doc.add_argument("--out", default="")
    p_doc.set_defaults(func=cmd_docgen)

    p_api = sub.add_parser("openapi-scan", help="Scan Python web routes into an OpenAPI 3.1 JSON spec")
    p_api.add_argument("path")
    p_api.set_defaults(func=cmd_openapi_scan)

    p_epi = sub.add_parser("epistemic-audit", help="Audit Markdown report for E0-E4 claim tiers, hedges, and dead local links")
    p_epi.add_argument("file")
    p_epi.add_argument("--strict", action="store_true")
    p_epi.set_defaults(func=cmd_epistemic_audit)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
