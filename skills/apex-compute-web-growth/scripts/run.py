#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".next", ".venv", "venv"}
IMG_NO_ALT_RE = re.compile(r"<img\b(?![^>]*\balt=)[^>]*>", re.IGNORECASE)
BLOCKING_SCRIPT_RE = re.compile(r"<script\b(?![^>]*(?:defer|async|type=[\"']module[\"']))[^>]*\bsrc=", re.IGNORECASE)


def _attach_sibling_runtime() -> bool:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[2] / "apex-runtime" / "scripts",
        here.parents[1] / "apex-runtime" / "scripts",
    ]
    for cand in candidates:
        if (cand / "apex_runtime").is_dir() and str(cand) not in sys.path:
            sys.path.insert(0, str(cand))
    try:
        __import__("apex_runtime")
        return True
    except ImportError:
        return False


def _try_native_accelerator(days: int) -> dict[str, Any] | None:
    here = Path(__file__).resolve()
    skills_root = here.parents[2]
    cache_base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    bin_dir = Path(cache_base) / "apex-skills" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    rustc = shutil.which("rustc")
    rust_src = skills_root / "apex-runtime" / "native" / "rust_physics_crypto.rs"
    if rustc and rust_src.is_file():
        out_bin = bin_dir / f"rust_physics_{hashlib.sha256(rust_src.read_bytes()).hexdigest()[:12]}"
        if not (out_bin.is_file() and os.access(out_bin, os.X_OK)):
            subprocess.run([rustc, "-O", str(rust_src), "-o", str(out_bin)], capture_output=True, text=True, timeout=120, check=False)
        if out_bin.is_file() and os.access(out_bin, os.X_OK):
            proc = subprocess.run([str(out_bin), "bench", str(days)], capture_output=True, text=True, timeout=30, check=False)
            if proc.returncode == 0:
                return json.loads(proc.stdout)
    node = shutil.which("node")
    wasm_runner = here.parents[1] / "native" / "wasm_runner.mjs"
    if not wasm_runner.is_file():
        wasm_runner = here.parents[1] / "native" / "ts_wasm_runner.ts"
    if node and wasm_runner.is_file():
        proc = subprocess.run([node, str(wasm_runner), str(days)], capture_output=True, text=True, timeout=30, check=False)
        if proc.returncode == 0:
            return json.loads(proc.stdout)
    return None


def cmd_science_bench(args: argparse.Namespace) -> int:
    if not _attach_sibling_runtime():
        print(json.dumps({"error": "apex_runtime not found in sibling skill or PYTHONPATH"}))
        return 1
    from apex_runtime.algorithms.fft import multiply_integer_polynomials
    from apex_runtime.algorithms.flow import DinicMaxFlow
    from apex_runtime.algorithms.simplex import SimplexSolver
    from apex_runtime.chemistry.nasa7 import adiabatic_flame_temperature
    from apex_runtime.chemistry.stoichiometry import balance_reaction
    from apex_runtime.physics.elements import EARTH_MU_KM3_S2, rv2coe
    from apex_runtime.physics.ode import solve_ivp_rk45
    from apex_runtime.physics.orbital import NBodySystem, OrbitalBody

    conv = multiply_integer_polynomials([1, 2, 3], [4, 5, 6])
    simplex = SimplexSolver().solve([3.0, 2.0], [[1.0, 2.0], [1.0, 1.0], [2.0, 1.0]], [6.0, 4.0, 5.0])
    dinic = DinicMaxFlow(4)
    for u, v, cap in ((0, 1, 10.0), (0, 2, 5.0), (1, 3, 10.0), (2, 3, 10.0)):
        dinic.add_edge(u, v, cap)
    flow = dinic.compute_max_flow(0, 3).max_flow_value

    sun = OrbitalBody("Sun", 1.989e30, [0.0, 0.0, 0.0], [0.0, 0.0, 0.0])
    earth = OrbitalBody("Earth", 5.972e24, [1.496e11, 0.0, 0.0], [0.0, 29780.0, 0.0])
    sys_orbit = NBodySystem([sun, earth])
    e0 = sys_orbit.calculate_invariants().total_energy
    for _ in range(int(args.orbit_days)):
        sys_orbit.step(dt=86400.0, high_order=True)
    e1 = sys_orbit.calculate_invariants().total_energy
    drift = abs(e1 - e0) / abs(e0)

    coe = rv2coe(EARTH_MU_KM3_S2, (-6045.0, -3490.0, 2500.0), (-3.457, 6.618, 2.533))
    rk_sol = solve_ivp_rk45(lambda _t, y: [y[1], -y[0]], (0.0, 2.0 * math.pi), [1.0, 0.0], rtol=1e-9, atol=1e-11)
    redox = balance_reaction("MnO4- + Fe^2+ + H+ -> Mn^2+ + Fe^3+ + H2O")
    flame_k = adiabatic_flame_temperature(
        {"CH4": 1.0, "O2": 2.0, "N2": 7.52},
        {"CO2": 1.0, "H2O": 2.0, "N2": 7.52},
        initial_temp_k=298.15,
    )
    accel = _try_native_accelerator(int(args.orbit_days))
    result = {
        "epistemic_tier": "E0",
        "native_accelerator": accel if accel is not None else {"engine": "python_fallback"},
        "fft_convolution": conv,
        "simplex_optimal": round(simplex.objective_value, 6),
        "dinic_max_flow": round(flow, 6),
        "symplectic_orbit_energy_drift": drift,
        "symplectic_conserved": drift < 1e-6,
        "curtis_ex_4_3_ecc": round(coe.ecc, 8),
        "rk45_oscillator_err": abs(rk_sol.y[-1][0] - 1.0),
        "redox_balanced": redox.format_equation(),
        "redox_mass_delta_amu": redox.mass_conservation_delta,
        "redox_charge_delta": redox.charge_conservation_delta,
        "ch4_air_adiabatic_flame_k": round(flame_k, 3),
    }
    print(json.dumps(result, indent=2))
    return 0 if (drift < 1e-6 and redox.charge_conservation_delta == 0) else 1


def _wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    margin = (z / denom) * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)
    return (round(max(0.0, center - margin), 6), round(min(1.0, center + margin), 6))


def cmd_ab_stats(args: argparse.Namespace) -> int:
    p_a = args.a_conv / args.a_total
    p_b = args.b_conv / args.b_total
    pooled = (args.a_conv + args.b_conv) / (args.a_total + args.b_total)
    se = math.sqrt(max(pooled * (1.0 - pooled) * (1.0 / args.a_total + 1.0 / args.b_total), 1e-18))
    z_score = (p_b - p_a) / se
    p_value = math.erfc(abs(z_score) / math.sqrt(2.0))
    rel_lift = ((p_b - p_a) / p_a) if p_a > 0 else 0.0
    report = {
        "control_rate": round(p_a, 6),
        "control_wilson_95ci": list(_wilson_ci(args.a_conv, args.a_total)),
        "variant_rate": round(p_b, 6),
        "variant_wilson_95ci": list(_wilson_ci(args.b_conv, args.b_total)),
        "absolute_diff": round(p_b - p_a, 6),
        "relative_lift": round(rel_lift, 6),
        "z_score": round(z_score, 6),
        "two_sided_p_value": round(p_value, 8),
        "significant_alpha_0_05": p_value < 0.05,
    }
    print(json.dumps(report, indent=2))
    return 0


def cmd_web_audit(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    total_bytes = 0
    file_count = 0
    largest: list[tuple[int, str]] = []
    a11y_issues: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            sz = fpath.stat().st_size
            total_bytes += sz
            file_count += 1
            largest.append((sz, str(fpath.relative_to(root))))
            if fpath.suffix.lower() in {".html", ".htm", ".jsx", ".tsx"}:
                txt = fpath.read_text(encoding="utf-8", errors="replace")
                if IMG_NO_ALT_RE.search(txt):
                    a11y_issues.append({"file": str(fpath.relative_to(root)), "kind": "img_missing_alt"})
                if BLOCKING_SCRIPT_RE.search(txt):
                    a11y_issues.append({"file": str(fpath.relative_to(root)), "kind": "render_blocking_script"})
    largest.sort(reverse=True)
    report = {
        "target": str(root),
        "files": file_count,
        "total_bytes": total_bytes,
        "total_mib": round(total_bytes / (1024 * 1024), 4),
        "total_decimal_mb": round(total_bytes / 1_000_000, 4),
        "largest_assets": [{"path": p, "bytes": s} for s, p in largest[:10]],
        "issues": a11y_issues,
    }
    print(json.dumps(report, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex-compute", description="Portable scientific benchmark, exact A/B statistics, and web bundle auditor")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sci = sub.add_parser("science-bench", help="Run exact FFT, Simplex, Dinic, 4th-order Symplectic orbit, Redox, and NASA-7 flame benchmarks")
    p_sci.add_argument("--orbit-days", type=float, default=30.0)
    p_sci.set_defaults(func=cmd_science_bench)

    p_ab = sub.add_parser("ab-stats", help="Compute exact two-proportion Z-test, p-value, Wilson 95%% CIs, and lift")
    p_ab.add_argument("--a-conv", type=int, required=True)
    p_ab.add_argument("--a-total", type=int, required=True)
    p_ab.add_argument("--b-conv", type=int, required=True)
    p_ab.add_argument("--b-total", type=int, required=True)
    p_ab.set_defaults(func=cmd_ab_stats)

    p_web = sub.add_parser("web-audit", help="Audit exact asset bytes (MiB vs MB), largest files, and HTML/JSX performance/a11y")
    p_web.add_argument("path")
    p_web.set_defaults(func=cmd_web_audit)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
