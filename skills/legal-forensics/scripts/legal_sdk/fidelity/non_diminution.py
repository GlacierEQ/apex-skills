"""Capability Non-Diminution Engine.

Ensures that existing working legal capabilities cannot be silently removed or
degraded. Guarantees that local roadblocks do not become global roadblocks,
and that operator intent maintains control over advancing legal actions.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

REQUIRED_ADVANCE_POLICIES = (
    "operator_intent_controls_direction",
    "local_block_is_not_global_block",
    "unverified_is_not_nonexistent",
    "checkpoint_is_receipt_not_gate",
    "preserve_prior_capability",
    "prefer_stronger_existing_implementation",
    "continue_through_partial_capability",
    "governance_is_support_not_mission",
)


class CapabilityNonDiminutionEngine:
    """Validates that a legal estate or engine retains full capability without diminution."""

    @classmethod
    def is_local_block(cls, state: Optional[str]) -> bool:
        if not state:
            return False
        upper = state.upper().strip()
        first = upper.split()[0].rstrip(":,") if upper else ""
        return upper.startswith("BLOCKED") or upper.startswith("BROKEN") or first in (
            "LOCAL_BLOCK", "DOWN", "OFFLINE", "QUARANTINED", "UNAVAILABLE", "DISABLED",
        )

    @classmethod
    def validate_estate(
        cls,
        advance_policy: Dict[str, Any],
        active_systems: Set[str],
        protected_capabilities: Dict[str, List[str]],
        replacement_map: Optional[Dict[str, List[str]]] = None,
        routes: Optional[Dict[str, List[str]]] = None,
        system_states: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Validates capability preservation and route resilience.
        """
        errors: List[Dict[str, Any]] = []
        warnings: List[Dict[str, Any]] = []
        replacements = replacement_map or {}
        active_routes = routes or {}
        states = system_states or {}

        # 1. Policy check
        objective = advance_policy.get("objective")
        if objective != "MAXIMUM_COHERENT_ADVANCE":
            errors.append({
                "type": "OBJECTIVE_REGRESSION",
                "expected": "MAXIMUM_COHERENT_ADVANCE",
                "observed": objective,
                "message": "Advance policy objective must remain MAXIMUM_COHERENT_ADVANCE",
            })

        for policy_key in REQUIRED_ADVANCE_POLICIES:
            if advance_policy.get(policy_key) is not True:
                errors.append({
                    "type": "ADVANCE_POLICY_DISABLED",
                    "policy": policy_key,
                    "observed": advance_policy.get(policy_key),
                    "message": f"Mandatory advance policy '{policy_key}' is disabled or missing",
                })

        # 2. Protected capabilities check
        for cap_name, systems in protected_capabilities.items():
            for orig_sys in systems:
                if orig_sys in active_systems:
                    continue
                # If original missing, check valid active replacement
                candidates = replacements.get(orig_sys, [])
                live_replacements = [r for r in candidates if r in active_systems]
                if not live_replacements:
                    errors.append({
                        "type": "PROTECTED_CAPABILITY_REMOVED",
                        "capability": cap_name,
                        "missing_system": orig_sys,
                        "replacement_candidates": candidates,
                        "message": f"Protected legal capability '{cap_name}' lost system '{orig_sys}' without live replacement",
                    })

        # 3. Route resilience: Ensure no route is completely blocked
        for route_name, participants in active_routes.items():
            if not participants:
                errors.append({
                    "type": "EMPTY_ROUTE",
                    "route": route_name,
                    "message": f"Route '{route_name}' has 0 participating systems",
                })
                continue
            usable = [p for p in participants if not cls.is_local_block(states.get(p))]
            if not usable:
                errors.append({
                    "type": "GLOBALIZED_LOCAL_BLOCK",
                    "route": route_name,
                    "participants": participants,
                    "message": f"All participants in route '{route_name}' are locally blocked; violates local_block_is_not_global_block",
                })

        valid = len(errors) == 0
        return {
            "valid": valid,
            "error_count": len(errors),
            "warning_count": len(warnings),
            "errors": errors,
            "warnings": warnings,
            "system_count": len(active_systems),
            "route_count": len(active_routes),
        }
