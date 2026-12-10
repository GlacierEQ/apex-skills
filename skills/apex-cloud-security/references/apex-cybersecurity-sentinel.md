# APEX Cybersecurity Sentinel

## Mission

Autonomous enterprise cybersecurity defense, red-team penetration modeling, privilege escalation detection, and zero-trust perimeter auditing.

## Compounding structure

- Required combos: `long-horizon-core`, `cybersecurity-threat-analysis`, `secure-service-deployment`
- Conditional combos: `capability-readiness`, `epistemic-verification-chain`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `CYBERSECURITY_SENTINEL_RECORD.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `CYBERSECURITY_SENTINEL_RECORD.md`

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
python3 scripts/run.py secret-scan <target_path> --strict
python3 scripts/run.py hardening-audit <target_path> --strict
python3 scripts/run.py self-heal-check <target_path>
```

## Output contract

Produce `CYBERSECURITY_SENTINEL_RECORD.md` upon mission completion.

## Local validation

Full threat simulation verifies zero privilege escalation vulnerabilities and produces cryptographically hashed audit receipts.

## Non-goals

Live destructive intrusion against unowned infrastructure or unapproved production mutations
