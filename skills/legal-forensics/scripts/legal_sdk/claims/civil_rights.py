"""Civil Rights Cause of Action Modeler (42 U.S.C. § 1983 & Monell).

Models:
1. Color of State Law / State Action Doctrine (Lugar v. Edmondson Oil; Dennis v. Sparks).
2. Constitutional Deprivations:
   - Fourteenth Amendment Procedural Due Process (Mathews v. Eldridge).
   - Fourteenth Amendment Substantive Due Process / Parental Liberty (Troxel v. Granville).
   - Fourth Amendment Unreasonable Seizure.
3. Monell Municipal Liability (Monell v. Dept. of Soc. Servs., policy/custom/deliberate indifference).
4. Qualified Immunity Defeat Analysis (Clearly established law under Hope v. Pelzer & Taylor v. Riojas).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from legal_sdk.claims.base import CauseOfAction, StatutoryElement, is_element_supported
from legal_sdk.types import CauseOfActionEvaluation, ElementEvaluation


class Section1983Claim(CauseOfAction):
    """Evaluates 42 U.S.C. § 1983 claims for constitutional deprivations against state and private joint actors."""

    def __init__(
        self,
        claim_id: str = "COUNT-1983-DUE-PROCESS",
        constitutional_right: str = "Fourteenth Amendment Due Process",
        is_monell: bool = False,
    ):
        name = f"Civil Rights Violation: {constitutional_right}" + (" (Monell Entity Liability)" if is_monell else "")
        cite = f"42 U.S.C. § 1983 ({constitutional_right})"
        self.constitutional_right = constitutional_right
        self.is_monell = is_monell
        super().__init__(claim_id=claim_id, claim_name=name, statute_or_doctrine=cite)

    def _define_elements(self) -> List[StatutoryElement]:
        base_elements = [
            StatutoryElement(
                element_id="STATE_ACTION",
                name="Action Under Color of State Law",
                description="Conducted by state officials or private parties engaged in joint action / willful conspiracy with state actors.",
                statutory_cite="42 U.S.C. § 1983; Lugar v. Edmondson Oil Co., 457 U.S. 922 (1982); Dennis v. Sparks, 449 U.S. 24 (1980)",
            ),
            StatutoryElement(
                element_id="CONSTITUTIONAL_DEPRIVATION",
                name=f"Deprivation of {self.constitutional_right}",
                description=f"Direct violation of rights secured by the Constitution and laws of the United States ({self.constitutional_right}).",
                statutory_cite="U.S. Const. amend. XIV, § 1; 42 U.S.C. § 1983",
            ),
            StatutoryElement(
                element_id="CAUSATION_AND_HARM",
                name="Causation and Resulting Injury",
                description="Direct and proximate causation between state action and concrete deprivation/injury.",
                statutory_cite="Monroe v. Pape, 365 U.S. 167 (1961)",
            ),
        ]

        if self.is_monell:
            base_elements.append(
                StatutoryElement(
                    element_id="MONELL_POLICY_CUSTOM",
                    name="Official Municipal Policy, Custom, or Deliberate Indifference",
                    description="The deprivation resulted from an official municipal policy, widespread custom, failure to train, or final policymaker decision.",
                    statutory_cite="Monell v. Dept. of Soc. Servs., 436 U.S. 658 (1978); City of Canton v. Harris, 489 U.S. 378 (1989)",
                )
            )

        return base_elements

    def test_qualified_immunity_defeat(
        self,
        clearly_established_precedents: List[str],
        obviousness_doctrine: bool = False,
    ) -> Dict[str, Any]:
        """
        Tests whether qualified immunity is defeated under the 2-prong Saucier v. Katz test:
        1. Whether facts make out violation of constitutional right.
        2. Whether the right was clearly established at time of conduct (or conduct was so obvious under Hope/Taylor).
        """
        valid_precedents = [p for p in (clearly_established_precedents or []) if isinstance(p, str) and p.strip()]
        defeated = len(valid_precedents) > 0 or obviousness_doctrine
        rationale = []
        if valid_precedents:
            rationale.append(f"Defeated by controlling binding authority: {'; '.join(valid_precedents)}")
        if obviousness_doctrine:
            rationale.append("Defeated under obviousness doctrine: Conduct was so egregious that no reasonable officer could believe it lawful (Taylor v. Riojas, 141 S. Ct. 52 (2020)).")

        return {
            "immunity_defeated": defeated,
            "can_proceed_to_discovery": defeated,
            "controlling_precedents": clearly_established_precedents,
            "obviousness_applicable": obviousness_doctrine,
            "rationale": " ".join(rationale) if defeated else "Requires identification of specific controlling circuit/SCOTUS precedent.",
        }

    def evaluate(
        self,
        facts_by_element: Dict[str, List[str]],
        evidence_by_element: Dict[str, List[str]],
        defenses_raised: Optional[List[str]] = None,
    ) -> CauseOfActionEvaluation:
        evals: List[ElementEvaluation] = []
        all_met = True

        for el in self.elements:
            facts = facts_by_element.get(el.element_id, [])
            ev_ids = evidence_by_element.get(el.element_id, [])
            met = is_element_supported(facts, ev_ids)
            if not met:
                all_met = False

            evals.append(
                ElementEvaluation(
                    element_id=el.element_id,
                    element_name=el.name,
                    statutory_cite=el.statutory_cite,
                    burden_met=met,
                    supporting_facts=facts,
                    supporting_evidence_ids=ev_ids,
                    counter_arguments=[],
                    discovery_needs=[] if met else [f"Evidence required for {el.name}"],
                )
            )

        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=all_met,
            rebuttal_strategy="Plead joint action under Lugar/Dennis to pierce private actor shielding; cite specific circuit precedent to defeat qualified immunity.",
            viable_actors=[],
            total_statutory_basis="42 U.S.C. § 1983 & § 1988 (attorney fees).",
        )
