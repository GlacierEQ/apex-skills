---
name: apex-orchestration-continuity
description: "Use when orchestrating multi-lane missions, preserving repository/branch continuity, harmonizing forks, managing omniversal memory, or resuming long-horizon state."
---

# APEX Orchestration & Continuity Router

Use when orchestrating multi-lane missions, preserving repository/branch continuity, harmonizing forks, managing omniversal memory, or resuming long-horizon state. **Load only the specific playbook reference needed for the active task rather than bloating context with unrelated playbooks.**

## The Prime Directive

```
PRESERVE CONTINUITY, ROUTE BY LANE, AND NEVER FLATTEN DISSENT
```

No exceptions. No workarounds. No shortcuts.

## When to Use

**Required:**
- The task matches one of the 10 specialist playbooks in the routing table below.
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
| `apex-orchestrator-mesh` | End-to-end mission system for the Holographic Mesh Orchestrator. Routes user mandates through the six-stage lifecycle... | Produce `delivery.json` conforming to `apex-orchestration/sche... | [references/apex-orchestrator-mesh.md](references/apex-orchestrator-mesh.md) |
| `apex-always-on-core` | Continuous always-on cognitive foundation fusing sequential thinking, context compaction, dialectic swarm consensus,... | Produce `ALWAYS_ON_CORE_MISSION_RESULT.md` upon mission comple... | [references/apex-always-on-core.md](references/apex-always-on-core.md) |
| `apex-adaptive-operations` | Mission-wide coordination of observed signals, readiness, approved operational responses, guarded run records, feedba... | Produce `ADAPTIVE_OPERATIONS_MISSION_RECORD.md` upon mission c... | [references/apex-adaptive-operations.md](references/apex-adaptive-operations.md) |
| `apex-safe-change-orchestrator` | Cross-Combo control of repository scope, route admission, decision evidence, bounded repair or change execution, veri... | Produce `SAFE_CHANGE_MISSION_RECORD.md` upon mission completion. | [references/apex-safe-change-orchestrator.md](references/apex-safe-change-orchestrator.md) |
| `apex-repository-continuity-steward` | Coordinate evidence-backed continuity across a repository estate when branch families, pull-request lifecycles, upstr... | Produce `REPOSITORY_CONTINUITY_STEWARD_RECORD.md` containing:... | [references/apex-repository-continuity-steward.md](references/apex-repository-continuity-steward.md) |
| `apex-dev-fork-orchestrator` | Automated weekly synchronization, overlay layer shielding, and regression test gatekeeping across all 513 repository... | Produce `dev-fork-orchestration-result.md` upon mission comple... | [references/apex-dev-fork-orchestrator.md](references/apex-dev-fork-orchestrator.md) |
| `apex-fleet-harmonizer` | Long-horizon batch coordination, cross-repository state tracking, regression gating, automated rollbacks, and lossles... | Produce `fleet-harmonization-mission-result.md` upon mission c... | [references/apex-fleet-harmonizer.md](references/apex-fleet-harmonizer.md) |
| `apex-omniversal-memory` | Large-scale cross-cloud semantic memory indexing across 291k+ files with subword n-gram vector spaces and dynamic Heb... | Produce `omniversal-memory-matrix-result.md` upon mission comp... | [references/apex-omniversal-memory.md](references/apex-omniversal-memory.md) |
| `apex-sovereign-runtime` | Unified control plane for native desktop embodiment, stacked multi-connector pipelines, automated self-healing, and a... | Produce `sovereign-runtime-mission-result.md` upon mission com... | [references/apex-sovereign-runtime.md](references/apex-sovereign-runtime.md) |
| `far-away-party` | Conditional selection of Compounding Combo Skills, durable state, phase gates, safe resumption, and evidence-backed i... | Produce `evidence-backed-mission-result.md` upon mission compl... | [references/far-away-party.md](references/far-away-party.md) |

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
