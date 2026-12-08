import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ApexSkillsSmokeTests(unittest.TestCase):
    def test_validate_passes_on_repo(self) -> None:
        proc = subprocess.run(
            [sys.executable, os.path.join(REPO_ROOT, "scripts", "validate.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("14 skills validated, 0 errors", proc.stdout)

    def test_validate_blocks_truncation_and_hardcoded_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            shutil.copytree(os.path.join(REPO_ROOT, "skills"), os.path.join(repo, "skills"))
            shutil.copytree(os.path.join(REPO_ROOT, "scripts"), os.path.join(repo, "scripts"))

            target = os.path.join(repo, "skills", "dynamic-context", "SKILL.md")
            with open(target, "w", encoding="utf-8") as f:
                f.write("---\nname: dynamic-context\ndescription: \"Use when gutted\"\n---\n# Gutted\n/root/secret\n")

            proc = subprocess.run(
                [sys.executable, os.path.join(repo, "scripts", "validate.py")],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("hardcoded", proc.stdout)
            self.assertIn("line count regression", proc.stdout)

    def test_sync_readonly_and_drift_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "agent_skills")
            lock_file = os.path.join(tmp, "skills.lock.json")
            env = os.environ.copy()
            env["APEX_SKILLS_TARGETS"] = target
            env["APEX_SKILLS_LOCK"] = lock_file

            sync_py = os.path.join(REPO_ROOT, "scripts", "sync.py")
            p1 = subprocess.run([sys.executable, sync_py], env=env, capture_output=True, text=True)
            self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)

            p2 = subprocess.run([sys.executable, sync_py, "--check"], env=env, capture_output=True, text=True)
            self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)

            # Tamper with a deployed file and verify --check catches it
            deployed = os.path.join(target, "dynamic-context", "SKILL.md")
            os.chmod(deployed, os.stat(deployed).st_mode | stat.S_IWUSR)
            with open(deployed, "a", encoding="utf-8") as f:
                f.write("\ntamper\n")

            p3 = subprocess.run([sys.executable, sync_py, "--check"], env=env, capture_output=True, text=True)
            self.assertNotEqual(p3.returncode, 0)
            self.assertIn("drift:", p3.stdout)

    def test_mcp_stdio_sequential_thinking(self) -> None:
        binary = shutil.which("mcp-server-sequential-thinking")
        if not binary:
            self.skipTest("mcp-server-sequential-thinking not installed in PATH")
        msgs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "1.0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "sequentialthinking", "arguments": {"thought": "smoke", "nextThoughtNeeded": False, "thoughtNumber": 1, "totalThoughts": 1}}},
        ]
        proc = subprocess.run([binary], input="\n".join(json.dumps(m) for m in msgs) + "\n", text=True, capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('"thoughtNumber":1', proc.stdout.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()
