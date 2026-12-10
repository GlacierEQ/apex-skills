from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import sys
from typing import Any

SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile("-----" + "BEGIN [A-Z ]*PRIVATE KEY" + "-----"),
]

HARDCODED_PATH_PATTERN = re.compile("(?:" + "/" + "root/" + "|" + "/" + "home/[A-Za-z0-9_.-]+/)")
SLOP_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("double_prefix_redaction", re.compile(r"CASE-CASE-REDACTED")),
    ("broken_workspace_root", re.compile(r"""["']/workspace/""")),
    ("rust_unimplemented_stub", re.compile(r"\bunimplemented!\s*\(")),
    ("go_unimplemented_stub", re.compile(r"""panic\(\s*["']unimplemented["']\s*\)""")),
    ("todo_implement_stub", re.compile(r"\bTODO:\s*implement\b")),
)
PUBLIC_OPSEC_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_docket_1fdv", re.compile(r"\b1FDV-23-0001009\b")),
    ("private_cvb_citation", re.compile(r"\bE129588[34]\b")),
    ("private_portfolio_slug", re.compile(r"\b(?:casey_barton_suite|cherry_chan_portfolio)\b")),
)
SLOP_SCANNER_EXEMPT = {
    "apex-master-coder/scripts/run.py",
    "apex-cloud-security/scripts/run.py",
}
REQUIRED_TEST_METHODS = (
    "test_validate_passes_on_repo",
    "test_validate_blocks_truncation_and_hardcoded_paths",
    "test_sync_readonly_and_drift_detection",
    "test_cleanroom_portable_transfer_all_executables",
    "test_adversarial_master_coder_gate_catches_all_defects",
    "test_sqlite_receipt_ledger_detects_tampering",
    "test_zero_compiler_python_only_fallback",
    "test_install_shims_and_doctor_e2e",
    "test_validate_blocks_dumbing_down_scripts_native_and_tests",
)
BRANCH_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.ExceptHandler, ast.Assert, ast.IfExp)
NATIVE_TEXT_EXTS = (".c", ".h", ".rs", ".go", ".zig", ".ts", ".js", ".mjs", ".wat", ".lean", ".sql")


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


def _check_text_hygiene(label: str, raw: str, errors: list[str], check_slop: bool = True) -> None:
    for pat in SECRET_PATTERNS:
        if pat.search(raw):
            errors.append(f"{label}: potential secret matched {pat.pattern}")
    if HARDCODED_PATH_PATTERN.search(raw):
        errors.append(f"{label}: contains hardcoded user-home path")
    for opsec_name, pat in PUBLIC_OPSEC_PATTERNS:
        if pat.search(raw):
            errors.append(f"{label}: private litigation identifier leaked ('{opsec_name}')")
    if check_slop and label not in SLOP_SCANNER_EXEMPT:
        for slop_name, pat in SLOP_PATTERNS:
            if pat.search(raw):
                errors.append(f"{label}: forbidden anti-quality pattern '{slop_name}'")


def _check_router_ast_habits(label: str, tree: ast.AST, errors: list[str]) -> None:
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            cc = _cyclomatic_complexity(node)
            if cc > 15:
                errors.append(f"{label}: function '{node.name}' complexity {cc} exceeds limit 15")
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            errors.append(f"{label}: bare except clause at line {node.lineno}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec", "breakpoint"}:
            errors.append(f"{label}: forbidden call '{node.func.id}' at line {node.lineno}")


def _validate_scripts(name: str, sdir: str, base_entry: dict[str, Any], errors: list[str]) -> None:
    scripts_dir = os.path.join(sdir, "scripts")
    found_py: dict[str, int] = {}
    if os.path.isdir(scripts_dir):
        for sroot, sdirs, sfiles in os.walk(scripts_dir):
            sdirs[:] = sorted(d for d in sdirs if d != "__pycache__")
            for sf in sorted(sfiles):
                if not sf.endswith(".py"):
                    continue
                sp = os.path.join(sroot, sf)
                srel = os.path.relpath(sp, sdir).replace(os.sep, "/")
                label = f"{name}/{srel}"
                sraw = open(sp, "r", encoding="utf-8").read()
                found_py[srel] = len(sraw.splitlines())
                try:
                    tree = ast.parse(sraw, filename=sp)
                    if srel == "scripts/run.py":
                        _check_router_ast_habits(label, tree, errors)
                except SyntaxError as exc:
                    errors.append(f"{label}: syntax error L{exc.lineno}: {exc.msg}")
                _check_text_hygiene(label, sraw, errors, check_slop=True)
    for req_rel, min_lines in base_entry.get("scripts", {}).items():
        floor = max(1, int(min_lines * 0.85))
        if req_rel not in found_py:
            errors.append(f"{name}/{req_rel}: missing required script (baseline regression)")
        elif found_py[req_rel] < floor:
            errors.append(f"{name}/{req_rel}: script line count regression ({found_py[req_rel]} < {floor})")


def _validate_native(name: str, sdir: str, base_entry: dict[str, Any], errors: list[str]) -> None:
    native_dir = os.path.join(sdir, "native")
    found_sizes: dict[str, int] = {}
    found_wasm_sha: dict[str, str] = {}
    if os.path.isdir(native_dir):
        for nroot, ndirs, nfiles in os.walk(native_dir):
            ndirs[:] = sorted(ndirs)
            for nf in sorted(nfiles):
                np = os.path.join(nroot, nf)
                nrel = os.path.relpath(np, sdir).replace(os.sep, "/")
                label = f"{name}/{nrel}"
                if nf.endswith(NATIVE_TEXT_EXTS):
                    nraw = open(np, "r", encoding="utf-8").read()
                    found_sizes[nrel] = len(nraw.splitlines())
                    _check_text_hygiene(label, nraw, errors, check_slop=True)
                elif nf.endswith(".wasm"):
                    raw_bytes = open(np, "rb").read()
                    found_sizes[nrel] = len(raw_bytes)
                    found_wasm_sha[nrel] = hashlib.sha256(raw_bytes).hexdigest()
    for req_rel, min_val in base_entry.get("native", {}).items():
        if req_rel not in found_sizes:
            errors.append(f"{name}/{req_rel}: missing required native artifact (baseline regression)")
        elif found_sizes[req_rel] < min_val:
            errors.append(f"{name}/{req_rel}: native artifact size regression ({found_sizes[req_rel]} < {min_val})")
    for req_rel, expected_sha in base_entry.get("wasm_sha256", {}).items():
        observed = found_wasm_sha.get(req_rel)
        if observed != expected_sha:
            errors.append(f"{name}/{req_rel}: wasm SHA-256 mismatch ({observed} != {expected_sha})")


def _validate_tests_ratchet(root: str, baseline_root: dict[str, Any], errors: list[str]) -> None:
    smoke = os.path.join(root, "tests", "test_smoke.py")
    if not os.path.isfile(smoke):
        return
    raw = open(smoke, "r", encoding="utf-8").read()
    tree = ast.parse(raw, filename=smoke)
    test_names = {
        n.name for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
    }
    min_tests = int(baseline_root.get("min_smoke_tests", 0))
    if min_tests and len(test_names) < min_tests:
        errors.append(f"tests/test_smoke.py: test count regression ({len(test_names)} < {min_tests})")
    for req_test in baseline_root.get("required_tests", []):
        if req_test not in test_names:
            errors.append(f"tests/test_smoke.py: missing required regression test '{req_test}'")


def _validate_frontmatter(name: str, raw: str, errors: list[str]) -> bool:
    fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", raw, re.S)
    if not fm:
        errors.append(f"{name}: missing YAML frontmatter")
        return False
    fm_body = fm.group(1)
    m_name = re.search(r"^name:\s*(.+)$", fm_body, re.M)
    m_desc = re.search(r"^description:\s*(.+)$", fm_body, re.M)
    if not m_name or m_name.group(1).strip().strip('"') != name:
        errors.append(f"{name}: frontmatter name mismatch")
    if not m_desc or not m_desc.group(1).strip():
        errors.append(f"{name}: missing frontmatter description")
    return True


def _validate_references(name: str, sdir: str, base_entry: dict[str, Any], errors: list[str]) -> None:
    for rf, rspec in base_entry.get("references", {}).items():
        rp = os.path.join(sdir, "references", rf)
        if not os.path.isfile(rp):
            errors.append(f"{name}: missing reference {rf}")
            continue
        rraw = open(rp, "r", encoding="utf-8").read()
        rlines = len(rraw.splitlines())
        if rlines < rspec.get("min_lines", 0):
            errors.append(f"{name}/references/{rf}: line count regression ({rlines} < {rspec['min_lines']})")
        for rsec in rspec.get("required_sections", []):
            if rsec not in rraw:
                errors.append(f"{name}/references/{rf}: missing required section '{rsec}'")
        _check_text_hygiene(f"{name}/references/{rf}", rraw, errors, check_slop=True)
        if re.search(r"Mode:\s*`?read_only`?", rraw):
            errors.append(f"{name}/references/{rf}: contains stale read_only handcuff")


def _validate_skill_dir(name: str, sdir: str, base_entry: dict[str, Any], errors: list[str]) -> None:
    if os.path.islink(sdir):
        errors.append(f"{name}: skill directory must not be a symlink")
        return
    skill_md = os.path.join(sdir, "SKILL.md")
    if not os.path.isfile(skill_md):
        errors.append(f"{name}: missing SKILL.md")
        return
    raw = open(skill_md, "r", encoding="utf-8").read()
    if len(raw.encode("utf-8")) > 20000:
        errors.append(f"{name}: exceeds 20000 bytes ({len(raw.encode('utf-8'))})")
    if not _validate_frontmatter(name, raw, errors):
        return
    _check_text_hygiene(name, raw, errors, check_slop=False)
    for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", raw):
        target = m.group(1)
        if not target.startswith(("http://", "https://", "#")) and not os.path.exists(os.path.join(sdir, target.split("#")[0])):
            errors.append(f"{name}: broken relative link {target}")
    if base_entry:
        nlines = len(raw.splitlines())
        if nlines < base_entry.get("min_lines", 0):
            errors.append(f"{name}: line count regression ({nlines} < {base_entry['min_lines']})")
        for sec in base_entry.get("required_sections", []):
            if sec not in raw:
                errors.append(f"{name}: missing required section '{sec}'")
        _validate_references(name, sdir, base_entry, errors)
    _validate_scripts(name, sdir, base_entry, errors)
    _validate_native(name, sdir, base_entry, errors)


def validate_repo(root: str) -> int:
    skills_dir = os.path.join(root, "skills")
    if not os.path.isdir(skills_dir):
        print("FAIL: missing skills/ directory")
        return 1
    baseline_path = os.path.join(root, "scripts", "baseline.json")
    baseline_root: dict[str, Any] = {}
    if os.path.isfile(baseline_path):
        with open(baseline_path, "r", encoding="utf-8") as f:
            baseline_root = json.load(f)
    baseline = baseline_root.get("skills", {})
    skills = sorted(d for d in os.listdir(skills_dir) if os.path.isdir(os.path.join(skills_dir, d)))
    if not skills:
        print("FAIL: no skill directories found")
        return 1
    errors: list[str] = []
    for req_skill in sorted(baseline):
        if req_skill not in skills:
            errors.append(f"{req_skill}: missing from skills/ (baseline regression)")
    for name in skills:
        _validate_skill_dir(name, os.path.join(skills_dir, name), baseline.get(name, {}), errors)
    _validate_tests_ratchet(root, baseline_root, errors)
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1
    print(f"PASS: {len(skills)} skills validated, 0 errors")
    return 0


def _collect_skill_baseline(sdir: str) -> dict[str, Any]:
    raw = open(os.path.join(sdir, "SKILL.md"), "r", encoding="utf-8").read()
    req_secs = [s for s in ("## The Prime Directive", "## When to Use", "## The Protocol", "## Cognitive Traps", "## Guardrails", "## Connections") if s in raw]
    refs: dict[str, Any] = {}
    ref_dir = os.path.join(sdir, "references")
    if os.path.isdir(ref_dir):
        for rf in sorted(os.listdir(ref_dir)):
            rp = os.path.join(ref_dir, rf)
            if os.path.isfile(rp):
                rraw = open(rp, "r", encoding="utf-8").read()
                refs[rf] = {
                    "min_lines": len(rraw.splitlines()),
                    "required_sections": [s for s in ("## Mission", "## Output contract") if s in rraw],
                }
    scripts_map: dict[str, int] = {}
    scripts_dir = os.path.join(sdir, "scripts")
    if os.path.isdir(scripts_dir):
        for sroot, sdirs, sfiles in os.walk(scripts_dir):
            sdirs[:] = sorted(d for d in sdirs if d != "__pycache__")
            for sf in sorted(sfiles):
                if sf.endswith(".py"):
                    sp = os.path.join(sroot, sf)
                    srel = os.path.relpath(sp, sdir).replace(os.sep, "/")
                    scripts_map[srel] = len(open(sp, "r", encoding="utf-8").read().splitlines())
    native_map: dict[str, int] = {}
    wasm_sha_map: dict[str, str] = {}
    native_dir = os.path.join(sdir, "native")
    if os.path.isdir(native_dir):
        for nroot, ndirs, nfiles in os.walk(native_dir):
            ndirs[:] = sorted(ndirs)
            for nf in sorted(nfiles):
                np = os.path.join(nroot, nf)
                nrel = os.path.relpath(np, sdir).replace(os.sep, "/")
                if nf.endswith(NATIVE_TEXT_EXTS):
                    native_map[nrel] = len(open(np, "r", encoding="utf-8").read().splitlines())
                elif nf.endswith(".wasm"):
                    raw_bytes = open(np, "rb").read()
                    native_map[nrel] = len(raw_bytes)
                    wasm_sha_map[nrel] = hashlib.sha256(raw_bytes).hexdigest()
    return {
        "min_lines": len(raw.splitlines()),
        "required_sections": req_secs,
        "references": refs,
        "scripts": scripts_map,
        "native": native_map,
        "wasm_sha256": wasm_sha_map,
    }


def update_baseline(root: str) -> int:
    skills_dir = os.path.join(root, "skills")
    baseline_path = os.path.join(root, "scripts", "baseline.json")
    smoke = os.path.join(root, "tests", "test_smoke.py")
    test_count = 0
    if os.path.isfile(smoke):
        tree = ast.parse(open(smoke, "r", encoding="utf-8").read(), filename=smoke)
        test_count = sum(1 for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"))
    baseline: dict[str, Any] = {
        "min_smoke_tests": test_count,
        "required_tests": list(REQUIRED_TEST_METHODS),
        "skills": {},
    }
    for name in sorted(os.listdir(skills_dir)):
        sdir = os.path.join(skills_dir, name)
        if os.path.isdir(sdir):
            baseline["skills"][name] = _collect_skill_baseline(sdir)
    with open(baseline_path, "w", encoding="utf-8") as f:
        json.dump(baseline, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"BASELINE UPDATED: {len(baseline['skills'])} skills (min_smoke_tests={test_count})")
    return 0


if __name__ == "__main__":
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "--update-baseline" in sys.argv:
        if validate_repo(repo_root) != 0:
            sys.exit(1)
        sys.exit(update_baseline(repo_root))
    sys.exit(validate_repo(repo_root))
