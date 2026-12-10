"""Accusation-to-Proof Pipeline Engine.

Executes the 12-stage non-inverting legal progression:
1. OPERATOR_ACCUSATION
2. EXACT_FACTUAL_THEORY
3. ACTORS_AND_ACTS
4. ELEMENTS_AND_DUTIES
5. EXISTING_PROOF
6. CONTRARY_PROOF
7. MISSING_PROOF
8. DISCOVERY_TARGETS
9. ANTICIPATED_DEFENSES
10. REBUTTALS
11. CAUSATION_AND_HUMAN_CONSEQUENCE
12. STRONGEST_SURVIVING_DEPLOYMENT
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from legal_sdk.fidelity.invariants import FidelityInvariantChecker
from legal_sdk.types import DiscoveryTarget, FidelityReport, PipelineStage

PIPELINE_STAGES: List[str] = [
    "OPERATOR_ACCUSATION",
    "EXACT_FACTUAL_THEORY",
    "ACTORS_AND_ACTS",
    "ELEMENTS_AND_DUTIES",
    "EXISTING_PROOF",
    "CONTRARY_PROOF",
    "MISSING_PROOF",
    "DISCOVERY_TARGETS",
    "ANTICIPATED_DEFENSES",
    "REBUTTALS",
    "CAUSATION_AND_HUMAN_CONSEQUENCE",
    "STRONGEST_SURVIVING_DEPLOYMENT",
]


class AccusationToProofPipeline:
    """Orchestrates the 12-stage transformation of raw operator accusation into a deployment-ready legal instrument."""

    def __init__(self, objective: str = "STRONGEST_SUPPORTABLE_ACCUSATION_TO_PROOF"):
        self.objective = objective
        self.stages: Dict[str, PipelineStage] = {
            name: PipelineStage(stage_name=name, order_index=idx)
            for idx, name in enumerate(PIPELINE_STAGES)
        }
        # Defaults are caller-asserted conveniences, not verified findings.
        self.invariants: Dict[str, bool] = {
            key: True for key in FidelityInvariantChecker.get_required_invariant_keys()
        }
        self._invariants_attested = False

    def attest_invariants(self, invariants: Optional[Dict[str, bool]] = None) -> None:
        """Replace defaults with caller-supplied attestation + mark attested."""
        base = invariants if invariants is not None else {
            key: True for key in FidelityInvariantChecker.get_required_invariant_keys()
        }
        self.invariants = dict(base)
        self._invariants_attested = True

    def set_stage_data(self, stage_name: str, inputs: Dict[str, Any], outputs: Dict[str, Any], verified: bool = True) -> None:
        if stage_name not in self.stages:
            raise ValueError(f"Unknown stage: {stage_name}. Must be one of {PIPELINE_STAGES}")
        self.stages[stage_name].inputs = inputs
        self.stages[stage_name].outputs = outputs
        self.stages[stage_name].verified = verified

    def convert_missing_proof_to_discovery(self, missing_items: List[str], target_entity: str = "Adverse Party") -> List[DiscoveryTarget]:
        """Implements Invariant 2: Converts missing proof items directly into affirmative discovery targets."""
        targets: List[DiscoveryTarget] = []
        for idx, missing in enumerate(missing_items, start=1):
            target = DiscoveryTarget(
                target_id=f"DISC-TGT-{idx:03d}",
                missing_fact=missing,
                target_entity=target_entity,
                discovery_vehicle="Rule 34 Request for Production & Rule 45 Subpoena",
                specific_materials_sought=[f"All records, communications, and logs concerning {missing}"],
                relevance_basis=f"Directly establishes factual element regarding {missing}",
                anticipated_objection="Overbroad / Burdensome",
                overcoming_argument="Narrowly tailored to specific dates and critical elements of pleaded claim.",
            )
            targets.append(target)
        return targets

    def run_validation(self) -> FidelityReport:
        """Validates all stages and invariants across the pipeline."""
        errors: List[str] = []
        warnings: List[str] = []
        stage_results: Dict[str, bool] = {}

        # 1. Verify invariants
        inv_passed, inv_errors, inv_warns = FidelityInvariantChecker.evaluate_invariants(self.invariants)
        errors.extend(inv_errors)
        warnings.extend(inv_warns)
        if not self._invariants_attested:
            warnings.append(
                "Pipeline invariants are default self-attestations (all True) — "
                "call attest_invariants(...) with evidence before relying on invariants_passed."
            )

        # 2. Check each pipeline stage in strict order
        for idx, name in enumerate(PIPELINE_STAGES):
            stage = self.stages[name]
            # Ensure stage was touched / populated
            has_content = bool(stage.inputs or stage.outputs or stage.verified)
            stage_results[name] = has_content and stage.verified
            if not has_content:
                errors.append(f"Stage '{name}' (Stage {idx+1}/{len(PIPELINE_STAGES)}) has not been populated")
            elif not stage.verified:
                warnings.append(f"Stage '{name}' is populated but not yet formally verified")

        # 3. Check for mandatory conversion from missing proof to discovery targets
        missing_stage = self.stages["MISSING_PROOF"]
        discovery_stage = self.stages["DISCOVERY_TARGETS"]
        missing_list = missing_stage.outputs.get("missing_facts", [])
        discovery_list = discovery_stage.outputs.get("targets", [])

        if missing_list and not discovery_list:
            errors.append(
                "Violation of Invariant 'unknowns_become_discovery_targets': "
                f"Found {len(missing_list)} missing facts but 0 discovery targets generated"
            )

        # 4. Check that operator accusation is preserved verbatim
        raw_accusation = self.stages["OPERATOR_ACCUSATION"].inputs.get("raw_accusation")
        preserved_accusation = self.stages["OPERATOR_ACCUSATION"].outputs.get("preserved_accusation")
        if raw_accusation and preserved_accusation and raw_accusation != preserved_accusation:
            errors.append(
                "Violation of Invariant 'preserve_exact_accusation_before_testing': "
                "Raw operator accusation was modified or diluted in stage 1 outputs"
            )

        passed_stages = sum(1 for v in stage_results.values() if v)
        ok = len(errors) == 0

        return FidelityReport(
            ok=ok,
            objective=self.objective,
            stages_evaluated=len(PIPELINE_STAGES),
            stages_passed=passed_stages,
            invariants_checked=len(self.invariants),
            invariants_passed=len(self.invariants) - len(inv_errors),
            errors=errors,
            warnings=warnings,
            stage_results=stage_results,
        )
