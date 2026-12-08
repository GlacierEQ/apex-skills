# apex-skills

Polyglot native plugin and SHA-256 lockfile-synced skill pack for **Antigravity (`agy`)**, **Claude Code**, **Codex**, **OpenCode**, **Kilo**, **Cursor**, and **Hermes**.

## Architecture

- **Polyglot Plugin Manifests:** `.antigravity-plugin/`, `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, `.opencode/`, and root `plugin.json`.
- **Portable MCP Config:** `mcp_config.json` mounts `mcp-server-sequential-thinking` and `apex-memory-mcp` via `$PATH` with zero hardcoded paths.
- **Progressive Disclosure:** `8` core skills + `6` Domain Routers consolidating `35` full `MEGA.md` playbooks under `references/<playbook>.md` (loaded on demand).
- **SHA-256 Sync (`scripts/sync.py`):** Copies real files (zero symlinks) and tracks tree digests in `$HOME/.config/apex-skills/skills.lock.json` to prevent silent drift.

## Included Skills (`14`)

| Skill | Role |
|---|---|
| `godmode-unified` | Evidence-gated engineering loop (`Define -> Plan -> Execute -> Review -> Ship -> Learn`) |
| `github-gem-seeker` | Search GitHub for proven open-source tools before writing custom code |
| `sequential-thinking` | Structured step-by-step reasoning, hypothesis testing, revisions, and branching |
| `dynamic-context` | On-demand slicing, 3-cycle retrieval, compaction handoffs, and hybrid memory hydration |
| `apex-cloud-mesh` | Multi-cloud storage mesh across Google Drive, OneDrive, and Dropbox |
| `linkedin-suite` | LinkedIn integration via `linkedin-mcp` |
| `notion-workspace` | Notion workspace integration via `notion-mcp-server` |
| `legal-forensics` | FRE 902(13)/(14) digital certification and litigation workflow helpers (`legal_sdk`) |
| `apex-architecture-foundry` | Router for `8` architecture, refactoring, foundry, and polyglot playbooks |
| `apex-orchestration-continuity` | Router for `10` orchestration, continuity, fork, and memory playbooks |
| `apex-research-docs` | Router for `apex-max-research-engine` and `apex-docgen-synthesis` |
| `apex-legal-forensics-suite` | Router for `5` legal, docket, and voice forensics playbooks |
| `apex-cloud-security` | Router for `4` backend, cloud foundry, cybersecurity, and self-healing playbooks |
| `apex-compute-web-growth` | Router for `6` compute mesh, aerospace, web, and growth playbooks |

## Install & Verify

```bash
git clone git@github.com:GlacierEQ/apex-skills.git
cd apex-skills
./install.sh          # syncs all 14 skills and writes skills.lock.json
./install.sh --check  # verifies 0 symlinks and 0 SHA-256 drift
python3 scripts/validate.py
```
