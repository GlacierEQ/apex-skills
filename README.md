# apex-skills

Portable, zero-dependency, all-included executable skill pack and SHA-256 lockfile-synced plugin for **Antigravity (`agy`)**, **Claude Code**, **Codex**, **OpenCode**, **Kilo**, **Cursor**, and **Hermes**.

## Architecture

- **All-Included Portable Engines (Zero External Dependencies):** Bundles pure-Python stdlib engines (`apex_runtime`, `apex_memory`, `apex_cloud`, `legal_sdk`) plus standalone executable toolkits (`scripts/run.py`) inside all 6 domain routers. Copy `skills/` to any Linux, macOS, Android PRoot, or CI host and execute immediately with Python 3 — zero `pip` installs, zero hardcoded paths, zero symlinks.
- **Polyglot Plugin Manifests:** `.antigravity-plugin/`, `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, `.opencode/`, and root `package.json`.
- **Progressive Disclosure:** `10` core skills (including bundled executable `apex-runtime`, `apex-memory`, `apex-cloud-mesh`, `legal-forensics`) + `6` executable Domain Routers consolidating `35` upgraded playbooks under `references/<playbook>.md`.
- **SHA-256 Lockfile Sync (`scripts/sync.py`):** Copies real files (zero symlinks, ignores `__pycache__`), sets deployed targets read-only, and tracks tree digests in `$HOME/.config/apex-skills/skills.lock.json`.

## Included Skills (`16`)

| Skill | Executable Engine / Role |
|---|---|
| `apex-runtime` | Bundled `apex_runtime` CLI: FFT, Simplex, Dinic Flow, Hull, DPLL SAT, LU/Brentq, Forest-Ruth 4th-order symplectic orbits, RK45, 1D Wave FDTD, ionic redox stoichiometry, NASA-7 GRI-Mech 3.0, Gibbs equilibrium, bi-temporal SQLite memory, AST habit gate |
| `apex-memory` | Bundled `apex_memory` CLI + stdio MCP: SQLite WAL vector store, BM25+, weighted RRF, MMR, Hebbian synapse, KnowledgeGraph (shortest path, k-hop, PPR), SHA-256 shards |
| `apex-cloud-mesh` | Bundled `apex_cloud` CLI + MCP: multi-cloud read/write/copy/move/sync across Google Drive, OneDrive, Dropbox, Box + FRE 902 ingest |
| `legal-forensics` | Bundled `legal_sdk` CLI: FRE 902(13)/(14) dual-hash certs, 28-line pleadings, Bates, treble damages, docket/citation/assertion auditing, estate calendar |
| `apex-architecture-foundry` | Router (`8` playbooks) + `scripts/run.py`: AST complexity/typing audit, Tarjan SCC cycle detector, polyglot repo map |
| `apex-cloud-security` | Router (`4` playbooks) + `scripts/run.py`: Shannon-entropy secret scanner, AST SQLi/shell/pickle/Dockerfile hardening audit, self-heal checker |
| `apex-compute-web-growth` | Router (`6` playbooks) + `scripts/run.py`: real scientific benchmark suite (linked to `apex-runtime`), exact two-proportion Z-test + Wilson 95% CI, web bundle/a11y audit |
| `apex-legal-forensics-suite` | Router (`5` playbooks) + `scripts/run.py`: standalone FRE 902 manifest + delegated `legal_sdk` assertion, citation, damages, Bates, docket audits |
| `apex-orchestration-continuity` | Router (`10` playbooks) + `scripts/run.py`: SHA-256 SQLite WAL receipt ledger, multi-repo git continuity steward, hybrid memory bridge |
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
./install.sh          # syncs all 16 skills and writes skills.lock.json
./install.sh --check  # verifies 0 symlinks, 0 SHA-256 drift, read-only targets
python3 scripts/validate.py
python3 -m unittest discover -s tests -p 'test_*.py' -v
```
