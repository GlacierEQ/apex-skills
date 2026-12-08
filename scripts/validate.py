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

    skills = sorted(d for d in os.listdir(skills_dir) if os.path.isdir(os.path.join(skills_dir, d)))
    if not skills:
        print("FAIL: no skill directories found")
        return 1

    errors = []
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

    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    print(f"PASS: {len(skills)} skills validated, 0 errors")
    return 0


if __name__ == "__main__":
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(validate_repo(repo_root))
