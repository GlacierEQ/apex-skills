import ast
import json
import os
import re
import sys


SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]

HARDCODED_PATH_PATTERN = re.compile(r"(?:/root/|/home/[A-Za-z0-9_.-]+/)")


def validate_repo(root: str) -> int:
    skills_dir = os.path.join(root, "skills")
    if not os.path.isdir(skills_dir):
        print("FAIL: missing skills/ directory")
        return 1

    baseline_path = os.path.join(root, "scripts", "baseline.json")
    baseline = {}
    if os.path.isfile(baseline_path):
        with open(baseline_path, "r", encoding="utf-8") as f:
            baseline = json.load(f).get("skills", {})

    skills = sorted(d for d in os.listdir(skills_dir) if os.path.isdir(os.path.join(skills_dir, d)))
    if not skills:
        print("FAIL: no skill directories found")
        return 1

    errors = []
    for req_skill in sorted(baseline):
        if req_skill not in skills:
            errors.append(f"{req_skill}: missing from skills/ (baseline regression)")

    for name in skills:
        sdir = os.path.join(skills_dir, name)
        if os.path.islink(sdir):
            errors.append(f"{name}: skill directory must not be a symlink")
            continue
        skill_md = os.path.join(sdir, "SKILL.md")
        if not os.path.isfile(skill_md):
            errors.append(f"{name}: missing SKILL.md")
            continue

        raw = open(skill_md, "r", encoding="utf-8").read()
        nlines = len(raw.splitlines())
        nbytes = len(raw.encode("utf-8"))
        if nbytes > 20000:
            errors.append(f"{name}: exceeds 20000 bytes ({nbytes})")

        fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", raw, re.S)
        if not fm:
            errors.append(f"{name}: missing YAML frontmatter")
            continue

        fm_body = fm.group(1)
        m_name = re.search(r"^name:\s*(.+)$", fm_body, re.M)
        m_desc = re.search(r"^description:\s*(.+)$", fm_body, re.M)
        if not m_name or m_name.group(1).strip().strip('"') != name:
            errors.append(f"{name}: frontmatter name mismatch")
        if not m_desc or not m_desc.group(1).strip():
            errors.append(f"{name}: missing frontmatter description")

        for pat in SECRET_PATTERNS:
            if pat.search(raw):
                errors.append(f"{name}: potential secret matched {pat.pattern}")

        if HARDCODED_PATH_PATTERN.search(raw):
            errors.append(f"{name}: contains hardcoded /root/ or /home/<user>/ path")

        for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", raw):
            target = m.group(1)
            if target.startswith(("http://", "https://", "#")):
                continue
            tpath = os.path.join(sdir, target.split("#")[0])
            if not os.path.exists(tpath):
                errors.append(f"{name}: broken relative link {target}")

        base_entry = baseline.get(name)
        if base_entry:
            if nlines < base_entry.get("min_lines", 0):
                errors.append(f"{name}: line count regression ({nlines} < {base_entry['min_lines']})")
            for sec in base_entry.get("required_sections", []):
                if sec not in raw:
                    errors.append(f"{name}: missing required section '{sec}'")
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
                if HARDCODED_PATH_PATTERN.search(rraw):
                    errors.append(f"{name}/references/{rf}: contains hardcoded path")
                if re.search(r"Mode:\s*`?read_only`?", rraw):
                    errors.append(f"{name}/references/{rf}: contains stale read_only handcuff")

        scripts_dir = os.path.join(sdir, "scripts")
        if os.path.isdir(scripts_dir):
            for sroot, sdirs, sfiles in os.walk(scripts_dir):
                sdirs[:] = sorted(d for d in sdirs if d != "__pycache__")
                for sf in sorted(sfiles):
                    if not sf.endswith(".py"):
                        continue
                    sp = os.path.join(sroot, sf)
                    srel = os.path.relpath(sp, sdir)
                    sraw = open(sp, "r", encoding="utf-8").read()
                    try:
                        ast.parse(sraw, filename=sp)
                    except SyntaxError as exc:
                        errors.append(f"{name}/{srel}: syntax error L{exc.lineno}: {exc.msg}")
                    if HARDCODED_PATH_PATTERN.search(sraw):
                        errors.append(f"{name}/{srel}: contains hardcoded /root/ or /home/<user>/ path")
                    for pat in SECRET_PATTERNS:
                        if pat.search(sraw):
                            errors.append(f"{name}/{srel}: potential secret matched {pat.pattern}")

        native_dir = os.path.join(sdir, "native")
        if os.path.isdir(native_dir):
            for nroot, ndirs, nfiles in os.walk(native_dir):
                ndirs[:] = sorted(ndirs)
                for nf in sorted(nfiles):
                    if not nf.endswith((".c", ".h", ".rs", ".go", ".zig", ".ts", ".js", ".mjs", ".wat", ".lean", ".sql")):
                        continue
                    np = os.path.join(nroot, nf)
                    nrel = os.path.relpath(np, sdir)
                    nraw = open(np, "r", encoding="utf-8").read()
                    if HARDCODED_PATH_PATTERN.search(nraw):
                        errors.append(f"{name}/{nrel}: contains hardcoded /root/ or /home/<user>/ path")
                    for pat in SECRET_PATTERNS:
                        if pat.search(nraw):
                            errors.append(f"{name}/{nrel}: potential secret matched {pat.pattern}")

    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    print(f"PASS: {len(skills)} skills validated, 0 errors")
    return 0


def update_baseline(root: str) -> int:
    skills_dir = os.path.join(root, "skills")
    baseline_path = os.path.join(root, "scripts", "baseline.json")
    baseline = {"skills": {}}
    for name in sorted(os.listdir(skills_dir)):
        sdir = os.path.join(skills_dir, name)
        if not os.path.isdir(sdir):
            continue
        raw = open(os.path.join(sdir, "SKILL.md"), "r", encoding="utf-8").read()
        req_secs = [s for s in ("## The Prime Directive", "## When to Use", "## The Protocol", "## Cognitive Traps", "## Guardrails", "## Connections") if s in raw]
        refs = {}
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
        baseline["skills"][name] = {
            "min_lines": len(raw.splitlines()),
            "required_sections": req_secs,
            "references": refs,
        }
    with open(baseline_path, "w", encoding="utf-8") as f:
        json.dump(baseline, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"BASELINE UPDATED: {len(baseline['skills'])} skills")
    return 0


if __name__ == "__main__":
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "--update-baseline" in sys.argv:
        if validate_repo(repo_root) != 0:
            sys.exit(1)
        sys.exit(update_baseline(repo_root))
    sys.exit(validate_repo(repo_root))
