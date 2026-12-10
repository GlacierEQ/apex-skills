import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cleanroom_env(fresh_home: Path) -> dict[str, str]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(fresh_home),
        "PYTHONPATH": "",
    }
    host_home = Path.home()
    for var, sub in (("RUSTUP_HOME", ".rustup"), ("CARGO_HOME", ".cargo")):
        val = os.environ.get(var) or (str(host_home / sub) if (host_home / sub).is_dir() else "")
        if val:
            env[var] = val
    return env


def _run_json(cmd: list[str], env: dict[str, str], cwd: Path) -> dict:
    proc = subprocess.run(cmd, env=env, cwd=str(cwd), capture_output=True, text=True, timeout=90, check=False)
    if proc.returncode != 0:
        raise AssertionError(f"Command failed ({proc.returncode}): {cmd}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return json.loads(proc.stdout)


class ApexSkillsSmokeTests(unittest.TestCase):
    def test_validate_passes_on_repo(self) -> None:
        proc = subprocess.run(
            [sys.executable, os.path.join(REPO_ROOT, "scripts", "validate.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("18 skills validated, 0 errors", proc.stdout)

    def test_validate_blocks_truncation_and_hardcoded_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            shutil.copytree(os.path.join(REPO_ROOT, "skills"), os.path.join(repo, "skills"), ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            shutil.copytree(os.path.join(REPO_ROOT, "scripts"), os.path.join(repo, "scripts"), ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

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

            deployed = os.path.join(target, "dynamic-context", "SKILL.md")
            os.chmod(deployed, os.stat(deployed).st_mode | stat.S_IWUSR)
            with open(deployed, "a", encoding="utf-8") as f:
                f.write("\ntamper\n")

            p3 = subprocess.run([sys.executable, sync_py, "--check"], env=env, capture_output=True, text=True)
            self.assertNotEqual(p3.returncode, 0)
            self.assertIn("drift:", p3.stdout)

    def test_cleanroom_portable_transfer_all_executables(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            target = tmp / "transferred_skills"
            fresh_home = tmp / "fresh_home"
            work = tmp / "work"
            fresh_home.mkdir()
            work.mkdir()
            lock_file = tmp / "skills.lock.json"

            sync_env = os.environ.copy()
            sync_env["APEX_SKILLS_TARGETS"] = str(target)
            sync_env["APEX_SKILLS_LOCK"] = str(lock_file)
            sync_py = os.path.join(REPO_ROOT, "scripts", "sync.py")
            p_sync = subprocess.run([sys.executable, sync_py], env=sync_env, capture_output=True, text=True)
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)

            env = _cleanroom_env(fresh_home)
            py = sys.executable

            bench = _run_json([py, str(target / "apex-runtime/scripts/apex_runtime_cli.py"), "bench", "--json"], env, work)
            self.assertEqual(bench["benchmarks"]["redox_charge_delta"], 0)
            self.assertGreater(bench["benchmarks"]["ch4_air_adiabatic_flame_k"], 2200.0)
            self.assertLess(bench["benchmarks"]["rk45_oscillator_err"], 1e-8)

            p_orbit = subprocess.run([py, str(target / "apex-runtime/scripts/apex_runtime_cli.py"), "physics", "orbit"], env=env, cwd=str(work), capture_output=True, text=True)
            self.assertEqual(p_orbit.returncode, 0, p_orbit.stderr)
            self.assertIn("YES (E0)", p_orbit.stdout)

            p_mem_put = subprocess.run([py, str(target / "apex-memory/scripts/apex_memory_cli.py"), "remember", "m1", "Symplectic integrator conserves Hamiltonian energy", "--tags", "physics"], env=env, cwd=str(work), capture_output=True, text=True)
            self.assertEqual(p_mem_put.returncode, 0, p_mem_put.stdout + p_mem_put.stderr)
            p_mem_rec = subprocess.run([py, str(target / "apex-memory/scripts/apex_memory_cli.py"), "recall", "Hamiltonian energy", "--top-k", "3"], env=env, cwd=str(work), capture_output=True, text=True)
            self.assertEqual(p_mem_rec.returncode, 0, p_mem_rec.stdout + p_mem_rec.stderr)
            self.assertIn("m1", p_mem_rec.stdout)

            p_cloud = subprocess.run([py, str(target / "apex-cloud-mesh/scripts/apex_cloud_cli.py"), "status"], env=env, cwd=str(work), capture_output=True, text=True)
            self.assertEqual(p_cloud.returncode, 0, p_cloud.stdout + p_cloud.stderr)

            sample_doc = work / "exhibit.txt"
            sample_doc.write_text("Exhibit A: Verified forensic record under 18 U.S.C. 1962.\n", encoding="utf-8")
            fre = _run_json([py, str(target / "legal-forensics/scripts/apex_legal_cli.py"), "fre902", str(sample_doc), "--case", "TRANSFER-TEST", "--json"], env, work)
            self.assertEqual(len(fre["exhibits"]), 1)
            self.assertEqual(len(fre["exhibits"][0]["sha256"]), 64)
            self.assertEqual(len(fre["exhibits"][0]["sha512"]), 128)

            ast_res = _run_json([py, str(target / "apex-architecture-foundry/scripts/run.py"), "ast-audit", str(target / "apex-architecture-foundry/scripts/run.py"), "--strict"], env, work)
            self.assertEqual(ast_res["violations_count"], 0)
            dep_res = _run_json([py, str(target / "apex-architecture-foundry/scripts/run.py"), "dep-graph", str(target / "apex-runtime/scripts/apex_runtime")], env, work)
            self.assertGreater(dep_res["modules"], 20)

            sec_res = _run_json([py, str(target / "apex-cloud-security/scripts/run.py"), "secret-scan", str(target / "apex-cloud-security/scripts/run.py"), "--strict"], env, work)
            self.assertEqual(sec_res["findings_count"], 0)
            sec_py = _run_json([py, str(target / "apex-cloud-security/scripts/run.py"), "secret-scan", str(target / "apex-cloud-security/scripts/run.py"), "--engine", "python", "--strict"], env, work)
            self.assertEqual(sec_py["engine"], "python_fallback")
            heal_res = _run_json([py, str(target / "apex-cloud-security/scripts/run.py"), "self-heal-check", str(target / "apex-runtime/scripts/apex_runtime")], env, work)
            self.assertTrue(heal_res["healthy"])

            poly_det = _run_json([py, str(target / "polyglot-rosetta/scripts/run.py"), "detect"], env, work)
            self.assertTrue(poly_det["toolchains"]["python"]["available"])
            poly_bench = _run_json([py, str(target / "polyglot-rosetta/scripts/run.py"), "benchmark", "--orbit-days", "30"], env, work)
            self.assertTrue(poly_bench["parity"]["all_fft_match"])
            self.assertTrue(poly_bench["parity"]["all_symplectic_conserved"])
            self.assertTrue(poly_bench["parity"]["all_sha256_match"])
            if shutil.which("rustc"):
                self.assertIn("rust", poly_bench["verified_floors"])
                synth_rs = _run_json([py, str(target / "polyglot-rosetta/scripts/run.py"), "synthesize", "--algo", "bounded_add", "--lang", "rust", "--compile"], env, work)
                self.assertTrue(synth_rs["verification"]["compiled"])
                self.assertEqual(synth_rs["verification"]["output"], "42")
            if shutil.which("gcc") or shutil.which("clang"):
                self.assertIn("c17", poly_bench["verified_floors"])
            if shutil.which("node"):
                self.assertIn("typescript_wasm", poly_bench["verified_floors"])

            mc_rec = _run_json([py, str(target / "apex-master-coder/scripts/run.py"), "recommend", "--workload", "compute"], env, work)
            self.assertIn(mc_rec["mode"], {"native_primary", "portable_fallback"})
            mc_gate = _run_json([py, str(target / "apex-master-coder/scripts/run.py"), "gate", str(target / "apex-master-coder"), "--strict"], env, work)
            self.assertEqual(mc_gate["verdict"], "PASS")
            mc_ship = _run_json([py, str(target / "apex-master-coder/scripts/run.py"), "ship-receipt", "--db", str(work / "ship.db"), "--target", str(target / "apex-master-coder"), "--summary", "cleanroom-v3.1"], env, work)
            self.assertEqual(mc_ship["status"], "SEALED")
            self.assertTrue(mc_ship["chain"]["valid"])

            sci = _run_json([py, str(target / "apex-compute-web-growth/scripts/run.py"), "science-bench", "--orbit-days", "30"], env, work)
            self.assertTrue(sci["symplectic_conserved"])
            self.assertEqual(sci["fft_convolution"], [4, 13, 28, 27, 18])
            self.assertEqual(sci["redox_charge_delta"], 0)
            ab = _run_json([py, str(target / "apex-compute-web-growth/scripts/run.py"), "ab-stats", "--a-conv", "100", "--a-total", "1000", "--b-conv", "150", "--b-total", "1000"], env, work)
            self.assertTrue(ab["significant_alpha_0_05"])

            dmg = _run_json([py, str(target / "apex-legal-forensics-suite/scripts/run.py"), "damages", "--economic", "100000", "--treble", "--json"], env, work)
            self.assertEqual(dmg["grand_total_exposure"], 300000.0)

            ledger_db = work / "ledger.db"
            app = _run_json([py, str(target / "apex-orchestration-continuity/scripts/run.py"), "ledger-append", "--db", str(ledger_db), "--event-type", "TRANSFER", "--payload", "ok"], env, work)
            self.assertEqual(app["status"], "APPENDED")
            ver = _run_json([py, str(target / "apex-orchestration-continuity/scripts/run.py"), "ledger-verify", "--db", str(ledger_db)], env, work)
            self.assertTrue(ver["valid"])
            self.assertEqual(ver["count"], 1)
            mput = _run_json([py, str(target / "apex-orchestration-continuity/scripts/run.py"), "memory", "put", "--db", str(work / "cont.db"), "--item-id", "c1", "--text", "Continuity verified on transferred host"], env, work)
            self.assertEqual(mput["status"], "STORED")
            mrec = _run_json([py, str(target / "apex-orchestration-continuity/scripts/run.py"), "memory", "recall", "--db", str(work / "cont.db"), "--text", "Continuity verified"], env, work)
            self.assertEqual(mrec["hits"][0]["item_id"], "c1")

            codex = _run_json([py, str(target / "apex-research-docs/scripts/run.py"), "docgen", str(target / "apex-research-docs/scripts/run.py"), "--out", str(work / "CODEX.md")], env, work)
            self.assertGreater(codex["public_symbols"], 0)
            epi = _run_json([py, str(target / "apex-research-docs/scripts/run.py"), "epistemic-audit", str(target / "apex-runtime/SKILL.md"), "--strict"], env, work)
            self.assertEqual(epi["dead_local_links"], [])

            p_post = subprocess.run([sys.executable, sync_py, "--check"], env=sync_env, capture_output=True, text=True)
            self.assertEqual(p_post.returncode, 0, p_post.stdout + p_post.stderr)

    def test_adversarial_master_coder_gate_catches_all_defects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            bad = Path(tmp_str) / "bad_project"
            bad.mkdir()
            branches = "\n".join(f"    if x == {i}: return {i}" for i in range(18))
            fake_aws = "AKIA" + "IOSFODNN7EXAMPLE"
            fake_root = "/" + "root" + "/leaked_secret_path"
            (bad / "a.py").write_text(
                "import subprocess\nimport b\n"
                f"KEY = '{fake_aws}'\n"
                f"PATH = '{fake_root}'\n"
                "def complex_bad(x):\n"
                f"{branches}\n"
                "    subprocess.run('echo hi', shell=True)\n"
                "    return 0\n",
                encoding="utf-8",
            )
            (bad / "b.py").write_text("import a\nVALUE = 1\n", encoding="utf-8")
            (bad / "vuln.c").write_text("#include <string.h>\nvoid f(char *d, char *s) { strcpy(d, s); }\n", encoding="utf-8")
            (bad / "vuln.rs").write_text("pub fn f(x: Option<i32>) -> i32 { unsafe { x.unwrap() } }\npub fn g() { unimplemented!() }\n", encoding="utf-8")
            (bad / "vuln.js").write_text("function render(el, x) { el.innerHTML = x; }\n", encoding="utf-8")

            gate_py = os.path.join(REPO_ROOT, "skills", "apex-master-coder", "scripts", "run.py")
            proc = subprocess.run([sys.executable, gate_py, "gate", str(bad), "--strict"], capture_output=True, text=True, timeout=60, check=False)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertEqual(report["verdict"], "FAIL")
            self.assertGreater(report["gates"]["ast_complexity_and_soundness"]["violations"], 0)
            self.assertEqual(report["gates"]["tarjan_scc_cycles"]["cycles_count"], 1)
            self.assertGreater(report["gates"]["secret_scan"]["findings_count"], 0)
            self.assertGreaterEqual(report["gates"]["security_hardening"]["issues_count"], 4)
            self.assertGreaterEqual(report["gates"]["stubs_and_hardcoded_paths"]["findings_count"], 2)

    def test_sqlite_receipt_ledger_detects_tampering(self) -> None:
        import sqlite3

        with tempfile.TemporaryDirectory() as tmp_str:
            db = Path(tmp_str) / "ledger.db"
            cont_py = os.path.join(REPO_ROOT, "skills", "apex-orchestration-continuity", "scripts", "run.py")
            for idx in (1, 2):
                p = subprocess.run([sys.executable, cont_py, "ledger-append", "--db", str(db), "--event-type", "TEST", "--payload", f"step-{idx}"], capture_output=True, text=True, check=False)
                self.assertEqual(p.returncode, 0, p.stderr)
            p_ok = subprocess.run([sys.executable, cont_py, "ledger-verify", "--db", str(db)], capture_output=True, text=True, check=False)
            self.assertEqual(p_ok.returncode, 0, p_ok.stdout)
            self.assertTrue(json.loads(p_ok.stdout)["valid"])

            conn = sqlite3.connect(str(db))
            conn.execute("UPDATE receipts SET payload = 'tampered' WHERE id = 1")
            conn.commit()
            conn.close()

            p_bad = subprocess.run([sys.executable, cont_py, "ledger-verify", "--db", str(db)], capture_output=True, text=True, check=False)
            self.assertEqual(p_bad.returncode, 1)
            res = json.loads(p_bad.stdout)
            self.assertFalse(res["valid"])
            self.assertIn(1, res["broken_ids"])

    def test_zero_compiler_python_only_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            py_only_bin = tmp / "py_bin"
            py_only_bin.mkdir()
            (py_only_bin / "python3").symlink_to(sys.executable)
            fresh_home = tmp / "home"
            work = tmp / "work"
            fresh_home.mkdir()
            work.mkdir()
            env = {"PATH": str(py_only_bin), "HOME": str(fresh_home), "PYTHONPATH": ""}
            py = str(py_only_bin / "python3")
            skills = Path(REPO_ROOT) / "skills"

            rec = _run_json([py, str(skills / "apex-master-coder/scripts/run.py"), "recommend", "--workload", "compute"], env, work)
            self.assertEqual(rec["selected_floor"], "python")
            self.assertEqual(rec["mode"], "portable_fallback")

            sec = _run_json([py, str(skills / "apex-cloud-security/scripts/run.py"), "secret-scan", str(skills / "apex-cloud-security/scripts/run.py"), "--strict"], env, work)
            self.assertEqual(sec["engine"], "python_fallback")
            self.assertEqual(sec["findings_count"], 0)

            sci = _run_json([py, str(skills / "apex-compute-web-growth/scripts/run.py"), "science-bench", "--orbit-days", "30"], env, work)
            self.assertEqual(sci["native_accelerator"]["engine"], "python_fallback")
            self.assertTrue(sci["symplectic_conserved"])

            sample = work / "doc.txt"
            sample.write_text("FRE 902 fallback check\n", encoding="utf-8")
            fre = _run_json([py, str(skills / "apex-legal-forensics-suite/scripts/run.py"), "fre902", str(sample), "--case", "FALLBACK"], env, work)
            self.assertEqual(len(fre["exhibits"]), 1)

            poly = _run_json([py, str(skills / "polyglot-rosetta/scripts/run.py"), "benchmark", "--orbit-days", "30"], env, work)
            self.assertEqual(poly["verified_floors"], ["python"])
            self.assertTrue(poly["parity"]["all_fft_match"])
            self.assertTrue(poly["parity"]["all_symplectic_conserved"])

    def test_install_shims_and_doctor_e2e(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            target = tmp / "skills_target"
            bin_dir = tmp / "bin"
            lock_file = tmp / "skills.lock.json"
            env = os.environ.copy()
            env["APEX_SKILLS_TARGETS"] = str(target)
            env["APEX_SKILLS_LOCK"] = str(lock_file)
            env["APEX_SKILLS_BIN_DIR"] = str(bin_dir)
            sync_py = os.path.join(REPO_ROOT, "scripts", "sync.py")

            p1 = subprocess.run([sys.executable, sync_py, "--install-shims"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
            for cmd in ("apex-master-coder", "apex-polyglot", "apex-runtime", "apex-memory", "apex-memory-mcp", "apex-legal", "apex-cloud"):
                self.assertTrue((bin_dir / cmd).is_file(), f"missing shim {cmd}")

            p_shim = subprocess.run([str(bin_dir / "apex-master-coder"), "recommend", "--workload", "orchestration"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(p_shim.returncode, 0, p_shim.stderr)
            self.assertEqual(json.loads(p_shim.stdout)["selected_floor"], "python")

            p_doc = subprocess.run([sys.executable, sync_py, "--doctor"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(p_doc.returncode, 0, p_doc.stdout + p_doc.stderr)
            doc = json.loads(p_doc.stdout)
            self.assertTrue(doc["healthy"])
            self.assertEqual(doc["drift_errors"], [])
            self.assertEqual(doc["memory_mcp_stdio"]["status"], "PASS")

    def test_validate_blocks_dumbing_down_scripts_native_and_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
            shutil.copytree(Path(REPO_ROOT) / "skills", repo / "skills", ignore=ignore)
            shutil.copytree(Path(REPO_ROOT) / "scripts", repo / "scripts", ignore=ignore)
            shutil.copytree(Path(REPO_ROOT) / "tests", repo / "tests", ignore=ignore)

            (repo / "skills/apex-architecture-foundry/scripts/run.py").write_text("def stub():\n    return 'CASE-CASE-REDACTED'\n", encoding="utf-8")
            (repo / "skills/apex-compute-web-growth/native/apex_kernel.wasm").unlink()
            (repo / "skills/apex-runtime/native/rust_physics_crypto.rs").write_text("fn main() { unimplemented!() }\n", encoding="utf-8")
            (repo / "tests/test_smoke.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_only_one(self): pass\n", encoding="utf-8")

            proc = subprocess.run([sys.executable, str(repo / "scripts/validate.py")], capture_output=True, text=True, check=False)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("script line count regression", proc.stdout)
            self.assertIn("double_prefix_redaction", proc.stdout)
            self.assertIn("missing required native artifact", proc.stdout)
            self.assertIn("rust_unimplemented_stub", proc.stdout)
            self.assertIn("test count regression", proc.stdout)

    def test_detect_survives_slow_toolchain_probe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            stub_dir = Path(tmp) / "bin"
            stub_dir.mkdir()
            slow_gcc = stub_dir / "gcc"
            slow_gcc.write_text("#!/bin/sh\nsleep 5\n", encoding="utf-8")
            slow_gcc.chmod(0o755)
            env = _cleanroom_env(Path(tmp) / "home")
            env["PATH"] = str(stub_dir) + os.pathsep + env["PATH"]
            env["APEX_TOOLCHAIN_PROBE_TIMEOUT"] = "1"
            run_py = Path(REPO_ROOT) / "skills" / "polyglot-rosetta" / "scripts" / "run.py"
            proc = subprocess.run([sys.executable, str(run_py), "detect"], env=env, cwd=tmp, capture_output=True, text=True, timeout=60, check=False)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            data = json.loads(proc.stdout)
            self.assertFalse(data["toolchains"]["c"]["available"])
            self.assertEqual(data["toolchains"]["c"].get("probe_error"), "TimeoutExpired")
            self.assertIn("python", data["toolchains"])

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
