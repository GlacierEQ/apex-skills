---
name: apex-architecture-foundry
description: "Use when designing multi-agent architectures, refactoring codebases, building agent foundries, running polyglot IPC, or executing full-lifecycle software engineering."
---

# APEX Architecture & Foundry Router

Use when designing multi-agent architectures, refactoring codebases, building agent foundries, running polyglot IPC, or executing full-lifecycle software engineering. **Load only the specific playbook reference needed for the active task rather than bloating context with unrelated playbooks.**

## The Prime Directive

```
ROUTE TO THE EXACT FOUNDRY PLAYBOOK AND ENFORCE FAIL-CLOSED EVIDENCE
```

No exceptions. No workarounds. No shortcuts.

## When to Use

**Required:**
- The task matches one of the 8 specialist playbooks in the routing table below.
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
| `apex-agent-architect-core` | End-to-end AI agent design, multi-agent mesh topology synthesis, dynamic tool generation, bounded fan-out, and contra... | Produce `AGENT_ARCHITECT_RECORD.md` upon mission completion. | [references/apex-agent-architect-core.md](references/apex-agent-architect-core.md) |
| `apex-architectural-evolution-engine` | Continuous autonomous codebase modernization: diagnoses architectural bottlenecks, designs formal Architecture Decisi... | Produce `ARCHITECTURAL_EVOLUTION_MISSION_RESULT.md` upon missi... | [references/apex-architectural-evolution-engine.md](references/apex-architectural-evolution-engine.md) |
| `apex-autonomous-agent-foundry` | End-to-end agent manufacturing mission control: orchestrates multi-agent system architecture, persistent memory topol... | Produce `AGENT_FOUNDRY_MISSION_RESULT.md` upon mission complet... | [references/apex-autonomous-agent-foundry.md](references/apex-autonomous-agent-foundry.md) |
| `apex-autonomous-software-engineering` | Orchestrates the entire software engineering lifecycle across architecture mapping, syntax-aware refactoring, automat... | Produce `AUTONOMOUS_ENGINEERING_MISSION_RESULT.md` upon missio... | [references/apex-autonomous-software-engineering.md](references/apex-autonomous-software-engineering.md) |
| `apex-capability-foundry` | A controlled mission sequence that converts repeated evidence into a reusable, governed capability increment with rep... | Produce `CAPABILITY_FOUNDRY_MISSION_RECORD.md` upon mission co... | [references/apex-capability-foundry.md](references/apex-capability-foundry.md) |
| `apex-genius-mastery` | Forge, validate, and receipt Genius entities through the Genius-Mastery kernel with a live mind chassis: 6-tier epist... | Produce `GENIUS_MASTERY_MISSION_RESULT.md` upon mission comple... | [references/apex-genius-mastery.md](references/apex-genius-mastery.md) |
| `apex-polyglot-rosetta` | Multi-language systems compilation, translation, zero-copy IPC integration, and formal truth verification across 51 T... | Produce `polyglot-systems-result.md` upon mission completion. | [references/apex-polyglot-rosetta.md](references/apex-polyglot-rosetta.md) |
| `apex-strong-smart-execution-engine` | apex-strong-smart-execution-engine | `HANDOFF.md` | [references/apex-strong-smart-execution-engine.md](references/apex-strong-smart-execution-engine.md) |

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
