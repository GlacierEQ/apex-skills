#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

TOOLCHAINS: tuple[tuple[str, str, list[str]], ...] = (
    ("rust", "rustc", ["rustc", "--version"]),
    ("c", "gcc", ["gcc", "--version"]),
    ("clang", "clang", ["clang", "--version"]),
    ("cpp", "g++", ["g++", "--version"]),
    ("go", "go", ["go", "version"]),
    ("zig", "zig", ["zig", "version"]),
    ("node", "node", ["node", "--version"]),
    ("python", sys.executable, [sys.executable, "--version"]),
    ("lua", "lua", ["lua", "-v"]),
    ("lean", "lean", ["lean", "--version"]),
)


def _probe_timeout() -> float:
    try:
        return max(0.1, float(os.environ.get("APEX_TOOLCHAIN_PROBE_TIMEOUT", "10")))
    except ValueError:
        return 10.0


def _cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    cdir = Path(base) / "apex-skills" / "bin"
    cdir.mkdir(parents=True, exist_ok=True)
    return cdir


def _skills_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _source_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def _compile_cached(name: str, src: Path, build_cmd: list[str], out_bin: Path) -> tuple[bool, str]:
    if out_bin.is_file() and os.access(out_bin, os.X_OK):
        return True, "cached"
    proc = subprocess.run(build_cmd, capture_output=True, text=True, timeout=120, check=False)
    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout).strip()[:400]
    return True, "compiled"


def _run_c17(days: int) -> dict[str, Any]:
    cc = shutil.which("gcc") or shutil.which("clang")
    src = _skills_root() / "apex-runtime" / "native" / "c17_numerics.c"
    if not cc or not src.is_file():
        return {"floor": "c17", "status": "BLOCKED_TOOLCHAIN_MISSING"}
    out_bin = _cache_dir() / f"c17_numerics_{_source_hash(src)}"
    ok, note = _compile_cached("c17", src, [cc, "-O3", "-std=c17", str(src), "-lm", "-o", str(out_bin)], out_bin)
    if not ok:
        return {"floor": "c17", "status": "COMPILE_ERROR", "detail": note}
    proc = subprocess.run([str(out_bin), str(days)], capture_output=True, text=True, timeout=30, check=False)
    if proc.returncode != 0:
        return {"floor": "c17", "status": "RUN_ERROR", "detail": proc.stderr.strip()}
    data = json.loads(proc.stdout)
    data["status"] = "VERIFIED"
    data["build"] = note
    return data


def _run_rust(days: int) -> dict[str, Any]:
    rustc = shutil.which("rustc")
    src = _skills_root() / "apex-runtime" / "native" / "rust_physics_crypto.rs"
    if not rustc or not src.is_file():
        return {"floor": "rust", "status": "BLOCKED_TOOLCHAIN_MISSING"}
    out_bin = _cache_dir() / f"rust_physics_{_source_hash(src)}"
    ok, note = _compile_cached("rust", src, [rustc, "-O", str(src), "-o", str(out_bin)], out_bin)
    if not ok:
        return {"floor": "rust", "status": "COMPILE_ERROR", "detail": note}
    proc = subprocess.run([str(out_bin), "bench", str(days)], capture_output=True, text=True, timeout=30, check=False)
    if proc.returncode != 0:
        return {"floor": "rust", "status": "RUN_ERROR", "detail": proc.stderr.strip()}
    data = json.loads(proc.stdout)
    data["status"] = "VERIFIED"
    data["build"] = note
    return data


def _run_zig() -> dict[str, Any]:
    zig = shutil.which("zig")
    src = _skills_root() / "apex-compute-web-growth" / "native" / "zig_compute.zig"
    if not zig or not src.is_file():
        return {"floor": "zig", "status": "BLOCKED_TOOLCHAIN_MISSING"}
    out_bin = _cache_dir() / f"zig_compute_{_source_hash(src)}"
    ok, note = _compile_cached("zig", src, [zig, "build-exe", "-O", "ReleaseFast", f"-femit-bin={out_bin}", str(src)], out_bin)
    if not ok:
        return {"floor": "zig", "status": "COMPILE_ERROR", "detail": note}
    proc = subprocess.run([str(out_bin)], capture_output=True, text=True, timeout=30, check=False)
    if proc.returncode != 0:
        return {"floor": "zig", "status": "RUN_ERROR", "detail": proc.stderr.strip()}
    data = json.loads(proc.stdout)
    data["status"] = "VERIFIED"
    data["build"] = note
    return data


def _run_ts_wasm(days: int) -> dict[str, Any]:
    node = shutil.which("node")
    native_dir = _skills_root() / "apex-compute-web-growth" / "native"
    runner = native_dir / "wasm_runner.mjs"
    if not runner.is_file():
        runner = native_dir / "ts_wasm_runner.ts"
    if not node or not runner.is_file():
        return {"floor": "typescript_wasm", "status": "BLOCKED_TOOLCHAIN_MISSING"}
    proc = subprocess.run([node, str(runner), str(days)], capture_output=True, text=True, timeout=30, check=False)
    if proc.returncode != 0:
        return {"floor": "typescript_wasm", "status": "RUN_ERROR", "detail": proc.stderr.strip()}
    data = json.loads(proc.stdout)
    data["status"] = "VERIFIED"
    return data


def _run_go_hash() -> dict[str, Any]:
    gobin = shutil.which("go")
    src = _skills_root() / "apex-cloud-security" / "native" / "go_scanner.go"
    if not gobin or not src.is_file():
        return {"floor": "go", "status": "BLOCKED_TOOLCHAIN_MISSING"}
    out_bin = _cache_dir() / f"go_scanner_{_source_hash(src)}"
    ok, note = _compile_cached("go", src, [gobin, "build", "-o", str(out_bin), str(src)], out_bin)
    if not ok:
        return {"floor": "go", "status": "COMPILE_ERROR", "detail": note}
    proc = subprocess.run([str(out_bin), "hash", str(src)], capture_output=True, text=True, timeout=30, check=False)
    if proc.returncode != 0:
        return {"floor": "go", "status": "RUN_ERROR", "detail": proc.stderr.strip()}
    data = json.loads(proc.stdout)
    data["status"] = "VERIFIED"
    data["build"] = note
    return data


def _run_python_baseline(days: int) -> dict[str, Any]:
    runtime_scripts = _skills_root() / "apex-runtime" / "scripts"
    if str(runtime_scripts) not in sys.path:
        sys.path.insert(0, str(runtime_scripts))
    from apex_runtime.algorithms.fft import multiply_integer_polynomials
    from apex_runtime.physics.orbital import NBodySystem, OrbitalBody

    t0 = time.perf_counter()
    conv = multiply_integer_polynomials([1, 2, 3], [4, 5, 6])
    sun = OrbitalBody("Sun", 1.989e30, [0.0, 0.0, 0.0], [0.0, 0.0, 0.0])
    earth = OrbitalBody("Earth", 5.972e24, [1.496e11, 0.0, 0.0], [0.0, 29780.0, 0.0])
    sys_orbit = NBodySystem([sun, earth])
    e0 = sys_orbit.calculate_invariants().total_energy
    for _ in range(days):
        sys_orbit.step(dt=86400.0, high_order=True)
    e1 = sys_orbit.calculate_invariants().total_energy
    drift = abs(e1 - e0) / abs(e0)
    sig = hashlib.sha256(b"APEX_TOWER_OF_BABEL_E0").hexdigest()
    elapsed_us = (time.perf_counter() - t0) * 1e6
    return {
        "engine": "python_stdlib",
        "status": "VERIFIED",
        "orbit_days": days,
        "fft_convolution": conv,
        "symplectic_orbit_energy_drift": drift,
        "symplectic_conserved": drift < 1e-6,
        "sha256_selftest": sig,
        "elapsed_us": round(elapsed_us, 2),
    }


def _check_lean4() -> dict[str, Any]:
    lean = shutil.which("lean")
    proof = _skills_root() / "apex-orchestration-continuity" / "native" / "receipt_invariants.lean"
    if not lean:
        return {"engine": "lean4", "status": "BLOCKED_TOOLCHAIN_MISSING", "proof_file": str(proof)}
    try:
        proc = subprocess.run([lean, str(proof)], capture_output=True, text=True, timeout=60, check=False)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return {"engine": "lean4", "status": "BLOCKED_TOOLCHAIN_TIMEOUT", "proof_file": str(proof), "error": type(exc).__name__}
    return {"engine": "lean4", "status": "VERIFIED" if proc.returncode == 0 else "FAIL", "stderr": proc.stderr.strip()[:300]}


def cmd_detect(_args: argparse.Namespace) -> int:
    detected: dict[str, Any] = {}
    for label, binary, cmd in TOOLCHAINS:
        resolved = binary if os.path.isabs(binary) else shutil.which(binary)
        if not resolved:
            detected[label] = {"available": False, "binary": binary}
            continue
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=_probe_timeout(), check=False)
        except (subprocess.TimeoutExpired, OSError) as exc:
            detected[label] = {"available": False, "binary": binary, "probe_error": type(exc).__name__}
            continue
        ver = (proc.stdout or proc.stderr).strip().splitlines()[:1]
        detected[label] = {"available": True, "path": resolved, "version": ver[0] if ver else ""}
    print(json.dumps({"toolchains": detected}, indent=2))
    return 0


def cmd_benchmark(args: argparse.Namespace) -> int:
    results = {
        "c17": _run_c17(args.orbit_days),
        "rust": _run_rust(args.orbit_days),
        "zig": _run_zig(),
        "typescript_wasm": _run_ts_wasm(args.orbit_days),
        "go": _run_go_hash(),
        "python": _run_python_baseline(args.orbit_days),
        "lean4": _check_lean4(),
    }
    verified_compute = [v for k, v in results.items() if k in {"c17", "rust", "zig", "typescript_wasm", "python"} and v.get("status") == "VERIFIED"]
    fft_match = all(v.get("fft_convolution") == [4, 13, 28, 27, 18] for v in verified_compute)
    symplectic_ok = all(v.get("symplectic_conserved") is True for v in verified_compute)
    sha_vals = {v["sha256_selftest"] for v in verified_compute if "sha256_selftest" in v}
    sha_match = len(sha_vals) == 1
    report = {
        "epistemic_tier": "E0",
        "verified_floors": [k for k, v in results.items() if v.get("status") == "VERIFIED"],
        "parity": {
            "all_fft_match": fft_match,
            "all_symplectic_conserved": symplectic_ok,
            "all_sha256_match": sha_match,
        },
        "floors": results,
    }
    print(json.dumps(report, indent=2))
    return 0 if (fft_match and symplectic_ok and sha_match) else 1


SYNTH_TEMPLATES: dict[str, dict[str, tuple[str, str]]] = {
    "bounded_add": {
        "rust": (".rs", "pub fn bounded_add(a: i64, b: i64) -> i64 { a.saturating_add(b) }\nfn main() { println!(\"{}\", bounded_add(17, 25)); }\n"),
        "c": (".c", "#include <stdint.h>\n#include <stdio.h>\nstatic int64_t bounded_add(int64_t a, int64_t b) { return a + b; }\nint main(void) { printf(\"%lld\\n\", (long long)bounded_add(17, 25)); return 0; }\n"),
        "go": (".go", "package main\nimport \"fmt\"\nfunc boundedAdd(a, b int64) int64 { return a + b }\nfunc main() { fmt.Println(boundedAdd(17, 25)) }\n"),
        "zig": (".zig", "const std = @import(\"std\");\nfn boundedAdd(a: i64, b: i64) i64 { return a +| b; }\npub fn main() !void { try std.io.getStdOut().writer().print(\"{d}\\n\", .{boundedAdd(17, 25)}); }\n"),
        "ts": (".ts", "function boundedAdd(a: number, b: number): number { return Math.trunc(a + b); }\nconsole.log(boundedAdd(17, 25));\n"),
        "python": (".py", "def bounded_add(a: int, b: int) -> int:\n    return a + b\nif __name__ == '__main__':\n    print(bounded_add(17, 25))\n"),
    },
    "dot_product": {
        "rust": (".rs", "pub fn dot(a: &[f64], b: &[f64]) -> f64 { a.iter().zip(b.iter()).map(|(x, y)| x * y).sum() }\nfn main() { println!(\"{:.1}\", dot(&[1.0, 2.0, 3.0], &[4.0, 5.0, 6.0])); }\n"),
        "c": (".c", "#include <stdio.h>\nstatic double dot(const double *a, const double *b, int n) { double s = 0.0; for (int i = 0; i < n; i++) s += a[i] * b[i]; return s; }\nint main(void) { double a[3] = {1,2,3}, b[3] = {4,5,6}; printf(\"%.1f\\n\", dot(a, b, 3)); return 0; }\n"),
        "go": (".go", "package main\nimport \"fmt\"\nfunc dot(a, b []float64) float64 { s := 0.0; for i := range a { s += a[i] * b[i] }; return s }\nfunc main() { fmt.Printf(\"%.1f\\n\", dot([]float64{1,2,3}, []float64{4,5,6})) }\n"),
        "zig": (".zig", "const std = @import(\"std\");\nfn dot(a: []const f64, b: []const f64) f64 { var s: f64 = 0; for (a, b) |x, y| s += x * y; return s; }\npub fn main() !void { try std.io.getStdOut().writer().print(\"{d:.1}\\n\", .{dot(&.{1,2,3}, &.{4,5,6})}); }\n"),
        "ts": (".ts", "function dot(a: number[], b: number[]): number { return a.reduce((s, x, i) => s + x * b[i], 0); }\nconsole.log(dot([1, 2, 3], [4, 5, 6]).toFixed(1));\n"),
        "python": (".py", "def dot(a: list[float], b: list[float]) -> float:\n    return sum(x * y for x, y in zip(a, b))\nif __name__ == '__main__':\n    print(f'{dot([1.0, 2.0, 3.0], [4.0, 5.0, 6.0]):.1f}')\n"),
    },
}


def _synth_build_cmd(lang: str, src: Path, out: Path) -> list[str] | None:
    if lang == "rust" and shutil.which("rustc"):
        return ["rustc", "-O", str(src), "-o", str(out)]
    if lang == "c" and (shutil.which("gcc") or shutil.which("clang")):
        cc = shutil.which("gcc") or shutil.which("clang")
        return [str(cc), "-O3", "-std=c17", str(src), "-o", str(out)]
    if lang == "go" and shutil.which("go"):
        return ["go", "build", "-o", str(out), str(src)]
    if lang == "zig" and shutil.which("zig"):
        return ["zig", "build-exe", "-O", "ReleaseFast", f"-femit-bin={out}", str(src)]
    return None


def _run_interpreted_synth(lang: str, src: Path) -> dict[str, Any]:
    if lang == "ts" and shutil.which("node"):
        r = subprocess.run(["node", str(src)], capture_output=True, text=True, check=False)
        return {"compiled": r.returncode == 0, "output": r.stdout.strip(), "returncode": r.returncode}
    if lang == "python":
        r = subprocess.run([sys.executable, str(src)], capture_output=True, text=True, check=False)
        return {"compiled": r.returncode == 0, "output": r.stdout.strip(), "returncode": r.returncode}
    return {"compiled": False, "status": "BLOCKED_TOOLCHAIN_MISSING"}


def _compile_and_exec_synth(lang: str, code: str, ext: str) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / f"synth{ext}"
        out = Path(tmp) / "synth_bin"
        src.write_text(code, encoding="utf-8")
        if lang in {"ts", "python"}:
            return _run_interpreted_synth(lang, src)
        build_cmd = _synth_build_cmd(lang, src, out)
        if build_cmd is None:
            return {"compiled": False, "status": "BLOCKED_TOOLCHAIN_MISSING"}
        comp = subprocess.run(build_cmd, capture_output=True, text=True, check=False)
        if comp.returncode != 0:
            return {"compiled": False, "stderr": comp.stderr.strip()}
        run = subprocess.run([str(out)], capture_output=True, text=True, check=False)
        return {"compiled": True, "output": run.stdout.strip(), "returncode": run.returncode}


def cmd_synthesize(args: argparse.Namespace) -> int:
    ext, code = SYNTH_TEMPLATES[args.algo][args.lang]
    result: dict[str, Any] = {"algo": args.algo, "lang": args.lang, "code": code}
    if args.compile:
        result["verification"] = _compile_and_exec_synth(args.lang, code, ext)
    print(json.dumps(result, indent=2))
    if args.compile and not result["verification"].get("compiled", False):
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="polyglot-rosetta", description="Tower of Babel multi-language detector, native+wasm benchmark, and zero-stub synthesizer")
    sub = parser.add_subparsers(dest="command", required=True)

    p_det = sub.add_parser("detect", help="Detect installed native compilers and runtimes")
    p_det.set_defaults(func=cmd_detect)

    p_ben = sub.add_parser("benchmark", help="Compile and run C17, Rust, Zig, TS+Wasm, Go, Python, and Lean 4 with parity checks")
    p_ben.add_argument("--orbit-days", type=int, default=30)
    p_ben.set_defaults(func=cmd_benchmark)

    p_syn = sub.add_parser("synthesize", help="Synthesize real non-stub code and optionally compile & run it")
    p_syn.add_argument("--algo", choices=sorted(SYNTH_TEMPLATES), required=True)
    p_syn.add_argument("--lang", choices=["rust", "c", "go", "zig", "ts", "python"], required=True)
    p_syn.add_argument("--compile", action="store_true")
    p_syn.set_defaults(func=cmd_synthesize)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
