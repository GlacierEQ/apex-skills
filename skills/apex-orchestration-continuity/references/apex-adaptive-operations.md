# APEX Adaptive Operations

## Mission

Mission-wide coordination of observed signals, readiness, approved operational responses, guarded run records, feedback proposals, and recoverable state without implying automatic external execution.

## Compounding structure

- Required combos: `long-horizon-core`, `signal-to-decision-loop`
- Conditional combos: `capability-readiness`, `automation-control`, `guarded-automation-loop`, `evidence-to-evolution-loop`, `mission-aware-operating-loop`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. When the mission spans decisions, evidence, or resumption across time, activate `mission-aware-operating-loop` before selecting an operational response.
3. Execute required combos in deterministic dependency order.
4. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
5. Apply the loop's quality gate: observed is not verified, missing retrieval is not disproof, and contradiction remains visible.
6. Synthesize final mission deliverable `ADAPTIVE_OPERATIONS_MISSION_RECORD.md`.

## Mission-aware operating spine

When activated, the execution record carries:

```text
MISSION → CONTEXT → OPTIONS → IMPACT → ACTION → OUTCOME
                                      ↓
                         VERIFY → LEARN → STRENGTHEN ↺
```

The Combo supplies the decision-and-learning spine; this Mega owns adaptive-operations coordination. The resulting mission record must preserve the selected route, impact forecast, outcome state, evidence references, learnings, strengthening changes, and exact resumption point. It never authorizes external mutation by implication.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `ADAPTIVE_OPERATIONS_MISSION_RECORD.md`

## Execution posture

- Mode: `execute_and_verify` (lift-up quality standard; never stall constructive work)
- Verification: `E0` fresh command output required before closing
- Pre-authorized actions: `read_repository`, `edit_and_fix_code`, `run_local_tests`, `run_portable_scripts`, `commit_verified_changes`, `emit_receipt`
- Human confirmation boundary: destructive irreversible deletes, unbudgeted spend, or unprompted external broadcasts
## Human control points

- `approve_production_release`
- `escalate_critical_anomalies`

## Executable commands (portable, zero-install)

Run directly from this skill directory with zero external packages (auto-links sibling bundled `apex-memory` engine):

```bash
python3 scripts/run.py ledger-append --db ./mission.db --event-type VERIFY --actor advisor --payload "E0 pass"
python3 scripts/run.py ledger-verify --db ./mission.db
python3 scripts/run.py repo-audit <workspace_dir>
python3 scripts/run.py memory put --db ./memory.db --item-id m1 --text "Verified state" --tags e0
python3 scripts/run.py memory recall --db ./memory.db --text "verified state" --top-k 5
```

## Output contract

Produce `ADAPTIVE_OPERATIONS_MISSION_RECORD.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.
