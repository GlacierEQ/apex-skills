"""Civil RICO Cause of Action Modeler (18 U.S.C. §§ 1961, 1962, 1964).

Models:
1. Enterprise (Association-in-fact under Boyle v. United States).
2. Pattern of Racketeering Activity (Predicate acts under § 1961(1), relatedness + continuity under H.J. Inc.).
3. Conduct or Participation in Enterprise affairs (Reves v. Ernst & Young).
4. Injury to Business or Property (§ 1964(c) standing).
5. Treble Damages & Mandatory Attorney Fees.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from legal_sdk.claims.base import CauseOfAction, StatutoryElement, is_element_supported
from legal_sdk.types import CauseOfActionEvaluation, ElementEvaluation


class CivilRICOClaim(CauseOfAction):
    """Evaluates Civil RICO claims under 18 U.S.C. § 1962(c) and § 1962(d)."""

    def __init__(self, claim_id: str = "COUNT-RICO-1962C", is_conspiracy: bool = False):
        name = "Conspiracy to Violate RICO (18 U.S.C. § 1962(d))" if is_conspiracy else "Civil RICO (18 U.S.C. § 1962(c))"
        cite = "18 U.S.C. § 1962(d)" if is_conspiracy else "18 U.S.C. § 1962(c) & § 1964(c)"
        self.is_conspiracy = is_conspiracy
        super().__init__(claim_id=claim_id, claim_name=name, statute_or_doctrine=cite)

    def _define_elements(self) -> List[StatutoryElement]:
        if self.is_conspiracy:
            return [
                StatutoryElement(
                    element_id="RICO_CONSPIRACY_AGREEMENT",
                    name="Agreement to Conduct Racketeering Enterprise",
                    description="Agreement by two or more persons to facilitate the activities of a racketeering enterprise.",
                    statutory_cite="18 U.S.C. § 1962(d)",
                ),
                StatutoryElement(
                    element_id="RICO_KNOWLEDGE_OF_GOALS",
                    name="Knowledge and Intent",
                    description="Knowledge of the conspiratorial enterprise's unlawful goals.",
                    statutory_cite="Salinas v. United States, 522 U.S. 52 (1997)",
                ),
                StatutoryElement(
                    element_id="RICO_INJURY_PROXIMATE_CAUSE",
                    name="Injury to Business or Property by Reason of Conspiracy",
                    description="Concrete financial or property injury proximately caused by an overt predicate act.",
                    statutory_cite="18 U.S.C. § 1964(c); Beck v. Prupis, 529 U.S. 494 (2000)",
                ),
            ]

        return [
            StatutoryElement(
                element_id="RICO_ENTERPRISE",
                name="Existence of an Enterprise",
                description="An ongoing enterprise (legal entity or association-in-fact) with purpose, relationships, and longevity.",
                statutory_cite="18 U.S.C. § 1961(4); Boyle v. United States, 556 U.S. 938 (2009)",
            ),
            StatutoryElement(
                element_id="RICO_INTERSTATE_COMMERCE",
                name="Interstate Commerce Nexus",
                description="The enterprise engaged in, or its activities affect, interstate or foreign commerce.",
                statutory_cite="18 U.S.C. § 1962(c)",
            ),
            StatutoryElement(
                element_id="RICO_DEFENDANT_CONDUCT",
                name="Conduct or Participation in Affairs",
                description="Defendant conducted or participated in the conduct of enterprise affairs through a pattern of racketeering.",
                statutory_cite="Reves v. Ernst & Young, 507 U.S. 170 (1993)",
            ),
            StatutoryElement(
                element_id="RICO_PATTERN_PREDICATES",
                name="Pattern of Racketeering Activity",
                description="At least two predicate acts within 10 years displaying relatedness and open/closed continuity.",
                statutory_cite="18 U.S.C. § 1961(1), (5); H.J. Inc. v. Northwestern Bell, 492 U.S. 229 (1989)",
            ),
            StatutoryElement(
                element_id="RICO_INJURY_AND_CAUSATION",
                name="Injury to Business or Property & Proximate Cause",
                description="Direct injury to business or property proximately caused by the predicate acts.",
                statutory_cite="18 U.S.C. § 1964(c); Holmes v. SIPC, 503 U.S. 258 (1992)",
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
                    discovery_needs=[] if met else [f"Subpoena records supporting {el.name}"],
                )
            )

        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=all_met,
            rebuttal_strategy="Establish association-in-fact hierarchy and continuous scheme to defeat isolated-acts defense.",
            viable_actors=[],
            total_statutory_basis="18 U.S.C. § 1964(c) provides mandatory treble damages and attorney fees.",
        )
