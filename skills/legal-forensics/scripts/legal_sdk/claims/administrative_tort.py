"""Administrative Tort Claim Modeler (FTCA / SF-95 / State Tort Claims Acts).

Models:
1. Presentment to appropriate agency within 2-year statutory period (28 U.S.C. § 2401(b)).
2. Sum certain damages demand (§ 2675(a)).
3. Six-month administrative decision window before filing suit (§ 2675(a)).
4. Exhaustion of administrative remedies.
"""
from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional

from legal_sdk.claims.base import CauseOfAction, StatutoryElement, is_element_supported
from legal_sdk.types import CauseOfActionEvaluation, ElementEvaluation


class AdministrativeTortClaim(CauseOfAction):
    """Models Federal Tort Claims Act (FTCA) and state government tort claim prerequisites."""

    def __init__(self, claim_id: str = "ADMIN-TORT-FTCA-SF95"):
        super().__init__(
            claim_id=claim_id,
            claim_name="Administrative Tort Claim Presentment (28 U.S.C. § 2675 / SF-95)",
            statute_or_doctrine="Federal Tort Claims Act, 28 U.S.C. §§ 1346(b), 2401(b), 2671-2680",
        )

    def _define_elements(self) -> List[StatutoryElement]:
        return [
            StatutoryElement(
                element_id="FTCA_PRESENTMENT",
                name="Timely Written Presentment to Federal/State Agency",
                description="Executed SF-95 or detailed written notice presented to the responsible federal agency within two years of claim accrual.",
                statutory_cite="28 U.S.C. § 2401(b); 28 C.F.R. § 14.2",
            ),
            StatutoryElement(
                element_id="FTCA_SUM_CERTAIN",
                name="Demand for a Sum Certain in Damages",
                description="Specific monetary sum demanded for property damage, personal injury, or wrongful death; essential for subject-matter jurisdiction.",
                statutory_cite="28 U.S.C. § 2675(b); Blair v. IRS, 304 F.3d 861 (9th Cir. 2002)",
            ),
            StatutoryElement(
                element_id="FTCA_EXHAUSTION_OR_DENIAL",
                name="Administrative Denial or Six-Month Deemed Denial",
                description="Final written denial by the agency, or expiration of six months without agency action, prior to initiating federal court complaint.",
                statutory_cite="28 U.S.C. § 2675(a); McNeil v. United States, 508 U.S. 106 (1993)",
            ),
        ]

    @classmethod
    def calculate_statutory_deadlines(
        cls,
        incident_date_iso: str,
        filing_date_iso: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Calculates 2-year FTCA presentment deadline and 6-month lawsuit trigger.

        Feb 29 incident dates roll to Feb 28 in non-leap years (no crash).
        """
        inc_dt = datetime.date.fromisoformat(incident_date_iso[:10])
        try:
            two_year_deadline = inc_dt.replace(year=inc_dt.year + 2)
        except ValueError:
            two_year_deadline = inc_dt.replace(year=inc_dt.year + 2, day=28)

        six_month_suit_deadline = None
        if filing_date_iso:
            file_dt = datetime.date.fromisoformat(filing_date_iso[:10])
            # Approximate 6 months as 182 days
            six_month_trigger = file_dt + datetime.timedelta(days=182)
            six_month_suit_deadline = six_month_trigger.isoformat()

        return {
            "incident_date": inc_dt.isoformat(),
            "two_year_presentment_deadline": two_year_deadline.isoformat(),
            "six_month_deemed_denial_trigger": six_month_suit_deadline,
            "statute_cite": "28 U.S.C. § 2401(b) & § 2675(a)",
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
                    discovery_needs=[] if met else [f"Administrative tracking receipt for {el.name}"],
                )
            )

        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=all_met,
            rebuttal_strategy="Establish certified mail receipt and date-stamped SF-95 delivery to overcome jurisdictional exhaustion challenges.",
            viable_actors=[],
            total_statutory_basis="FTCA administrative prerequisite satisfied; waivers sovereign immunity for negligent acts of federal employees.",
        )
