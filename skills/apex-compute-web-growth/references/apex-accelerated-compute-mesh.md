# APEX Accelerated Compute Mesh

## Mission

Hardware-accelerated machine learning control plane: coordinates neural network quantization on Apple Neural Engine, latent attention routing on DeepSeek MoE, and compiler graph execution across AWS Trainium and xAI Colossus superclusters.

## Compounding structure

- Required combos: `long-horizon-core`, `hardware-accelerated-inference`
- Conditional combos: `capability-readiness`, `polyglot-systems-verification`, `automation-control`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `ACCELERATED_COMPUTE_MISSION_RESULT.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `ACCELERATED_COMPUTE_MISSION_RESULT.md`

## Execution posture

- Mode: `execute_and_verify` (lift-up quality standard; never stall constructive work)
- Verification: `E0` fresh command output required before closing
- Pre-authorized actions: `read_repository`, `edit_and_fix_code`, `run_local_tests`, `run_portable_scripts`, `commit_verified_changes`, `emit_receipt`
- Human confirmation boundary: destructive irreversible deletes, unbudgeted spend, or unprompted external broadcasts
## Human control points

- `approve_production_release`
- `escalate_critical_anomalies`

## Executable commands (portable, zero-install)

Run directly from this skill directory with zero external packages (auto-links sibling bundled `apex-runtime` engine):

```bash
python3 scripts/run.py science-bench --orbit-days 30
python3 scripts/run.py ab-stats --a-conv 120 --a-total 1000 --b-conv 158 --b-total 1000
python3 scripts/run.py web-audit <web_dir>
```

## Output contract

Produce `ACCELERATED_COMPUTE_MISSION_RESULT.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.
