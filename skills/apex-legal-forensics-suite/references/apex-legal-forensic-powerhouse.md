# Apex Legal Forensic Powerhouse

## Mission

Autonomous legal warfare and electronic cyber forensics command center enforcing FRE 902(13)/(14)-mapped, jurisdiction-neutral manifests.

## Compounding structure

- Required combos: `long-horizon-core`, `forensic-docket-intelligence`, `court-evidence-compiler`
- Conditional combos: `capability-readiness`, `voice-evidence-authenticator`, `epistemic-verification-chain`, `evidence-to-evolution-loop`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `LEGAL_FORENSIC_POWERHOUSE_RECORD.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `LEGAL_FORENSIC_POWERHOUSE_RECORD.md`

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

Produce `LEGAL_FORENSIC_POWERHOUSE_RECORD.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.

## Rewiring note — 2026-09-03

Compounding routes corrected from generic operating loops (`guarded-automation-loop`, `signal-to-decision-loop`) to the legal-forensic chain (`forensic-docket-intelligence`, `court-evidence-compiler`; conditional `voice-evidence-authenticator`, `epistemic-verification-chain`). The generic loops remain available to other megas; this mission's name now matches its actual route set. The matching registry edit executes through `scripts/casebuilding_activation.py --apply`; see `governance/decision-records/DR-2026-09-03-deep-casebuilding-activation.md`.
