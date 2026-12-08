---
name: apex-research-docs
description: "Use when running deep multi-source research with contradiction probes and Diamond review, or generating living architectural documentation and OpenAPI specs."
---

# APEX Research & Documentation Router

Use when running deep multi-source research with contradiction probes and Diamond review, or generating living architectural documentation and OpenAPI specs. **Load only the specific playbook reference needed for the active task rather than bloating context with unrelated playbooks.**

## The Prime Directive

```
BIND EVERY CLAIM TO PRIMARY SOURCES AND CONTRADICTION PROBES
```

No exceptions. No workarounds. No shortcuts.

## When to Use

**Required:**
- The task matches one of the 2 specialist playbooks in the routing table below.
- You need fail-closed cognitive firewall rules, durable state files (`MISSION.md`, `EVIDENCE.md`, `HANDOFF.md`), and explicit output contracts.

**Skip:**
- Trivial single-file edits that do not require multi-stage mission tracking.

## The Protocol

1. **Select one playbook** from the routing table below based on the user's objective.
2. **Read its reference file** (`references/<playbook>.md`) before executing so you load its exact protocol, combos, durable state files, and cognitive firewall.
3. **Execute fail-closed:** honor all human control points and record every verification artifact (`E0/E2`) in `EVIDENCE.md`.
4. **Emit the output contract** named by the selected playbook and persist resume state in `HANDOFF.md`.

## Playbook Routing Table

| Playbook | Scope | Output Contract | Reference |
|---|---|---|---|
| `apex-max-research-engine` | Turn ordinary questions, strategic investigations, legal/evidentiary analysis, technical reconnaissance, and formal d... | Produce `MAX_RESEARCH_MISSION_RESULT.md` containing Executive... | [references/apex-max-research-engine.md](references/apex-max-research-engine.md) |
| `apex-docgen-synthesis` | Living architectural codex generation, AST docstring extraction, and OpenAPI contract synthesis. | Produce `DOCGEN_SYNTHESIS_MISSION_RECORD.md` upon mission comp... | [references/apex-docgen-synthesis.md](references/apex-docgen-synthesis.md) |

## Cognitive Traps

| Rationalisation | Truth |
|---|---|
| "I can execute from the router summary without reading the reference" | The router only picks the lane; read `references/<playbook>.md` for the exact firewall and output contract. |
| "I should load all playbooks in this domain at once" | Progressive disclosure keeps context lean; read only the selected playbook. |
| "I can skip durable state files for speed" | Skipping `MISSION.md`, `EVIDENCE.md`, and `HANDOFF.md` breaks continuity. |
| "I can bypass read-only firewall rules to finish faster" | Forbidden mutations require explicit human control-point approval. |
| "Unresolved contradictions can be smoothed over" | Preserve dissent and conflicts until primary evidence settles them. |

## Guardrails

**Never:**
- Load multiple unrelated playbook references into context simultaneously.
- Bypass the selected playbook's cognitive firewall or skip its local validation gate.

**Always:**
- Read the exact `references/<playbook>.md` file before execution.
- Hand off to `godmode:completion-gate` with fresh `E0` evidence before closing.

## Connections

- `godmode:grounding`: verify every factual claim against primary sources.
- `godmode:completion-gate`: require fresh `E0` output before declaring done.
- `dynamic-context`: keep context bounded via on-demand reference loading.
- `sequential-thinking`: decompose complex multi-step decisions.
