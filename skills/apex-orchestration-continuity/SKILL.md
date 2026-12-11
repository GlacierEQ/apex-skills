---
name: apex-orchestration-continuity
description: "Use when orchestrating multi-lane missions, preserving repository/branch continuity, harmonizing forks, managing omniversal memory, or resuming long-horizon state."
---

# APEX Orchestration & Continuity Router

Use when orchestrating multi-lane missions, preserving repository/branch continuity, harmonizing forks, managing omniversal memory, or resuming long-horizon state. **Use standards to lift every deliverable to verified excellence—never to stall progress behind red tape.**

## The Prime Directive

```
AMPLIFY CONTINUITY, RECOVER LOST QUALITY, AND SHIP CLEAN BRANCHES
```

No exceptions. No workarounds. No shortcuts.

## When to Use

**Required:**
- The task matches one of the 10 specialist playbooks in the routing table below.
- You want to elevate a codebase, pipeline, or artifact to real end-to-end execution, clean tests, and verified shipping.

**Skip:**
- Trivial single-line edits that do not need a specialist playbook.

## The Protocol

1. **Select the matching playbook** from the routing table below.
2. **Read `references/<playbook>.md`** to load its domain mechanisms, state artifacts, and verification criteria.
3. **Amplify and execute forward:** fix failing checks, recover missing functionality, and elevate quality in-turn rather than halting on minor obstacles.
4. **Verify and ship:** run real tests/probes (`E0`), commit passing work, and record durable handoff state.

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

## Executable Toolkit (Portable, Zero-Install)

Run directly from this skill directory with zero external packages (auto-links sibling bundled `apex-memory` engine):

```bash
python3 scripts/run.py ledger-append --db ./mission.db --event-type VERIFY --actor advisor --payload "E0 pass"
python3 scripts/run.py ledger-project --db ./mission.db --projection-key eval-v1:case-42 --event-type EVAL_TERMINAL --actor worker --payload "verified result"
python3 scripts/run.py ledger-verify --db ./mission.db
python3 scripts/run.py repo-audit <workspace_dir>
python3 scripts/run.py memory put --db ./memory.db --item-id m1 --text "Verified state" --tags e0
python3 scripts/run.py memory recall --db ./memory.db --text "verified state" --top-k 5
```

For retryable terminal events, use a stable, workload-scoped projection key and identical event type, actor and payload. The first call appends a receipt and mapping atomically; subsequent calls replay the same hash. Conflicting reuse fails without appending. Existing unkeyed receipts are unchanged. Chain verification checks integrity, not completeness against a workload manifest.

## Cognitive Traps

| Rationalisation | Truth |
|---|---|
| "A failing check means I should stop and report a blocker" | A failing check is a signal to diagnose, repair, and lift the system to green. |
| "I can execute from the router summary without reading the reference" | Read `references/<playbook>.md` for the domain's exact mechanisms and quality bar. |
| "I should load all playbooks in this domain at once" | Progressive disclosure keeps context sharp; load only the selected playbook. |
| "Governance means adding extra approval pauses" | Constructive engineering fixes, tests, and commits are pre-authorized; reserve pauses for destructive or external actions. |
| "Green mocks mean the system works" | Elevate every critical path to real end-to-end verification (`E0`). |

## Guardrails

**Never:**
- Use rules or gates as an excuse to stall constructive engineering or leave broken code unfixed.
- Load multiple unrelated playbook references into context simultaneously.

**Always:**
- Treat quality gates as lift-up mechanisms: measure, repair, test, and ship.
- Read the exact `references/<playbook>.md` file before execution and verify with fresh `E0` output.

## Connections

- `godmode:grounding`: verify every factual claim against primary sources.
- `godmode:completion-gate`: require fresh `E0` output before closing.
- `dynamic-context`: keep context bounded via on-demand reference loading.
- `sequential-thinking`: decompose complex multi-step decisions.
