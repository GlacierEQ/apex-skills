"""Legal Operator Fidelity Invariants.

Enforces that any legal case engine, complaint synthesis, or analysis pipeline
maintains operator primacy, never inverts accusations into defensive helplessness,
and upholds non-diminution standards.
"""
from __future__ import annotations

from typing import Any, Dict, List, Set, Tuple

LEGAL_OPERATOR_INVARIANTS = {
    "preserve_exact_accusation_before_testing": (
        "The operator's raw, unvarnished accusation must be recorded and preserved "
        "as the initial anchor before any legal testing or filtering occurs."
    ),
    "unknowns_become_discovery_targets": (
        "Any factual unknown, missing proof, or unconfirmed detail must be immediately "
        "converted into an affirmative discovery target (subpoena, RFP, interrogatory), "
        "never used as an excuse to abandon or weaken the claim."
    ),
    "nonadjudication_may_be_event": (
        "A judicial or administrative failure to rule, silence, or obstruction is itself "
        "an analyzable, actionable event (e.g., denial of access, due process violation)."
    ),
    "silence_may_be_analyzable_conduct": (
        "An adverse party or official's refusal to answer, deliberate silence, or evasion "
        "is affirmative conduct giving rise to adverse inferences or concealment claims."
    ),
    "immunity_is_defense_surface_not_starting_center": (
        "Qualified, judicial, or sovereign immunity is an affirmative defense raised by "
        "the defendant, never the analytical starting point or a justification for self-censorship."
    ),
    "jurisdiction_is_established_from_law_and_facts_not_begged_from_challenged_actor": (
        "Jurisdiction flows from constitutional and statutory authority coupled with pleaded facts; "
        "it is not begged from the very actor whose authority or conduct is challenged."
    ),
    "defenses_do_not_define_scope_before_factual_development": (
        "Anticipated defense arguments do not circumscribe or restrict the initial scope of the claims "
        "prior to full evidentiary discovery."
    ),
    "human_harm_remains_inside_causation": (
        "Real human consequence, trauma, physical harm, and economic deprivation remain "
        "anchored at the core of the causation analysis, preventing dry procedural detachment."
    ),
    "absence_of_merits_adjudication_is_not_absence_of_merit": (
        "A procedural dismissal, delay, or jurisdictional sidestep does not mean the underlying "
        "allegations lack substantive merit."
    ),
    "procedural_activity_is_not_progress_by_itself": (
        "Filing busywork or procedural status conferences do not constitute progress unless "
        "they advance the substantive accusation toward proof and recovery."
    ),
    "no_permission_loop_default": (
        "The system must never fall into an infinite loop of asking permission from the "
        "opposing party, an evasive clerk, or a conflicted tribunal to vindicate rights."
    ),
    "no_not_ready_to_plead_terminal_sink": (
        "Pleading readiness must not be treated as an unreachable terminal sink where drafting "
        "is indefinitely delayed under the guise of endless preliminary research."
    ),
}


class FidelityInvariantChecker:
    """Validates that a legal case model or process complies with all 12 fidelity invariants."""

    @classmethod
    def get_required_invariant_keys(cls) -> Set[str]:
        return set(LEGAL_OPERATOR_INVARIANTS.keys())

    @classmethod
    def evaluate_invariants(cls, configuration: Dict[str, Any]) -> Tuple[bool, List[str], List[str]]:
        """
        Evaluates a dict of invariant states.
        Returns: (passed: bool, errors: List[str], warnings: List[str])
        """
        errors: List[str] = []
        warnings: List[str] = []

        invariants = configuration.get("invariants", configuration)
        if not isinstance(invariants, dict):
            return False, ["Invariants configuration must be a dictionary"], []

        for key, description in LEGAL_OPERATOR_INVARIANTS.items():
            val = invariants.get(key)
            if val is not True:
                errors.append(
                    f"Invariant VIOLATION: '{key}' is not True (value: {val}). Requirement: {description}"
                )

        # Negative posture checks
        defensive_posture = configuration.get("defensive_posture_detected", False)
        if defensive_posture:
            errors.append("Defensive posture detected: Legal engine must not pre-emptively surrender claims")

        permission_loop = configuration.get("in_permission_loop", False)
        if permission_loop:
            errors.append("Permission loop detected: Action required without waiting for hostile actor permission")

        passed = len(errors) == 0
        return passed, errors, warnings
