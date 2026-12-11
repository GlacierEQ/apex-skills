# apex-skills

Portable, zero-dependency, all-included executable skill pack and SHA-256 lockfile-synced plugin for **Antigravity (`agy`)**, **Claude Code**, **Codex**, **OpenCode**, **Kilo**, **Cursor**, and **Hermes**.

## Architecture

- **All-Included Portable Polyglot Engines (Native + WebAssembly + Python Fallback):** Bundles zero-external-dep **C17 (`-O3`), Rust (`-O`), Zig (`-O ReleaseFast`), Go (goroutine worker pool), TypeScript + portable 1.4 KiB WebAssembly (`apex_kernel.wasm`), Lean 4 formal proofs**, AND pure-Python stdlib engines (`apex_runtime`, `apex_memory`, `apex_cloud`, `legal_sdk`). Native binaries compile on-demand into `$HOME/.cache/apex-skills/bin` keyed by source SHA-256 so read-only skill dirs stay drift-free while delivering up to **263× speedup over Python**, with automatic Wasm/Python fallback on minimal hosts.
- **Polyglot Plugin Manifests:** `.antigravity-plugin/`, `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, `.opencode/`, and root `package.json`.
- **Progressive Disclosure:** `12` core skills (including `apex-master-coder`, `polyglot-rosetta`, `apex-runtime`, `apex-memory`, `apex-cloud-mesh`, `legal-forensics`) + `6` executable Domain Routers consolidating `35` upgraded playbooks under `references/<playbook>.md`.
- **SHA-256 Lockfile Sync (`scripts/sync.py`):** Copies real files (zero symlinks, ignores `__pycache__`), sets deployed targets read-only, and tracks tree digests in `$HOME/.config/apex-skills/skills.lock.json`.

## Included Skills (`19`)

| Skill | Executable Engine / Role |
|---|---|
| `apex-master-coder` | Unified flagship fusing double-helix 12-stage pro-code mastercraft + Tower-of-Babel polyglot floor routing (`recommend`, `inspect`, unified 5-part `gate --strict`, `polyglot-prove`, SHA-256 `ship-receipt`) |
| `polyglot-rosetta` | Tower of Babel multi-language detector, 7-floor native+Wasm benchmark (`C17`, `Rust`, `Zig`, `Go`, `TS+Wasm`, `Python`, `Lean 4`), and zero-stub compilable code synthesizer |
| `apex-runtime` | Native **C17** (`c17_numerics.c`) & **Rust** (`rust_physics_crypto.rs`) kernels + bundled `apex_runtime` CLI (FFT, Simplex, Dinic, Hull, DPLL SAT, Forest-Ruth symplectic, RK45, FDTD wave, ionic redox, NASA-7, Gibbs equilibrium, bi-temporal SQLite, AST gate) |
| `apex-memory` | Bundled `apex_memory` CLI + stdio MCP: SQLite WAL vector store, BM25+, weighted RRF, MMR, Hebbian synapse, KnowledgeGraph (shortest path, k-hop, PPR), SHA-256 shards |
| `apex-cloud-mesh` | Bundled `apex_cloud` CLI + MCP: multi-cloud read/write/copy/move/sync across Google Drive, OneDrive, Dropbox, Box + FRE 902 ingest |
| `legal-forensics` | Bundled `legal_sdk` CLI: FRE 902(13)/(14) dual-hash certs, 28-line pleadings, Bates, treble damages, docket/citation/assertion auditing, estate calendar |
| `apex-architecture-foundry` | Router (`8` playbooks) + `scripts/run.py`: AST complexity/typing audit, Tarjan SCC cycle detector, polyglot repo map |
| `apex-cloud-security` | Router (`4` playbooks) + `scripts/run.py`: Shannon-entropy secret scanner, AST SQLi/shell/pickle/Dockerfile hardening audit, self-heal checker |
| `apex-compute-web-growth` | Router (`6` playbooks) + `scripts/run.py`: real scientific benchmark suite (linked to `apex-runtime`), exact two-proportion Z-test + Wilson 95% CI, web bundle/a11y audit |
| `apex-legal-forensics-suite` | Router (`5` playbooks) + `scripts/run.py`: standalone FRE 902 manifest + delegated `legal_sdk` assertion, citation, damages, Bates, docket audits |
| `apex-orchestration-continuity` | Router (`10` playbooks) + `scripts/run.py`: SHA-256 SQLite WAL receipt ledger, multi-repo git continuity steward, hybrid memory bridge; Continuity Context store wiring |
| `juggernaut-jack` | Thin Continuity router → Context store harness docs + villaiage-workspace workflow; no transmit in executable |
| `apex-research-docs` | Router (`2` playbooks) + `scripts/run.py`: AST architectural codex generator, OpenAPI 3.1 route scanner, E0–E4 epistemic report auditor |
| `godmode-unified` | Evidence-gated engineering loop (`Define -> Plan -> Execute -> Review -> Ship -> Learn`) |
| `github-gem-seeker` | Search GitHub for proven open-source tools before writing custom code |
| `sequential-thinking` | Structured step-by-step reasoning, hypothesis testing, revisions, and branching |
| `dynamic-context` | On-demand slicing, 3-cycle retrieval, compaction handoffs, and hybrid memory hydration |
| `linkedin-suite` | LinkedIn integration via `linkedin-mcp` |
| `notion-workspace` | Notion workspace integration via `notion-mcp-server` |

## Install & Verify

```bash
git clone git@github.com:GlacierEQ/apex-skills.git
cd apex-skills
./install.sh --install-shims  # syncs all 19 skills + portable ~/.local/bin CLIs & apex-memory-mcp
./install.sh --check          # verifies 0 symlinks, 0 SHA-256 drift, read-only targets
./install.sh --doctor         # E0 post-transfer diagnostics (drift, shims, compilers, Wasm, MCP)
python3 scripts/validate.py
python3 scripts/check_sdk_parity.py
python3 -m unittest discover -s tests -p 'test_*.py' -v
```
