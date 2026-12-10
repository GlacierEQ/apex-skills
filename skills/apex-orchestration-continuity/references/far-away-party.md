# Far Away Party

## Mission

Conditional selection of Compounding Combo Skills, durable state, phase gates, safe resumption, and evidence-backed integration across a long-horizon mission.

## Compounding structure

- Required combos: `long-horizon-core`
- Conditional combos: `capability-readiness`, `signal-to-decision-loop`, `mission-aware-operating-loop`, `guarded-automation-loop`, `evidence-to-evolution-loop`, `recon-and-map`, `skill-forge`, `automation-control`

## Execution protocol

1. Initialize `MISSION.md` through `HANDOFF.md` in the active execution workspace.
2. Execute required combos in deterministic dependency order.
3. Validate all intermediate evidence hashes and record telemetry in `EVIDENCE.md`.
4. Synthesize final mission deliverable `evidence-backed-mission-result.md`.

## Durable state files

- `MISSION.md`
- `ROADMAP.md`
- `EVIDENCE.md`
- `CONTEXT.md`
- `HANDOFF.md`
- `evidence-backed-mission-result.md`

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

Produce `evidence-backed-mission-result.md` upon mission completion.

## Local validation

100% test assertions and receipts verify.

## Non-goals

Unbounded external state mutations.

## Source-Preserving Mission Invariants — 2026-08-31

1. **Original sources outrank compaction.** Durable state files summarize mission state; they never supersede original evidence, journal text, prior source assertions, or provenance.
2. **Source state and truth state are separate.** "Not reopened this pass" may be recorded as a source-access state but must not be converted into "false," "weak," "quarantined," or "removed."
3. **Journal preservation.** When chat/export history functions as a regularly kept journal, preserve original wording, timestamp/order, speaker, path, and context; analyses are overlays.
4. **Alias expansion.** Name/OCR variants widen search. Identity resolution uses event/source continuity; same-name unrelated matters remain separate until linkage is proved.
5. **Contradictions become work.** Preserve both sides and create a discriminating-evidence task.
6. **No premature mission close.** A mission does not close while a materially executable route remains, unless the mission boundary expressly excludes it.
7. **Legal lifecycle projection.** For full-case missions, route from evidence recovery through pleadings, exhibits, discovery, hearing, enforcement, and post-ruling preservation while keeping filing/service as separately receipted external acts.
8. **User-authorized durable writes are additive by default.** Prefer new ledgers/overlays/history records to destructive replacement of source-bearing files.

## Hidden Caveat Routing

**Mandatory conditional Skill:** `hidden-caveat-detector`

Activate when the mission involves:
- legal allegations or pleadings;
- evidence or source records;
- regularly kept journals/chat exports;
- operator firsthand facts;
- source compaction/summarization;
- contradiction resolution;
- durable status changes;
- mission closure with unresolved proof.

The Skill audits semantic effect, not keywords. Its output `HIDDEN_CAVEAT_AUDIT.md` becomes gate evidence for the affected phase.
