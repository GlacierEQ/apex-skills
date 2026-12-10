# APEX Skills — Non-Diminution & Anti-Tamper Charter

This repository (`GlacierEQ/apex-skills`) is a production, zero-dependency polyglot skill pack (**18 skills**, native **C17 / Rust / Zig / Go / WebAssembly / TypeScript / Lean 4**, and pure-Python stdlib engines).

## Non-Negotiable Rules for All Agents & Contributors

1. **Zero Dumbing Down (Strict Non-Diminution):**
   - Never shrink, stub, simplify, or remove working executable scripts, native kernels (`c17_numerics.c`, `rust_physics_crypto.rs`, `zig_compute.zig`, `go_scanner.go`, `apex_kernel.wasm`, `wasm_runner.mjs`, `receipt_invariants.lean`), or bundled SDK engines (`apex_runtime`, `apex_memory`, `apex_cloud`, `legal_sdk`).
   - `scripts/baseline.json` ratchets minimum line counts, native artifact sizes, and minimum test counts upward only. Never hand-edit `scripts/baseline.json` downward.
2. **Zero Blind Regex Redaction or Slop:**
   - Never run automated find-and-replace sweeps that create `CASE-CASE-REDACTED`, broken `"/workspace/..."` paths, `unimplemented!()` stubs, or `TODO: implement` placeholders.
   - Never re-introduce `Mode: read_only` handcuffs into `skills/*/references/*.md`.
3. **Zero Hook / Gate Bypass:**
   - Never run `git commit --no-verify` or `git push --no-verify`.
   - Every commit must pass `githooks/pre-commit` (`scripts/validate.py` + `apex-master-coder gate --strict`).
   - Every push must pass `githooks/pre-push` (`scripts/validate.py` + full `tests/test_smoke.py` E0 suite).
4. **Zero Hardcoded Host Paths & Zero Third-Party Python Dependencies:**
   - Every Python script under `skills/` must remain 100% Python stdlib with zero external `pip` requirements.
   - Never write compiled binaries into deployed skill folders; always cache native builds in `$XDG_CACHE_HOME/apex-skills/bin` or `$HOME/.cache/apex-skills/bin`.
5. **E0 Verification Required Before Closing:**
   - Every change requires fresh E0 output from `python3 scripts/validate.py`, `python3 -m unittest discover -s tests -p 'test_*.py' -v`, and `./install.sh --check`.
