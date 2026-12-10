# APEX Forensic Litigation Sentinel

## Mission

Autonomous legal prosecution and investigative warfare: dissects judicial dockets, aligns minute-by-minute transcripts against official records, detects 39-second impossibilities, and outputs verified impeachment traps for state and federal courts.

## Compounding structure

- Required combos: `long-horizon-core`, `forensic-docket-intelligence`
- Conditional combos: `capability-readiness`, `court-evidence-compiler`, `voice-evidence-authenticator`, `automation-control`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `FORENSIC_LITIGATION_SENTINEL_RECORD.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `FORENSIC_LITIGATION_SENTINEL_RECORD.md`

## Execution posture

- Mode: `execute_and_verify` (lift-up quality standard; never stall constructive work)
- Verification: `E0` fresh command output required before closing
- Pre-authorized actions: `read_repository`, `edit_and_fix_code`, `run_local_tests`, `run_portable_scripts`, `commit_verified_changes`, `emit_receipt`
- Human confirmation boundary: destructive irreversible deletes, unbudgeted spend, or unprompted external broadcasts
## Human control points

- `approve_production_release`
- `escalate_critical_anomalies`

## Executable commands (portable, zero-install)

Run directly from this skill directory with zero external packages (auto-links sibling bundled `legal-forensics` engine):

```bash
python3 scripts/run.py fre902 <file1> --case FEDERAL-CIVIL-ACTION
python3 scripts/run.py assertion-audit --text "Defendant committed wire fraud." --json
python3 scripts/run.py citations <filing.md> --json
python3 scripts/run.py damages --economic 100000 --treble --json
python3 scripts/run.py bates --pages 25 --prefix PLTF
```

## Output contract

Produce `FORENSIC_LITIGATION_SENTINEL_RECORD.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.
