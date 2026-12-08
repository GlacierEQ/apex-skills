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

Clone and symlink any skill into `~/.agents/skills/`:

```bash
git clone git@github.com:GlacierEQ/apex-skills.git
for s in apex-skills/skills/*; do
  ln -sfn "$(realpath "$s")" "$HOME/.agents/skills/$(basename "$s")"
done
```

## Validate

```bash
python3 scripts/validate.py
```
