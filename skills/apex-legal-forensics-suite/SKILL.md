---
name: apex-legal-forensics-suite
description: "Use when organizing case meshes, dissecting dockets and transcripts, certifying FRE 902 digital/audio forensics, or coordinating litigation evidence workflows."
---

# APEX Legal & Evidentiary Forensics Router

Use when organizing case meshes, dissecting dockets and transcripts, certifying FRE 902 digital/audio forensics, or coordinating litigation evidence workflows. **Load only the specific playbook reference needed for the active task rather than bloating context with unrelated playbooks.**

## The Prime Directive

```
PRESERVE PROVENANCE, CHAIN OF CUSTODY, AND ATTORNEY AUTHORITY
```

No exceptions. No workarounds. No shortcuts.

## When to Use

**Required:**
- The task matches one of the 5 specialist playbooks in the routing table below.
- You need fail-closed cognitive firewall rules, durable state files (`MISSION.md`, `EVIDENCE.md`, `HANDOFF.md`), and explicit output contracts.

**Skip:**
- Trivial single-file edits that do not require multi-stage mission tracking.

## The Protocol

1. **Select one playbook** from the routing table below based on the user's objective.
2. **Read its reference file** (`references/<playbook>.md`) before executing so you load its exact protocol, combos, durable state files, and cognitive firewall.
3. **Execute fail-closed:** honor all human control points and record every verification artifact (`E0/E2`) in `EVIDENCE.md`.
4. **Emit the output contract** named by the selected playbook and persist resume state in `HANDOFF.md`.

## Playbook Routing Table

| Playbook | Scope | Output Contract | Reference |
|---|---|---|---|
| `apex-casebuild-mesh` | Continuously organize a legal matter across repositories, cloud evidence stores, review systems, and task surfaces in... | Produce `CASEBUILD_MESH_MISSION_RESULT.md` with verified state... | [references/apex-casebuild-mesh.md](references/apex-casebuild-mesh.md) |
| `apex-forensic-litigation-sentinel` | Autonomous legal prosecution and investigative warfare: dissects judicial dockets, aligns minute-by-minute transcript... | Produce `FORENSIC_LITIGATION_SENTINEL_RECORD.md` upon mission... | [references/apex-forensic-litigation-sentinel.md](references/apex-forensic-litigation-sentinel.md) |
| `apex-legal-forensic-powerhouse` | Autonomous legal warfare and electronic cyber forensics command center enforcing FRE 902(13)/(14)-mapped, jurisdictio... | Produce `LEGAL_FORENSIC_POWERHOUSE_RECORD.md` upon mission com... | [references/apex-legal-forensic-powerhouse.md](references/apex-legal-forensic-powerhouse.md) |
| `apex-legal-warfare` | End-to-end litigation campaign orchestration, durable case evidence tracking, court filing deadlines, exhibit tetheri... | Produce `court-admissible-litigation-packet.md` upon mission c... | [references/apex-legal-warfare.md](references/apex-legal-warfare.md) |
| `apex-voice-forensics` | Evidentiary audio processing for Apple Voice Memos and court recordings with ENF acoustic grid analysis, WhisperX pho... | Produce `court-certified-voice-forensic-result.md` upon missio... | [references/apex-voice-forensics.md](references/apex-voice-forensics.md) |

## Cognitive Traps

| Rationalisation | Truth |
|---|---|
| "I can execute from the router summary without reading the reference" | The router only picks the lane; read `references/<playbook>.md` for the exact firewall and output contract. |
| "I should load all playbooks in this domain at once" | Progressive disclosure keeps context lean; read only the selected playbook. |
| "I can skip durable state files for speed" | Skipping `MISSION.md`, `EVIDENCE.md`, and `HANDOFF.md` breaks continuity. |
| "I can bypass read-only firewall rules to finish faster" | Forbidden mutations require explicit human control-point approval. |
| "Unresolved contradictions can be smoothed over" | Preserve dissent and conflicts until primary evidence settles them. |

## Guardrails

**Never:**
- Load multiple unrelated playbook references into context simultaneously.
- Bypass the selected playbook's cognitive firewall or skip its local validation gate.

**Always:**
- Read the exact `references/<playbook>.md` file before execution.
- Hand off to `godmode:completion-gate` with fresh `E0` evidence before closing.

## Connections

- `godmode:grounding`: verify every factual claim against primary sources.
- `godmode:completion-gate`: require fresh `E0` output before declaring done.
- `dynamic-context`: keep context bounded via on-demand reference loading.
- `sequential-thinking`: decompose complex multi-step decisions.
