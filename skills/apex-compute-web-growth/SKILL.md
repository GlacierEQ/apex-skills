---
name: apex-compute-web-growth
description: "Use when optimizing ML compute meshes, running aerospace simulations, building Next.js/Vercel or WebGL experiences, or running data-driven growth experiments."
---

# APEX Compute, Sim, Web & Growth Router

Use when optimizing ML compute meshes, running aerospace simulations, building Next.js/Vercel or WebGL experiences, or running data-driven growth experiments. **Load only the specific playbook reference needed for the active task rather than bloating context with unrelated playbooks.**

## The Prime Directive

```
ROUTE TO SPECIALIST PLAYBOOK AND VERIFY AGAINST MEASURED TARGETS
```

No exceptions. No workarounds. No shortcuts.

## When to Use

**Required:**
- The task matches one of the 6 specialist playbooks in the routing table below.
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
| `apex-accelerated-compute-mesh` | Hardware-accelerated machine learning control plane: coordinates neural network quantization on Apple Neural Engine,... | Produce `ACCELERATED_COMPUTE_MISSION_RESULT.md` upon mission c... | [references/apex-accelerated-compute-mesh.md](references/apex-accelerated-compute-mesh.md) |
| `apex-aerospace-sim` | Orchestration of multi-vehicle aerospace simulations spanning orbital dynamics, Lambert transfer targeting, cryogenic... | Produce `aerospace-mission-result.md` upon mission completion. | [references/apex-aerospace-sim.md](references/apex-aerospace-sim.md) |
| `apex-web-build-system` | Mission-wide routing from repository reconnaissance through visual direction, browser implementation, justified full-... | Produce `WEB_BUILD_MISSION_RECORD.md` upon mission completion. | [references/apex-web-build-system.md](references/apex-web-build-system.md) |
| `apex-vercel-web-foundry` | Full-stack modern web engineering foundry spanning Next.js, Turbopack, edge functions, serverless KV storage, and con... | Produce `VERCEL_WEB_FOUNDRY_RECORD.md` upon mission completion. | [references/apex-vercel-web-foundry.md](references/apex-vercel-web-foundry.md) |
| `apex-interactive-engine` | Interactive 2D/3D media engineering, WebGL canvas rendering, procedural generative mathematics, and low-latency inter... | Produce `INTERACTIVE_ENGINE_RECORD.md` upon mission completion. | [references/apex-interactive-engine.md](references/apex-interactive-engine.md) |
| `apex-growth-intelligence` | Data-driven growth engineering, automated conversion rate optimization (CRO), competitive positioning extraction, and... | Produce `GROWTH_INTELLIGENCE_RECORD.md` upon mission completion. | [references/apex-growth-intelligence.md](references/apex-growth-intelligence.md) |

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
