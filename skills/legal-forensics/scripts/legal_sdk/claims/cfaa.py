"""Computer Fraud and Abuse Act (CFAA) Cause of Action Modeler (18 U.S.C. § 1030).

Models:
1. Protected computer nexus (§ 1030(e)(2)).
2. Unauthorized access or exceeding authorized access (Van Buren v. United States).
3. Damage or loss aggregating at least $5,000 in a 1-year period (§ 1030(c)(4)(A)(i)(I)).
4. Civil action under 18 U.S.C. § 1030(g).
"""
from __future__ import annotations

from typing import Dict, List, Optional

from legal_sdk.claims.base import CauseOfAction, StatutoryElement, is_element_supported
from legal_sdk.types import CauseOfActionEvaluation, ElementEvaluation


class CFAAClaim(CauseOfAction):
    """Evaluates civil claims under 18 U.S.C. § 1030(g) for unauthorized access and ESI tampering."""

    LOSS_THRESHOLD: float = 5000.0  # § 1030(c)(4)(A)(i)(I) / (e)(11)

    @staticmethod
    def meets_loss_threshold(loss_amount: float) -> bool:
        """True iff aggregate 1-year loss meets the $5,000 CFAA threshold."""
        return loss_amount >= CFAAClaim.LOSS_THRESHOLD

    def __init__(self, claim_id: str = "COUNT-CFAA-1030G"):
        super().__init__(
            claim_id=claim_id,
            claim_name="Computer Fraud and Abuse Act (18 U.S.C. § 1030(g))",
            statute_or_doctrine="18 U.S.C. § 1030(a)(2), (a)(4), (g)",
        )

    def _define_elements(self) -> List[StatutoryElement]:
        return [
            StatutoryElement(
                element_id="CFAA_PROTECTED_COMPUTER",
                name="Access to Protected Computer",
                description="Access to a computer used in or affecting interstate or foreign commerce (including any internet-connected server, phone, or laptop).",
                statutory_cite="18 U.S.C. § 1030(e)(2)(B)",
            ),
            StatutoryElement(
                element_id="CFAA_UNAUTHORIZED_ACCESS",
                name="Without Authorization or Exceeding Authorized Access",
                description="Accessing a computer without authorization, or obtaining information the accesser is not entitled to obtain.",
                statutory_cite="18 U.S.C. § 1030(a)(2); Van Buren v. United States, 141 S. Ct. 1648 (2021)",
            ),
            StatutoryElement(
                element_id="CFAA_ECONOMIC_LOSS_THRESHOLD",
                name="Qualifying Loss or Damage (≥ $5,000)",
                description="Caused loss to 1 or more persons during any 1-year period aggregating at least $5,000 in value (forensic analysis, remediation, loss of data).",
                statutory_cite="18 U.S.C. § 1030(c)(4)(A)(i)(I) & § 1030(e)(11)",
            ),
        ]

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
                    discovery_needs=[] if met else [f"Subpoena IP connection logs and credentials for {el.name}"],
                )
            )

        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=all_met,
            rebuttal_strategy="Substantiate $5k+ threshold via forensic engineering invoices, incident response costs, and compromised device replacements.",
            viable_actors=[],
            total_statutory_basis="18 U.S.C. § 1030(g) compensatory damages and injunctive relief.",
        )
