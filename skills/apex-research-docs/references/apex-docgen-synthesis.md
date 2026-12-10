# Apex DocGen Synthesis

## Mission

Living architectural codex generation, AST docstring extraction, and OpenAPI contract synthesis.

## Compounding structure

- Required combos: `long-horizon-core`, `architectural-refactoring-engine`
- Conditional combos: `capability-readiness`, `frontier-orbit-synthesis`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `DOCGEN_SYNTHESIS_MISSION_RECORD.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `DOCGEN_SYNTHESIS_MISSION_RECORD.md`

## Execution posture

- Mode: `execute_and_verify` (lift-up quality standard; never stall constructive work)
- Verification: `E0` fresh command output required before closing
- Pre-authorized actions: `read_repository`, `edit_and_fix_code`, `run_local_tests`, `run_portable_scripts`, `commit_verified_changes`, `emit_receipt`
- Human confirmation boundary: destructive irreversible deletes, unbudgeted spend, or unprompted external broadcasts
## Human control points

- `approve_production_release`
- `escalate_critical_anomalies`

## Executable commands (portable, zero-install)

Run directly from this skill directory with zero external packages:

```bash
python3 scripts/run.py docgen <python_src_dir> --out CODEX.md
python3 scripts/run.py openapi-scan <python_src_dir>
python3 scripts/run.py epistemic-audit <report.md> --strict
```

## Output contract

Produce `DOCGEN_SYNTHESIS_MISSION_RECORD.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.
