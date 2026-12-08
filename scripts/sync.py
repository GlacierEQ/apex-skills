import argparse
import hashlib
import json
import os
import shutil
import sys


TARGETS = [
    os.path.join(os.path.expanduser("~"), ".agents", "skills"),
    os.path.join(os.path.expanduser("~"), ".claude", "skills"),
    os.path.join(os.path.expanduser("~"), ".codex", "skills"),
    os.path.join(os.path.expanduser("~"), ".config", "opencode", "skills"),
    os.path.join(os.path.expanduser("~"), ".config", "kilo", "skills"),
    os.path.join(os.path.expanduser("~"), ".cursor", "skills"),
    os.path.join(os.path.expanduser("~"), ".hermes", "skills"),
    os.path.join(os.path.expanduser("~"), ".gemini", "config", "skills"),
]

LOCK_PATH = os.path.join(os.path.expanduser("~"), ".config", "apex-skills", "skills.lock.json")


def tree_digest(path: str) -> str:
    h = hashlib.sha256()
    for root, dirs, files in os.walk(path):
        dirs.sort()
        for fname in sorted(files):
            if fname == ".apex-managed":
                continue
            fpath = os.path.join(root, fname)
            rel = os.path.relpath(fpath, path).replace(os.sep, "/")
            h.update(rel.encode("utf-8"))
            h.update(b"\0")
            with open(fpath, "rb") as f:
                h.update(f.read())
            h.update(b"\0")
    return h.hexdigest()


def load_lock() -> dict:
    if os.path.isfile(LOCK_PATH):
        with open(LOCK_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"skills": {}}


def save_lock(lock: dict) -> None:
    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    with open(LOCK_PATH, "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=2, sort_keys=True)
        f.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="SHA-256 lockfile-backed skill sync")
    parser.add_argument("--check", action="store_true", help="Verify zero symlinks and zero drift")
    parser.add_argument("--force", action="store_true", help="Reconcile drifted targets from source")
    args = parser.parse_args()

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_root = os.path.join(repo_root, "skills")
    skill_names = sorted(d for d in os.listdir(src_root) if os.path.isdir(os.path.join(src_root, d)))
    lock = load_lock()
    lock.setdefault("skills", {})

    errors = []
    synced = 0

    for name in skill_names:
        src_dir = os.path.join(src_root, name)
        src_sha = tree_digest(src_dir)
        locked_sha = lock["skills"].get(name)

        for target in TARGETS:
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
                continue

            os.makedirs(target, exist_ok=True)
            if os.path.islink(dest_dir):
                os.unlink(dest_dir)

            if os.path.isdir(dest_dir):
                dest_sha = tree_digest(dest_dir)
                if dest_sha == src_sha:
                    legacy_marker = os.path.join(dest_dir, ".apex-managed")
                    if os.path.exists(legacy_marker):
                        os.remove(legacy_marker)
                    continue
                if locked_sha and dest_sha != locked_sha and not args.force:
                    errors.append(f"local edits detected in {dest_dir}; re-run with --force to reconcile")
                    continue
                if not locked_sha and not args.force:
                    errors.append(f"untracked drift in {dest_dir}; re-run with --force to reconcile")
                    continue
                shutil.rmtree(dest_dir)

            shutil.copytree(src_dir, dest_dir, symlinks=False)
            synced += 1

        if not args.check:
            lock["skills"][name] = src_sha

    if args.check:
        if errors:
            for e in errors:
                print(f"FAIL: {e}")
            return 1
        print(f"PASS: {len(skill_names)} skills x {len(TARGETS)} targets verified (0 symlinks, 0 drift)")
        return 0

    if errors:
        for e in errors:
            print(f"WARN: {e}")
        return 1

    save_lock(lock)
    print(f"SYNCED: {synced} target directories updated; lockfile written to {LOCK_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
