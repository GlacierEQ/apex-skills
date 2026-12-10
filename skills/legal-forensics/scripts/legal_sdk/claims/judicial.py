from __future__ import annotations

from typing import Any, Dict, List, Optional

from legal_sdk.claims.base import CauseOfAction, StatutoryElement, is_element_supported
from legal_sdk.types import CauseOfActionEvaluation, ElementEvaluation


class JudicialDisqualificationClaim(CauseOfAction):

    def __init__(
        self,
        claim_id: str = "RECUSAL-28USC-455-144",
        jurisdiction: str = "Federal",
    ) -> None:
        super().__init__(
            claim_id=claim_id,
            claim_name="Mandatory Judicial Disqualification and Recusal",
            statute_or_doctrine="28 U.S.C. §§ 144, 455; U.S. Const. amend. XIV; Caperton v. A.T. Massey Coal Co.",
            jurisdiction=jurisdiction,
        )

    def _define_elements(self) -> List[StatutoryElement]:
        return [
            StatutoryElement(
                element_id="OBJECTIVE_IMPARTIALITY_DOUBT",
                name="Objective Doubt as to Impartiality",
                description="Facts establishing that an objective, reasonable person knowing all circumstances would doubt the judge's impartiality.",
                statutory_cite="28 U.S.C. § 455(a); Liteky v. United States, 510 U.S. 540 (1994); Liljeberg v. Health Services Acquisition Corp., 486 U.S. 847 (1988)",
            ),
            StatutoryElement(
                element_id="ACTUAL_BIAS_OR_CONFLICT",
                name="Personal Bias, Conflict, or Knowledge of Disputed Facts",
                description="Personal bias or prejudice concerning a party, personal knowledge of disputed evidentiary facts, financial interest, or prior involvement.",
                statutory_cite="28 U.S.C. § 455(b)(1)-(5); 28 U.S.C. § 144",
            ),
            StatutoryElement(
                element_id="DUE_PROCESS_PROBABILITY_OF_BIAS",
                name="Fourteenth Amendment Unconstitutional Probability of Bias",
                description="Extreme conflict, ex parte collusion, or institutional interest creating an unconstitutional probability of actual bias.",
                statutory_cite="U.S. Const. amend. XIV; Caperton v. A.T. Massey Coal Co., 556 U.S. 868 (2009); Tumey v. Ohio, 273 U.S. 510 (1927)",
            ),
        ]

    def evaluate(
        self,
        facts_by_element: Dict[str, List[str]],
        evidence_by_element: Dict[str, List[str]],
        defenses_raised: Optional[List[str]] = None,
    ) -> CauseOfActionEvaluation:
        evals: List[ElementEvaluation] = []
        any_supported = False

        for el in self.elements:
            facts = facts_by_element.get(el.element_id, [])
            ev_ids = evidence_by_element.get(el.element_id, [])
            met = is_element_supported(facts, ev_ids)
            if met:
                any_supported = True

            evals.append(
                ElementEvaluation(
                    element_id=el.element_id,
                    element_name=el.name,
                    statutory_cite=el.statutory_cite,
                    burden_met=met,
                    supporting_facts=facts,
                    supporting_evidence_ids=ev_ids,
                    counter_arguments=[],
                    discovery_needs=[] if met else [f"Discovery and evidentiary logs required for {el.name}"],
                )
            )

        is_viable = any_supported
        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=is_viable,
            rebuttal_strategy="Recusal under § 455(a) is self-executing and objective; under § 455(b) conflicts cannot be waived; under § 144 a timely affidavit halts proceedings.",
            viable_actors=[],
            total_statutory_basis="Immediate disqualification and reassignment of all proceedings to an unconflicted judge.",
        )

    def generate_recusal_affidavit(
        self,
        affiant_name: str,
        case_caption: str,
        challenged_judge: str,
        specific_grounds: List[str],
        exhibits: List[str],
    ) -> str:
        grounds_block = "\n".join(f"{idx}. {g}" for idx, g in enumerate(specific_grounds, start=1))
        exhibits_block = ", ".join(exhibits) if exhibits else "None specified"
        return (
            f"AFFIDAVIT OF BIAS AND PREJUDICE PURSUANT TO 28 U.S.C. §§ 144, 455\n"
            f"CAPTION: {case_caption}\n\n"
            f"I, {affiant_name}, state under penalty of perjury pursuant to 28 U.S.C. § 1746:\n"
            f"1. I am the Plaintiff/Petitioner in the above-captioned proceeding.\n"
            f"2. The Honorable {challenged_judge} has personal bias and prejudice against me and in favor of the adverse party.\n"
            f"3. The specific factual grounds demonstrating disqualifying bias and conflict are:\n"
            f"{grounds_block}\n"
            f"4. Supporting electronic evidence manifests certified under FRE 902: {exhibits_block}.\n"
            f"5. Disqualification is mandatory under 28 U.S.C. § 455 and the Due Process Clause of the United States Constitution.\n"
            f"WHEREFORE, Judge {challenged_judge} is disqualified and must proceed no further herein."
        )


class VoidOrderClaim(CauseOfAction):

    def __init__(
        self,
        claim_id: str = "VOID-ORDER-FRCP-60B4",
        jurisdiction: str = "Federal",
    ) -> None:
        super().__init__(
            claim_id=claim_id,
            claim_name="Invalidation and Vacatur of Void Judgment or Order",
            statute_or_doctrine="Fed. R. Civ. P. 60(b)(4); Inherent Judicial Authority; United Student Aid Funds, Inc. v. Espinosa",
            jurisdiction=jurisdiction,
        )

    def _define_elements(self) -> List[StatutoryElement]:
        return [
            StatutoryElement(
                element_id="JURISDICTIONAL_DEFECT_OR_DUE_PROCESS_DENIAL",
                name="Jurisdictional Defect or Denial of Procedural Due Process",
                description="The issuing tribunal lacked subject-matter jurisdiction, lacked personal jurisdiction, or acted in a manner inconsistent with procedural due process.",
                statutory_cite="Fed. R. Civ. P. 60(b)(4); United Student Aid Funds, Inc. v. Espinosa, 559 U.S. 260 (2010); Mathews v. Eldridge, 424 U.S. 319 (1976)",
            ),
            StatutoryElement(
                element_id="NULLITY_AB_INITIO",
                name="Complete Legal Nullity Ab Initio",
                description="The contested order is void from inception, creating no enforceable rights, binding no parties, and conferring no judicial immunity.",
                statutory_cite="Ex parte Rowland, 104 U.S. 604 (1881); Jordan v. Gilligan, 500 F.2d 701 (6th Cir. 1974)",
            ),
            StatutoryElement(
                element_id="TIME_BAR_INAPPLICABILITY",
                name="Exemption from Limitations and Laches",
                description="Void judgments are never cured by the passage of time and are subject to challenge at any time directly or collaterally without time bar.",
                statutory_cite="United Student Aid Funds v. Espinosa, 559 U.S. at 270; Austin v. Smith, 312 F.2d 337 (D.C. Cir. 1962)",
            ),
        ]

    def evaluate(
        self,
        facts_by_element: Dict[str, List[str]],
        evidence_by_element: Dict[str, List[str]],
        defenses_raised: Optional[List[str]] = None,
    ) -> CauseOfActionEvaluation:
        evals: List[ElementEvaluation] = []
        jurisdiction_supported = is_element_supported(
            facts_by_element.get("JURISDICTIONAL_DEFECT_OR_DUE_PROCESS_DENIAL", []),
            evidence_by_element.get("JURISDICTIONAL_DEFECT_OR_DUE_PROCESS_DENIAL", []),
        )
        nullity_supported = is_element_supported(
            facts_by_element.get("NULLITY_AB_INITIO", []),
            evidence_by_element.get("NULLITY_AB_INITIO", []),
        )

        for el in self.elements:
            facts = facts_by_element.get(el.element_id, [])
            ev_ids = evidence_by_element.get(el.element_id, [])
            met = is_element_supported(facts, ev_ids)
            evals.append(
                ElementEvaluation(
                    element_id=el.element_id,
                    element_name=el.name,
                    statutory_cite=el.statutory_cite,
                    burden_met=met,
                    supporting_facts=facts,
                    supporting_evidence_ids=ev_ids,
                    counter_arguments=[],
                    discovery_needs=[] if met else [f"Proof of jurisdictional or due process failure for {el.name}"],
                )
            )

        is_viable = jurisdiction_supported and nullity_supported
        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=is_viable,
            rebuttal_strategy="Rule 60(b)(4) does not involve judicial discretion; if an order is entered without jurisdiction or without due process, vacatur is mandatory.",
            viable_actors=[],
            total_statutory_basis="Immediate vacatur ab initio of the contested order, expungement from record, and full restitution.",
        )

    def generate_vacatur_motion(
        self,
        order_docket_no: str,
        order_date: str,
        issuing_judge: str,
        defect_grounds: List[str],
        exhibits: List[str],
    ) -> str:
        grounds_text = "\n".join(f"{idx}. {g}" for idx, g in enumerate(defect_grounds, start=1))
        exhibits_text = ", ".join(exhibits) if exhibits else "Certified court records"
        return (
            f"MOTION TO VACATE VOID ORDER PURSUANT TO FED. R. CIV. P. 60(b)(4)\n\n"
            f"Plaintiff moves to vacate the order dated {order_date} (Docket No. {order_docket_no}) "
            f"entered by Judge {issuing_judge} as void ab initio.\n\n"
            f"GROUNDS FOR MANDATORY VACATUR:\n"
            f"{grounds_text}\n\n"
            f"EVIDENCE OF RECORD:\n"
            f"{exhibits_text}\n\n"
            f"Under United Student Aid Funds, Inc. v. Espinosa, 559 U.S. 260 (2010), a judgment is void "
            f"if the court that rendered it lacked jurisdiction of the subject matter, or of the parties, "
            f"or if it acted in a manner inconsistent with due process of law. A void order confers no rights "
            f"and cannot acquire validity through the passage of time. Mandatory vacatur is required."
        )


class JudicialImmunityPiercingClaim(CauseOfAction):

    def __init__(
        self,
        claim_id: str = "COUNT-JUDICIAL-IMMUNITY-PIERCING",
        jurisdiction: str = "Federal",
    ) -> None:
        super().__init__(
            claim_id=claim_id,
            claim_name="Defeat of Judicial Immunity & Constitutional Liability",
            statute_or_doctrine="42 U.S.C. §§ 1983, 1988; Stump v. Sparkman; Mireles v. Waco; Forrester v. White; Dennis v. Sparks",
            jurisdiction=jurisdiction,
        )

    def _define_elements(self) -> List[StatutoryElement]:
        return [
            StatutoryElement(
                element_id="PIERCING_EXCEPTION_ESTABLISHED",
                name="Judicial Immunity Exception Established",
                description="Conduct outside judicial capacity (administrative/non-judicial act) or taken in clear absence of all jurisdiction.",
                statutory_cite="Stump v. Sparkman, 435 U.S. 349 (1978); Mireles v. Waco, 502 U.S. 9 (1991); Forrester v. White, 484 U.S. 219 (1988)",
            ),
            StatutoryElement(
                element_id="COLOR_OF_STATE_LAW_AND_DEPRIVATION",
                name="Deprivation Under Color of State Law",
                description="Deprivation of constitutional or federal statutory rights under color of state authority.",
                statutory_cite="42 U.S.C. § 1983; Monroe v. Pape, 365 U.S. 167 (1961)",
            ),
            StatutoryElement(
                element_id="STATUTORY_RELIEF_PATHWAY",
                name="Statutory Relief Pathway (Declaratory / Injunction / Joint Damages)",
                description="Claim seeks declaratory relief (expressly permitted against judges under 42 U.S.C. § 1983), prospective injunction, or damages against conspiring private parties.",
                statutory_cite="Federal Courts Improvement Act of 1996, Pub. L. 104-317; Pulliam v. Allen, 466 U.S. 522 (1984); Dennis v. Sparks, 449 U.S. 24 (1980)",
            ),
        ]

    def analyze_immunity_exceptions(
        self,
        act_description: str,
        has_subject_matter_jurisdiction: bool,
        is_judicial_act: bool,
        relief_sought: str,
        co_conspirators: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        co_actors = co_conspirators or []
        complete_absence_of_jurisdiction = not has_subject_matter_jurisdiction
        non_judicial_act = not is_judicial_act
        seeks_declaratory = "declaratory" in relief_sought.lower()
        seeks_injunctive_post_declaration = "injunctive" in relief_sought.lower() and "declaratory violated" in relief_sought.lower()
        private_conspirators_actionable = len(co_actors) > 0

        pierced = (
            complete_absence_of_jurisdiction
            or non_judicial_act
            or seeks_declaratory
            or seeks_injunctive_post_declaration
            or private_conspirators_actionable
        )

        reasons: List[str] = []
        if complete_absence_of_jurisdiction:
            reasons.append("Complete absence of all subject-matter jurisdiction defeats immunity under Stump v. Sparkman.")
        if non_judicial_act:
            reasons.append("Non-judicial or administrative action is not shielded by judicial immunity under Forrester v. White.")
        if seeks_declaratory:
            reasons.append("Declaratory relief against judicial officers is expressly permitted under 42 U.S.C. § 1983 as amended by FCIA 1996.")
        if seeks_injunctive_post_declaration:
            reasons.append("Injunctive relief is authorized under 42 U.S.C. § 1983 where declaratory decree was violated or unavailable.")
        if private_conspirators_actionable:
            reasons.append(f"Private co-conspirators ({', '.join(co_actors)}) are subject to full monetary damages under Dennis v. Sparks.")

        return {
            "immunity_defeated_or_inapplicable": pierced,
            "complete_absence_of_jurisdiction": complete_absence_of_jurisdiction,
            "non_judicial_act": non_judicial_act,
            "declaratory_relief_available": seeks_declaratory,
            "injunctive_relief_available": seeks_injunctive_post_declaration,
            "private_co_conspirators_liable": private_conspirators_actionable,
            "reasons": reasons,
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
                    discovery_needs=[] if met else [f"Proof required for {el.name}"],
                )
            )

        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=all_met,
            rebuttal_strategy="Immunity is an affirmative defense that fails when acts exceed all jurisdiction, when acts are administrative, when declaratory relief is sought under FCIA 1996, and against private co-conspirators under Dennis v. Sparks.",
            viable_actors=[],
            total_statutory_basis="Declaratory judgment, prospective injunction, and damages against joint actors.",
        )


class WritOfMandamusPetition(CauseOfAction):

    def __init__(
        self,
        claim_id: str = "PETITION-MANDAMUS-28USC-1651",
        jurisdiction: str = "Federal",
    ) -> None:
        super().__init__(
            claim_id=claim_id,
            claim_name="Petition for Writ of Mandamus / Prohibition",
            statute_or_doctrine="28 U.S.C. § 1651(a); Bauman v. United States District Court; Cheney v. United States Dist. Court",
            jurisdiction=jurisdiction,
        )

    def _define_elements(self) -> List[StatutoryElement]:
        return [
            StatutoryElement(
                element_id="NO_OTHER_ADEQUATE_MEANS",
                name="Lack of Other Adequate Means of Relief",
                description="Petitioner has no other adequate means, such as direct interlocutory appeal, to attain the relief desired.",
                statutory_cite="Bauman v. U.S. Dist. Court, 557 F.2d 650, 654 (9th Cir. 1977); Cheney v. U.S. Dist. Court, 542 U.S. 367, 380 (2004)",
            ),
            StatutoryElement(
                element_id="IRREPARABLE_PREJUDICE",
                name="Prejudice Not Correctable on Appeal",
                description="Petitioner will be damaged or prejudiced in a way not correctable on subsequent post-judgment appeal.",
                statutory_cite="Bauman v. U.S. Dist. Court, 557 F.2d at 654",
            ),
            StatutoryElement(
                element_id="CLEAR_ERROR_OF_LAW",
                name="Clear Error as a Matter of Law",
                description="The district or lower court's order or refusal to act is clearly erroneous as a matter of law or constitutes judicial usurpation of power.",
                statutory_cite="Bauman v. U.S. Dist. Court, 557 F.2d at 654; In re Cement Antitrust Litig., 688 F.2d 1297, 1301 (9th Cir. 1982)",
            ),
            StatutoryElement(
                element_id="OFT_REPEATED_OR_PERSISTENT_ERROR",
                name="Oft-Repeated Error or Persistent Disregard",
                description="The lower court's error is an oft-repeated error or manifests persistent disregard of statutory or procedural rules.",
                statutory_cite="Bauman v. U.S. Dist. Court, 557 F.2d at 654",
                is_mandatory=False,
            ),
            StatutoryElement(
                element_id="IMPORTANT_FIRST_IMPRESSION_ISSUE",
                name="Issue of First Impression or Broad Importance",
                description="The petition raises new and important problems or issues of first impression for the appellate court.",
                statutory_cite="Bauman v. U.S. Dist. Court, 557 F.2d at 654",
                is_mandatory=False,
            ),
        ]

    def evaluate(
        self,
        facts_by_element: Dict[str, List[str]],
        evidence_by_element: Dict[str, List[str]],
        defenses_raised: Optional[List[str]] = None,
    ) -> CauseOfActionEvaluation:
        evals: List[ElementEvaluation] = []
        mandatory_met = True

        for el in self.elements:
            facts = facts_by_element.get(el.element_id, [])
            ev_ids = evidence_by_element.get(el.element_id, [])
            met = is_element_supported(facts, ev_ids)
            if el.is_mandatory and not met:
                mandatory_met = False

            evals.append(
                ElementEvaluation(
                    element_id=el.element_id,
                    element_name=el.name,
                    statutory_cite=el.statutory_cite,
                    burden_met=met,
                    supporting_facts=facts,
                    supporting_evidence_ids=ev_ids,
                    counter_arguments=[],
                    discovery_needs=[] if met else [f"Proof required for Bauman factor: {el.name}"],
                )
            )

        return CauseOfActionEvaluation(
            claim_id=self.claim_id,
            claim_name=self.claim_name,
            statute_or_doctrine=self.statute_or_doctrine,
            jurisdiction=self.jurisdiction,
            elements=evals,
            is_viable=mandatory_met,
            rebuttal_strategy="Writ of Mandamus is appropriate under 28 U.S.C. § 1651 to confine lower tribunal to its lawful jurisdiction and remedy clear error not curable on ordinary appeal.",
            viable_actors=[],
            total_statutory_basis="Writ compelling lower court to vacate void order, recuse conflicted judge, or perform ministerial duty.",
        )

    def generate_mandamus_petition_summary(
        self,
        appellate_court: str,
        lower_court: str,
        respondent_judge: str,
        real_parties_in_interest: List[str],
        requested_order: str,
        bauman_facts: Dict[str, str],
    ) -> str:
        parties_text = ", ".join(real_parties_in_interest) if real_parties_in_interest else "Adverse Parties"
        no_alt = bauman_facts.get("NO_OTHER_ADEQUATE_MEANS", "No interlocutory appeal available.")
        irreparable = bauman_facts.get("IRREPARABLE_PREJUDICE", "Ongoing severe constitutional and economic harm.")
        clear_err = bauman_facts.get("CLEAR_ERROR_OF_LAW", "Complete absence of subject-matter jurisdiction.")

        return (
            f"IN THE {appellate_court.upper()}\n\n"
            f"PETITION FOR WRIT OF MANDAMUS PURSUANT TO 28 U.S.C. § 1651(a)\n"
            f"Petitioner v. The Honorable {respondent_judge}, Judge of the {lower_court}, Respondent,\n"
            f"and {parties_text}, Real Parties in Interest.\n\n"
            f"RELIEF SOUGHT:\n"
            f"Petitioner petitions this Court for a Writ of Mandamus directing Respondent Judge {respondent_judge} to {requested_order}.\n\n"
            f"BAUMAN FIVE-FACTOR JUSTIFICATION:\n"
            f"1. Lack of Adequate Alternative Remedy: {no_alt}\n"
            f"2. Irreparable Injury: {irreparable}\n"
            f"3. Clear Error of Law: {clear_err}\n\n"
            f"Mandamus must issue to prevent the usurpation of judicial power."
        )
