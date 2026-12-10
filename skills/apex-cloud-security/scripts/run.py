#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
SECRET_REGEXES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("private_key", re.compile("-----" + "BEGIN [A-Z ]*PRIVATE KEY" + "-----")),
    ("jwt_token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
)
ASSIGN_SECRET_RE = re.compile(r"""(?i)(?:api_key|secret|token|password|passwd)\s*[:=]\s*['"]([A-Za-z0-9_/+=.-]{24,})['"]""")


def _iter_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            out.append(Path(dirpath) / fname)
    return out


def _shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts = Counter(text)
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def _scan_file_secrets(fpath: Path, entropy_threshold: float) -> list[dict[str, Any]]:
    try:
        raw = fpath.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    findings: list[dict[str, Any]] = []
    for lineno, line in enumerate(raw.splitlines(), start=1):
        for kind, pat in SECRET_REGEXES:
            if pat.search(line):
                findings.append({"file": str(fpath), "line": lineno, "kind": kind})
        for match in ASSIGN_SECRET_RE.finditer(line):
            candidate = match.group(1)
            ent = _shannon_entropy(candidate)
            if ent >= entropy_threshold:
                findings.append({"file": str(fpath), "line": lineno, "kind": "high_entropy_secret", "entropy": round(ent, 3)})
    return findings


def _try_native_go_scan(root: Path) -> dict[str, Any] | None:
    gobin = shutil.which("go")
    src = Path(__file__).resolve().parents[1] / "native" / "go_scanner.go"
    if not gobin or not src.is_file():
        return None
    cache_base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    bin_dir = Path(cache_base) / "apex-skills" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:12]
    out_bin = bin_dir / f"go_scanner_{digest}"
    if not (out_bin.is_file() and os.access(out_bin, os.X_OK)):
        built = subprocess.run([gobin, "build", "-o", str(out_bin), str(src)], capture_output=True, text=True, timeout=60, check=False)
        if built.returncode != 0:
            return None
    proc = subprocess.run([str(out_bin), "scan", str(root)], capture_output=True, text=True, timeout=60, check=False)
    if proc.returncode != 0:
        return None
    return json.loads(proc.stdout)


def cmd_secret_scan(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    if args.engine in {"auto", "go"} and abs(args.entropy - 4.2) < 1e-9:
        native = _try_native_go_scan(root)
        if native is not None:
            print(json.dumps(native, indent=2))
            return 1 if (args.strict and native["findings_count"] > 0) else 0
    files = _iter_files(root)
    findings: list[dict[str, Any]] = []
    for fpath in files:
        if fpath.stat().st_size > 2_000_000:
            continue
        findings.extend(_scan_file_secrets(fpath, args.entropy))
    report = {"engine": "python_fallback", "target": str(root), "files_scanned": len(files), "findings_count": len(findings), "findings": findings}
    print(json.dumps(report, indent=2))
    return 1 if (args.strict and findings) else 0


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return ""


def _check_deserialization(node: ast.Call, cname: str, fpath: Path) -> dict[str, Any] | None:
    if cname not in {"loads", "load"}:
        return None
    if not (isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)):
        return None
    mod = node.func.value.id
    if mod == "pickle":
        return {"file": str(fpath), "line": node.lineno, "kind": "unsafe_pickle"}
    if mod == "yaml" and cname == "load":
        return {"file": str(fpath), "line": node.lineno, "kind": "unsafe_yaml_load"}
    return None


def _check_subprocess_shell(node: ast.Call, cname: str, fpath: Path) -> dict[str, Any] | None:
    if cname not in {"run", "Popen", "call", "check_output", "check_call"}:
        return None
    for kw in node.keywords:
        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
            return {"file": str(fpath), "line": node.lineno, "kind": "subprocess_shell_true"}
    return None


def _check_call_security(node: ast.Call, fpath: Path) -> list[dict[str, Any]]:
    cname = _call_name(node)
    if cname in {"eval", "exec"}:
        return [{"file": str(fpath), "line": node.lineno, "kind": f"dynamic_{cname}"}]
    if cname == "execute" and node.args and isinstance(node.args[0], (ast.JoinedStr, ast.BinOp)):
        return [{"file": str(fpath), "line": node.lineno, "kind": "dynamic_sql_execute"}]
    out: list[dict[str, Any]] = []
    deser = _check_deserialization(node, cname, fpath)
    if deser:
        out.append(deser)
    subp = _check_subprocess_shell(node, cname, fpath)
    if subp:
        out.append(subp)
    return out


def _audit_python_security(fpath: Path) -> list[dict[str, Any]]:
    try:
        tree = ast.parse(fpath.read_text(encoding="utf-8"), filename=str(fpath))
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        return [{"file": str(fpath), "line": 1, "kind": "parse_error", "detail": str(exc)}]
    issues: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            issues.extend(_check_call_security(node, fpath))
    return issues


def _audit_dockerfile(fpath: Path) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
    has_user = any(line.strip().upper().startswith("USER ") and "root" not in line.lower() for line in lines)
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.upper().startswith("FROM ") and ":latest" in stripped.lower():
            issues.append({"file": str(fpath), "line": idx, "kind": "unpinned_latest_base"})
    if not has_user:
        issues.append({"file": str(fpath), "line": 1, "kind": "missing_nonroot_user"})
    return issues


POLYGLOT_HARDENING_RULES: dict[str, tuple[tuple[str, re.Pattern[str]], ...]] = {
    ".c": (
        ("c_unsafe_gets", re.compile(r"\bgets\s*\(")),
        ("c_unsafe_strcpy", re.compile(r"\b(?:strcpy|strcat|sprintf)\s*\(")),
    ),
    ".cpp": (
        ("cpp_unsafe_gets", re.compile(r"\bgets\s*\(")),
        ("cpp_unsafe_strcpy", re.compile(r"\b(?:strcpy|strcat|sprintf)\s*\(")),
    ),
    ".rs": (
        ("rust_unsafe_block", re.compile(r"\bunsafe\s*\{")),
        ("rust_panic_unwrap", re.compile(r"\.unwrap\s*\(\s*\)")),
    ),
    ".go": (
        ("go_shell_exec", re.compile(r"""exec\.Command\s*\(\s*["'](?:sh|bash)["']\s*,\s*["']-c["']""")),
    ),
    ".ts": (
        ("js_dynamic_eval", re.compile(r"\b(?:eval|Function)\s*\(")),
        ("js_unsafe_innerhtml", re.compile(r"\.innerHTML\s*=")),
    ),
    ".js": (
        ("js_dynamic_eval", re.compile(r"\b(?:eval|Function)\s*\(")),
        ("js_unsafe_innerhtml", re.compile(r"\.innerHTML\s*=")),
    ),
    ".mjs": (
        ("js_dynamic_eval", re.compile(r"\b(?:eval|Function)\s*\(")),
        ("js_unsafe_innerhtml", re.compile(r"\.innerHTML\s*=")),
    ),
}


def _audit_polyglot_file(fpath: Path) -> list[dict[str, Any]]:
    rules = POLYGLOT_HARDENING_RULES.get(fpath.suffix.lower())
    if not rules:
        return []
    try:
        raw = fpath.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    issues: list[dict[str, Any]] = []
    for lineno, line in enumerate(raw.splitlines(), start=1):
        for kind, pat in rules:
            if pat.search(line):
                issues.append({"file": str(fpath), "line": lineno, "kind": kind})
    return issues


def cmd_hardening_audit(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    files = _iter_files(root)
    issues: list[dict[str, Any]] = []
    for fpath in files:
        if fpath.suffix == ".py":
            issues.extend(_audit_python_security(fpath))
        elif fpath.name == "Dockerfile" or fpath.name.startswith("Dockerfile."):
            issues.extend(_audit_dockerfile(fpath))
        elif fpath.suffix.lower() in POLYGLOT_HARDENING_RULES:
            issues.extend(_audit_polyglot_file(fpath))
    report = {"target": str(root), "files_scanned": len(files), "issues_count": len(issues), "issues": issues}
    print(json.dumps(report, indent=2))
    return 1 if (args.strict and issues) else 0


def cmd_self_heal_check(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    files = [f for f in _iter_files(root) if f.suffix == ".py"]
    syntax_errors: list[dict[str, Any]] = []
    for fpath in files:
        try:
            ast.parse(fpath.read_text(encoding="utf-8"), filename=str(fpath))
        except SyntaxError as exc:
            syntax_errors.append({"file": str(fpath), "line": exc.lineno, "msg": exc.msg})
    report = {"target": str(root), "python_files": len(files), "syntax_errors": syntax_errors, "healthy": len(syntax_errors) == 0}
    print(json.dumps(report, indent=2))
    return 0 if not syntax_errors else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex-security", description="Portable Shannon-entropy secret scanner, AST security auditor, and self-heal checker")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sec = sub.add_parser("secret-scan", help="Scan files for regex and high-entropy credential leaks (native Go worker pool with Python fallback)")
    p_sec.add_argument("path")
    p_sec.add_argument("--entropy", type=float, default=4.2)
    p_sec.add_argument("--engine", choices=["auto", "go", "python"], default="auto")
    p_sec.add_argument("--strict", action="store_true")
    p_sec.set_defaults(func=cmd_secret_scan)

    p_hard = sub.add_parser("hardening-audit", help="Audit Python AST (SQLi, shell=True, pickle, eval) and Dockerfiles")
    p_hard.add_argument("path")
    p_hard.add_argument("--strict", action="store_true")
    p_hard.set_defaults(func=cmd_hardening_audit)

    p_heal = sub.add_parser("self-heal-check", help="Verify AST syntax integrity across all Python files")
    p_heal.add_argument("path")
    p_heal.set_defaults(func=cmd_self_heal_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
