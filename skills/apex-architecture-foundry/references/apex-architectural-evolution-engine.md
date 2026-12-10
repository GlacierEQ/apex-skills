# APEX Architectural Evolution Engine

## Mission

Continuous autonomous codebase modernization: diagnoses architectural bottlenecks, designs formal Architecture Decision Records, conducts clean refactoring with AST self-healing, and enforces Google Senior Staff engineering invariants across the estate.

## Compounding structure

- Required combos: `long-horizon-core`, `architectural-refactoring-engine`
- Conditional combos: `capability-readiness`, `closed-loop-code-repair`, `upstream-fork-harmonization`, `recon-and-map`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `ARCHITECTURAL_EVOLUTION_MISSION_RESULT.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `ARCHITECTURAL_EVOLUTION_MISSION_RESULT.md`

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
python3 scripts/run.py ast-audit <target_path> --max-complexity 15 --strict
python3 scripts/run.py dep-graph <python_src_dir> --fail-on-cycles
python3 scripts/run.py polyglot-map <repo_dir>
```

## Output contract

Produce `ARCHITECTURAL_EVOLUTION_MISSION_RESULT.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.
