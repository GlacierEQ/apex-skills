import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys

SHIM_SPECS: dict[str, tuple[str, str, list[str]]] = {
    "apex-master-coder": ("apex-master-coder", "scripts/run.py", []),
    "apex-polyglot": ("polyglot-rosetta", "scripts/run.py", []),
    "apex-runtime": ("apex-runtime", "scripts/apex_runtime_cli.py", []),
    "apex-memory": ("apex-memory", "scripts/apex_memory_cli.py", []),
    "apex-memory-mcp": ("apex-memory", "scripts/apex_memory_cli.py", ["mcp"]),
    "apex-legal": ("legal-forensics", "scripts/apex_legal_cli.py", []),
    "apex-cloud": ("apex-cloud-mesh", "scripts/apex_cloud_cli.py", []),
}
SHIM_MARKER = "# apex-skills-managed-shim"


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


def default_bin_dir() -> str:
    return os.environ.get("APEX_SKILLS_BIN_DIR", os.path.join(os.path.expanduser("~"), ".local", "bin"))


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
            os.chmod(fp, os.stat(fp).st_mode & ~0o222)
        for dname in dirs:
            dp = os.path.join(root, dname)
            os.chmod(dp, os.stat(dp).st_mode & ~0o222)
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


def _is_managed_shim(path: str) -> bool:
    if not os.path.isfile(path) or os.path.islink(path):
        return False
    try:
        return SHIM_MARKER in open(path, "r", encoding="utf-8", errors="ignore").read(512)
    except OSError:
        return False


def install_shims(primary_target: str, bin_dir: str, force: bool = False) -> dict[str, str]:
    os.makedirs(bin_dir, exist_ok=True)
    statuses: dict[str, str] = {}
    for cmd_name, (skill, rel_script, extra_args) in SHIM_SPECS.items():
        script_path = os.path.join(primary_target, skill, rel_script)
        shim_path = os.path.join(bin_dir, cmd_name)
        if not os.path.isfile(script_path):
            statuses[cmd_name] = "missing_script"
            continue
        exists_other = (os.path.lexists(shim_path) and not _is_managed_shim(shim_path))
        if exists_other and not force:
            statuses[cmd_name] = "preserved_existing"
            continue
        if os.path.islink(shim_path):
            os.unlink(shim_path)
        extra = " ".join(f'"{a}"' for a in extra_args)
        args_part = f" {extra}" if extra else ""
        content = f"#!/usr/bin/env bash\n{SHIM_MARKER}\nset -euo pipefail\nexec python3 \"{script_path}\"{args_part} \"$@\"\n"
        with open(shim_path, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.chmod(shim_path, 0o755)
        statuses[cmd_name] = "installed"
    return statuses


def _check_all_targets(src_root: str, skill_names: list[str], targets: list[str]) -> list[str]:
    errors: list[str] = []
    for name in skill_names:
        src_sha = tree_digest(os.path.join(src_root, name))
        for target in targets:
            dest_dir = os.path.join(target, name)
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
    return errors


def _sync_all_targets(src_root: str, skill_names: list[str], targets: list[str], lock: dict, force: bool) -> tuple[int, list[str]]:
    errors: list[str] = []
    synced = 0
    for name in skill_names:
        src_dir = os.path.join(src_root, name)
        src_sha = tree_digest(src_dir)
        locked_sha = lock["skills"].get(name)
        for target in targets:
            dest_dir = os.path.join(target, name)
            os.makedirs(target, exist_ok=True)
            if os.path.islink(dest_dir):
                os.unlink(dest_dir)
            if os.path.isdir(dest_dir):
                dest_sha = tree_digest(dest_dir)
                if dest_sha == src_sha:
                    set_readonly(dest_dir)
                    continue
                if locked_sha and dest_sha != locked_sha and not force:
                    errors.append(f"local edits detected in {dest_dir}; re-run with --force to reconcile")
                    continue
                if not locked_sha and not force:
                    errors.append(f"untracked drift in {dest_dir}; re-run with --force to reconcile")
                    continue
                set_writable(dest_dir)
                shutil.rmtree(dest_dir)
            shutil.copytree(src_dir, dest_dir, symlinks=False, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
            set_readonly(dest_dir)
            synced += 1
        lock["skills"][name] = src_sha
    return synced, errors


def _probe_memory_mcp(primary_target: str) -> dict:
    cli = os.path.join(primary_target, "apex-memory", "scripts", "apex_memory_cli.py")
    if not os.path.isfile(cli):
        return {"status": "missing"}
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "doctor", "version": "1.0"}}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    proc = subprocess.run([sys.executable, cli, "mcp"], input="\n".join(json.dumps(m) for m in msgs) + "\n", text=True, capture_output=True, timeout=15, check=False)
    ok = proc.returncode == 0 and "memory_remember" in proc.stdout
    return {"status": "PASS" if ok else "FAIL", "returncode": proc.returncode}


def _probe_sdk_parity(repo_root: str) -> dict:
    parity_script = os.path.join(repo_root, "scripts", "check_sdk_parity.py")
    if not os.path.isfile(parity_script):
        return {"status": "STANDALONE_TRANSFER"}
    p = subprocess.run([sys.executable, parity_script], capture_output=True, text=True, timeout=15, check=False)
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"status": "ERROR", "returncode": p.returncode}
    present = [s for s in data.get("sdks", []) if s.get("status") != "UPSTREAM_NOT_PRESENT"]
    if not present:
        return {"status": "STANDALONE_TRANSFER"}
    return {"status": "IN_SYNC" if data.get("all_in_sync") else "DRIFT", "checked": len(present)}


def run_doctor(src_root: str, skill_names: list[str], targets: list[str], bin_dir: str) -> int:
    repo_root = os.path.dirname(src_root)
    drift_errors = _check_all_targets(src_root, skill_names, targets)
    primary = targets[0]
    poly_script = os.path.join(primary, "polyglot-rosetta", "scripts", "run.py")
    toolchains: dict = {}
    if os.path.isfile(poly_script):
        p = subprocess.run([sys.executable, poly_script, "detect"], capture_output=True, text=True, timeout=15, check=False)
        if p.returncode == 0:
            toolchains = json.loads(p.stdout).get("toolchains", {})
    wasm_status = "SKIPPED_NO_NODE"
    node = shutil.which("node")
    wasm_runner = os.path.join(primary, "apex-compute-web-growth", "native", "wasm_runner.mjs")
    if node and os.path.isfile(wasm_runner):
        pw = subprocess.run([node, wasm_runner, "30"], capture_output=True, text=True, timeout=20, check=False)
        wasm_status = "PASS" if pw.returncode == 0 else f"FAIL({pw.returncode})"
    shims = {name: (shutil.which(name) or (os.path.join(bin_dir, name) if os.path.isfile(os.path.join(bin_dir, name)) else "missing")) for name in SHIM_SPECS}
    mcp = _probe_memory_mcp(primary)
    parity = _probe_sdk_parity(repo_root)
    healthy = (len(drift_errors) == 0 and mcp.get("status") == "PASS" and not wasm_status.startswith("FAIL"))
    report = {
        "epistemic_tier": "E0",
        "healthy": healthy,
        "skills_count": len(skill_names),
        "targets_count": len(targets),
        "drift_errors": drift_errors,
        "shims": shims,
        "wasm_runtime": wasm_status,
        "memory_mcp_stdio": mcp,
        "sdk_parity": parity,
        "available_toolchains": sorted(k for k, v in toolchains.items() if v.get("available")),
    }
    print(json.dumps(report, indent=2))
    return 0 if healthy else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="SHA-256 lockfile-backed immutable skill sync, shim installer, and doctor")
    parser.add_argument("--check", action="store_true", help="Verify zero symlinks, zero drift, and read-only targets")
    parser.add_argument("--force", action="store_true", help="Reconcile drifted targets from source")
    parser.add_argument("--install-shims", action="store_true", help="Install portable CLI & MCP shims into $APEX_SKILLS_BIN_DIR or ~/.local/bin")
    parser.add_argument("--force-shims", action="store_true", help="Overwrite non-managed shims when installing")
    parser.add_argument("--doctor", action="store_true", help="Run E0 post-transfer diagnostics (drift, shims, toolchains, Wasm, MCP)")
    args = parser.parse_args()

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_root = os.path.join(repo_root, "skills")
    targets = default_targets()
    lock_path = default_lock_path()
    bin_dir = default_bin_dir()
    skill_names = sorted(d for d in os.listdir(src_root) if os.path.isdir(os.path.join(src_root, d)))

    if args.doctor:
        return run_doctor(src_root, skill_names, targets, bin_dir)

    if args.check:
        errors = _check_all_targets(src_root, skill_names, targets)
        if errors:
            for e in errors:
                print(f"FAIL: {e}")
            return 1
        print(f"PASS: {len(skill_names)} skills x {len(targets)} targets verified (0 symlinks, 0 drift, read-only)")
        return 0

    lock = load_lock(lock_path)
    lock.setdefault("skills", {})
    synced, errors = _sync_all_targets(src_root, skill_names, targets, lock, args.force)
    if errors:
        for e in errors:
            print(f"WARN: {e}")
        return 1
    save_lock(lock_path, lock)
    print(f"SYNCED: {synced} target directories updated; lockfile written to {lock_path}")
    if args.install_shims or args.force_shims:
        shim_res = install_shims(targets[0], bin_dir, force=args.force_shims)
        print(f"SHIMS ({bin_dir}): {json.dumps(shim_res, sort_keys=True)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
