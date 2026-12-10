# APEX Omniversal Memory

## Mission

Large-scale cross-cloud semantic memory indexing across 291k+ files with subword n-gram vector spaces and dynamic Hebbian synaptic reinforcement.

## Compounding structure

- Required combos: `long-horizon-core`
- Conditional combos: `capability-readiness`, `cross-cloud-memory-synthesis`, `recon-and-map`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `omniversal-memory-matrix-result.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `omniversal-memory-matrix-result.md`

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

Produce `omniversal-memory-matrix-result.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.
