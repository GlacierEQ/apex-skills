"""Fraud Upon the Court & Void Judgment Modeler (FRCP 60(b)(4), 60(d)(3)).

Models:
1. Defilement of the Court Machinery by Officers of the Court (Hazel-Atlas Glass Co. v. Hartford-Empire Co.).
2. Intentional Concealment / Subornation of Perjury.
3. Void Ab Initio Orders Due to Lack of Subject Matter / Personal Jurisdiction or Due Process Deprivation (United Student Aid Funds v. Espinosa).
4. No Statute of Limitations / Independent Action under FRCP 60(d).
"""
from __future__ import annotations

from typing import Dict, List, Optional

from legal_sdk.claims.base import CauseOfAction, StatutoryElement, is_element_supported
from legal_sdk.types import CauseOfActionEvaluation, ElementEvaluation


class FraudUponCourtClaim(CauseOfAction):
    """Evaluates independent actions to vacate void orders and sanction fraud on the court."""

    def __init__(self, claim_id: str = "COUNT-FRAUD-UPON-COURT-FRCP60D"):
        super().__init__(
            claim_id=claim_id,
            claim_name="Fraud Upon the Court & Invalidation of Void Orders",
            statute_or_doctrine="Fed. R. Civ. P. 60(b)(4), 60(d)(3); Inherent Judicial Power",
        )

    def _define_elements(self) -> List[StatutoryElement]:
        return [
            StatutoryElement(
                element_id="OFFICER_OF_COURT_INVOLVEMENT",
                name="Misconduct Involving Officers of the Court",
                description="Fraud committed by attorneys, judicial officers, or participants with special duties of candor toward the tribunal.",
                statutory_cite="Hazel-Atlas Glass Co. v. Hartford-Empire Co., 322 U.S. 238 (1944)",
            ),
            StatutoryElement(
                element_id="DEFILEMENT_OF_JUDICIAL_MACHINERY",
                name="Egregious Defilement of Judicial Integrity",
                description="An unconscionable plan or scheme designed to improperly influence the court in its decision, going beyond ordinary perjury.",
                statutory_cite="In re Levander, 180 F.3d 1114 (9th Cir. 1999); United States v. Estate of Stonehill, 660 F.3d 415 (9th Cir. 2011)",
            ),
            StatutoryElement(
                element_id="DEPRIVATION_OF_FAIR_ADJUDICATION",
                name="Prevention of Adverse Party's Full Presentation",
                description="Conduct that prevented the adverse party from fully and fairly presenting their defense or claims.",
                statutory_cite="Fed. R. Civ. P. 60(d)(3)",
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
                    discovery_needs=[] if met else [f"Proof required of officer collusion for {el.name}"],
                )
            )

        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=all_met,
            rebuttal_strategy="Invoke FRCP 60(d)(3) independent power which has NO time limit; void orders under 60(b)(4) cannot acquire validity by passage of time.",
            viable_actors=[],
            total_statutory_basis="Immediate vacatur of orders ab initio, restitution of converted property, and severe sanctions.",
        )
