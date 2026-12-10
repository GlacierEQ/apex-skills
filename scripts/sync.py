import argparse
import hashlib
import json
import os
import shutil
import stat
import sys


def default_targets() -> list[str]:
    env_targets = os.environ.get("APEX_SKILLS_TARGETS")
    if env_targets:
        return [p for p in env_targets.split(os.pathsep) if p]
    home = os.path.expanduser("~")
    return [
        os.path.join(home, ".agents", "skills"),
        os.path.join(home, ".claude", "skills"),
        os.path.join(home, ".codex", "skills"),
        os.path.join(home, ".config", "opencode", "skills"),
        os.path.join(home, ".config", "kilo", "skills"),
        os.path.join(home, ".cursor", "skills"),
        os.path.join(home, ".hermes", "skills"),
        os.path.join(home, ".gemini", "config", "skills"),
    ]


def default_lock_path() -> str:
    return os.environ.get(
        "APEX_SKILLS_LOCK",
        os.path.join(os.path.expanduser("~"), ".config", "apex-skills", "skills.lock.json"),
    )


def tree_digest(path: str) -> str:
    h = hashlib.sha256()
    for root, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for fname in sorted(files):
            if fname == ".apex-managed" or fname.endswith((".pyc", ".pyo")):
                continue
            fpath = os.path.join(root, fname)
            rel = os.path.relpath(fpath, path).replace(os.sep, "/")
            h.update(rel.encode("utf-8"))
            h.update(b"\0")
            with open(fpath, "rb") as f:
                h.update(f.read())
            h.update(b"\0")
    return h.hexdigest()


def set_readonly(path: str) -> None:
    for root, dirs, files in os.walk(path, topdown=False):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fname in files:
            if fname.endswith((".pyc", ".pyo")):
                continue
            fp = os.path.join(root, fname)
            mode = os.stat(fp).st_mode
            os.chmod(fp, mode & ~0o222)
        for dname in dirs:
            dp = os.path.join(root, dname)
            mode = os.stat(dp).st_mode
            os.chmod(dp, mode & ~0o222)
    os.chmod(path, os.stat(path).st_mode & ~0o222)


def set_writable(path: str) -> None:
    if not os.path.exists(path):
        return
    os.chmod(path, os.stat(path).st_mode | stat.S_IWUSR)
    for root, dirs, files in os.walk(path):
        for dname in dirs:
            dp = os.path.join(root, dname)
            os.chmod(dp, os.stat(dp).st_mode | stat.S_IWUSR)
        for fname in files:
            fp = os.path.join(root, fname)
            os.chmod(fp, os.stat(fp).st_mode | stat.S_IWUSR)


def has_writable_files(path: str) -> bool:
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fname in files:
            if fname.endswith((".pyc", ".pyo")):
                continue
            fp = os.path.join(root, fname)
            if os.stat(fp).st_mode & 0o222:
                return True
    return False


def load_lock(lock_path: str) -> dict:
    if os.path.isfile(lock_path):
        with open(lock_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"skills": {}}


def save_lock(lock_path: str, lock: dict) -> None:
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    with open(lock_path, "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=2, sort_keys=True)
        f.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="SHA-256 lockfile-backed immutable skill sync")
    parser.add_argument("--check", action="store_true", help="Verify zero symlinks, zero drift, and read-only targets")
    parser.add_argument("--force", action="store_true", help="Reconcile drifted targets from source")
    args = parser.parse_args()

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_root = os.path.join(repo_root, "skills")
    targets = default_targets()
    lock_path = default_lock_path()

    skill_names = sorted(d for d in os.listdir(src_root) if os.path.isdir(os.path.join(src_root, d)))
    lock = load_lock(lock_path)
    lock.setdefault("skills", {})

    errors = []
    synced = 0

    for name in skill_names:
        src_dir = os.path.join(src_root, name)
        src_sha = tree_digest(src_dir)
        locked_sha = lock["skills"].get(name)

        for target in targets:
            dest_dir = os.path.join(target, name)
            if args.check:
                if os.path.islink(dest_dir):
                    errors.append(f"symlink: {dest_dir}")
                elif not os.path.isfile(os.path.join(dest_dir, "SKILL.md")):
                    errors.append(f"missing: {dest_dir}")
                else:
                    dest_sha = tree_digest(dest_dir)
                    if dest_sha != src_sha:
                        errors.append(f"drift: {dest_dir} ({dest_sha[:12]} != {src_sha[:12]})")
                    elif has_writable_files(dest_dir):
                        errors.append(f"writable target: {dest_dir} (expected read-only)")
                continue

            os.makedirs(target, exist_ok=True)
            if os.path.islink(dest_dir):
                os.unlink(dest_dir)

            if os.path.isdir(dest_dir):
                dest_sha = tree_digest(dest_dir)
                if dest_sha == src_sha:
                    set_readonly(dest_dir)
                    continue
                if locked_sha and dest_sha != locked_sha and not args.force:
                    errors.append(f"local edits detected in {dest_dir}; re-run with --force to reconcile")
                    continue
                if not locked_sha and not args.force:
                    errors.append(f"untracked drift in {dest_dir}; re-run with --force to reconcile")
                    continue
                set_writable(dest_dir)
                shutil.rmtree(dest_dir)

            shutil.copytree(src_dir, dest_dir, symlinks=False, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
            set_readonly(dest_dir)
            synced += 1

        if not args.check:
            lock["skills"][name] = src_sha

    if args.check:
        if errors:
            for e in errors:
                print(f"FAIL: {e}")
            return 1
        print(f"PASS: {len(skill_names)} skills x {len(targets)} targets verified (0 symlinks, 0 drift, read-only)")
        return 0

    if errors:
        for e in errors:
            print(f"WARN: {e}")
        return 1

    save_lock(lock_path, lock)
    print(f"SYNCED: {synced} target directories updated; lockfile written to {lock_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
