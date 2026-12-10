---
name: apex-master-coder
description: "Use for end-to-end mastercraft software engineering combining double-helix 12-stage full-cycle discipline with Tower-of-Babel polyglot language selection (C17, Rust, Zig, Go, TypeScript+Wasm, Lean 4, Python), unified AST/SCC/security/stub quality gates, and SHA-256 verified delivery receipts."
---

# APEX Master Coder — Polyglot Double-Helix Full-Cycle Mastercraft

`apex-master-coder` fuses **Humanized Pro-Code Mastercraft + 12-Stage Full-Cycle Execution** (`Strand A` + `Strand B`) with the **Tower of Babel Polyglot Engine** (`C17`, `Rust`, `Zig`, `Go`, `TypeScript + WebAssembly`, `Lean 4`, `Python`). It chooses the optimal compiled language for every workload, refuses stubs or mocks, enforces real AST/SCC/security/portability gates, and seals every delivery with a SHA-256 receipt.

## The Prime Directive

```
ENGINEER OPTIMAL POLYGLOT CODE, VERIFY WITH REAL E0 GATES, AND SHIP ZERO-STUB ARTIFACTS
```

No exceptions. No workarounds. No shortcuts.

## When to Use

**Required:**
- Building, refactoring, optimizing, or hardening production codebases, engines, CLIs, libraries, or polyglot systems.
- Choosing the optimal programming language floor per workload (`compute`, `crypto`, `concurrency`, `sandbox`, `web`, `formal`, `orchestration`).
- Running a unified pre-ship quality gate (AST complexity `<= 15`, type coverage, Tarjan SCC cycle check, native Go concurrent secret scan, security hardening, stub & hardcoded-path detection).
- Proving cross-language numerical/cryptographic parity and sealing a SHA-256 delivery receipt.

**Skip:**
- Purely informational questions that make no code or state changes.

## Double-Helix Architecture

- **Strand A — Polyglot Pro-Code Mastercraft:** Match every workload to its strongest native language (`C17`/`Rust`/`Zig` for hot numeric/physics/crypto loops, `Go` for concurrent I/O & fleet scanning, `TypeScript + .wasm` for portable sandboxes & web, `Lean 4` for formal invariants, `SQLite WAL` for durable state, `Python` for orchestration & universal fallback). Keep code concise, strictly typed, complexity `<= 15`, zero gratuitous comments, zero stubs, zero hardcoded user-home paths.
- **Strand B — Verifiable 12-Stage Full-Cycle Loop:** `01 Plan -> 02 Execute -> 03 Delegate/Swarm -> 04 Iterate -> 05 Complete -> 06 Test -> 07 Fix -> 08 Retest -> 09 Improve -> 10 Final Test -> 11 Deploy -> 12 Reward`. Every stage transitions on fresh E0 runtime evidence; an independent Advisor verifies before close.

## The Protocol

1. **Recon & Floor Selection (`inspect` / `recommend`):** Run `python3 scripts/run.py inspect <target>` and `recommend --workload <kind>` to probe live compilers, map repository structure, and pick the optimal compiled floor + portable fallback.
2. **Execute & Optimize:** Implement clean, idiomatic, non-stub code on the chosen floor(s). Cache native builds into `$HOME/.cache/apex-skills/bin` (never inside read-only deployed skill dirs).
3. **Unified Mastercraft Gate (`gate --strict`):** Run `python3 scripts/run.py gate <target> --strict` to enforce AST complexity `<= 15`, zero bare `except`, zero `eval`/`exec`, zero Tarjan SCC cycles, zero high-entropy/regex secrets (native Go 8-worker scanner with Python fallback), zero AST SQLi/`shell=True`/pickle issues, and zero `unimplemented!()` stubs or hardcoded paths.
4. **Cross-Language Parity Proof (`polyglot-prove`):** Run `python3 scripts/run.py polyglot-prove --orbit-days 30` when shipping numerical, cryptographic, or multi-language workloads to verify bit-level parity across all installed floors.
5. **Independent Advisor & Receipt (`ship-receipt`):** Have an independent Advisor re-run checks, seal a SHA-256 receipt in SQLite WAL via `ship-receipt`, commit, push, and record `reward`.

## Executable Commands (Portable, Native-First)

```bash
python3 scripts/run.py recommend --workload compute
python3 scripts/run.py recommend --workload concurrency
python3 scripts/run.py inspect <repo_path>
python3 scripts/run.py gate <target_path> --strict
python3 scripts/run.py polyglot-prove --orbit-days 30
python3 scripts/run.py ship-receipt --db ./delivery.db --target <target_path> --summary "Verified release"
```

## Polyglot Workload Routing Table

| Workload | Primary Native Floor | Portable Fallback | Optimization Target |
|---|---|---|---|
| `compute` | Zig (`-O ReleaseFast`) / C17 (`-O3`) / Rust (`-O`) | `apex_kernel.wasm` / Python `apex-runtime` | Symplectic orbits, FFT, FDTD, linear algebra |
| `crypto` | Rust (`-O`, pure `std`) / Go (`crypto/sha*`) | Python `hashlib` | FIPS 180-4 SHA-256/512, FRE 902 custody chains |
| `concurrency` | Go (goroutine worker pool) | Python `concurrent.futures` | Multi-repo audits, secret/entropy scanning, I/O |
| `sandbox` | WebAssembly (`wasm32-freestanding` `.wasm`) + TS | Python isolated subprocess | Zero-compiler cross-OS capability boundary |
| `web` | TypeScript (`node v24`) | Python static auditor | Bundle/byte audits, DOM/a11y, API ingress |
| `formal` | Lean 4 (`.lean` theorems) | Explicit `BLOCKED_TOOLCHAIN_MISSING` | Receipt monotonicity, invariant proofs |
| `orchestration` | Python 3 stdlib + SQLite WAL | Pure Python stdlib | Cross-floor dispatch, hybrid memory, MCP stdio |

## Cognitive Traps

| Rationalisation | Truth |
|---|---|
| "Python alone is fast enough for everything" | Use C17, Rust, Zig, or Go whenever a compiled floor is installed; keep Wasm/Python as the portable fallback. |
| "I will leave `unimplemented!()` or `TODO` stubs for later" | `gate --strict` blocks stubs; ship real, compiled, executed logic only. |
| "Unit tests pass with mocks, so we can ship" | Mock-only passes are green-light theater; run real binaries, real SQLite persistence, and real clean-room tests (E0). |
| "I reviewed my own edits thoroughly" | Self-review is not review; an independent Advisor must re-run checks before closing. |
| "Skipping the secret/hardening scan saves time" | `gate --strict` runs native Go 8-worker secret scanning and AST security checks in milliseconds. |

## Guardrails

**Never:**
- Ship stubs (`unimplemented!()`, `TODO: implement`), mocks masquerading as E0 proof, or hardcoded user-home paths.
- Skip independent Advisor verification before declaring production code complete.
- Write compiled binaries or caches inside read-only deployed skill directories.

**Always:**
- Match each workload to its optimal native floor with portable Wasm/Python fallback.
- Run `python3 scripts/run.py gate <target> --strict` and report fresh E0 outputs.
- Leave git working trees clean, tested, committed, and pushed.

## Connections

- `polyglot-rosetta`: provides the 7-floor Tower of Babel compiler detector, parity benchmarker, and zero-stub synthesizer.
- `apex-runtime`: provides native C17/Rust kernels and the pure-Python scientific/AST habit engine.
- `apex-architecture-foundry`: provides AST complexity, Tarjan SCC cycle detection, and polyglot repo mapping.
- `apex-cloud-security`: provides the native Go concurrent secret scanner and AST/Dockerfile hardening audit.
- `apex-orchestration-continuity`: provides SHA-256 SQLite WAL receipt ledgers, git continuity audits, and Lean 4 proofs.
- `godmode:completion-gate`: enforces fresh E0 evidence for every completion claim.
