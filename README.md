# apex-skills

Curated, self-contained agent skills for **Antigravity (`agy`)**, **Claude Code**, **OpenCode**, and **Codex**, built around evidence-gated engineering (`godmode-unified`), structured reasoning, dynamic context/memory, and estate integrations.

## Included Skills

| Skill | Purpose |
|---|---|
| `godmode-unified` | Evidence-gated engineering loop (`Define → Plan → Execute → Review → Ship → Learn`) with E0–E4 epistemic ladder and ARM64/proot device constraints |
| `github-gem-seeker` | Search GitHub for battle-tested open-source tools and libraries before writing custom code |
| `sequential-thinking` | Structured step-by-step reasoning with hypothesis testing, explicit revisions, and branching (pairs with `@modelcontextprotocol/server-sequential-thinking`) |
| `dynamic-context` | On-demand code slicing, 3-cycle iterative retrieval, compaction handoffs, and hybrid memory hydration (`apex-memory` + `opmemory`) |
| `apex-cloud-mesh` | Multi-cloud storage mesh across Google Drive, OneDrive, and Dropbox |
| `linkedin-suite` | LinkedIn integration via `linkedin-mcp` |
| `notion-workspace` | Notion workspace search, page markdown, and database integration via `notion-mcp-server` |
| `legal-forensics` | FRE 902(13)/(14) digital certification, evidence crosswalks, and litigation workflow helpers (`legal_sdk`) |

## Install

Clone and run the idempotent installer to copy self-contained skills (no symlinks) into all installed agent harnesses (`~/.agents/skills`, `~/.claude/skills`, `~/.codex/skills`, `~/.config/opencode/skills`, `~/.config/kilo/skills`, `~/.cursor/skills`, `~/.hermes/skills`, `~/.gemini/config/skills`):

```bash
git clone git@github.com:GlacierEQ/apex-skills.git
cd apex-skills
./install.sh
./install.sh --check
```

## Validate

```bash
python3 scripts/validate.py
```
