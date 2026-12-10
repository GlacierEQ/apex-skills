# APEX Capability Foundry

## Mission

A controlled mission sequence that converts repeated evidence into a reusable, governed capability increment with repository, registry, validation, release, and recovery evidence.

## Compounding structure

- Required combos: `long-horizon-core`, `evidence-to-evolution-loop`, `skill-forge`
- Conditional combos: `capability-readiness`, `recon-and-map`, `signal-to-decision-loop`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `CAPABILITY_FOUNDRY_MISSION_RECORD.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `CAPABILITY_FOUNDRY_MISSION_RECORD.md`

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

Produce `CAPABILITY_FOUNDRY_MISSION_RECORD.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.
