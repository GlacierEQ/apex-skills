"""Impeachment-Outline Engine (formerly perjury pincer).

Builds a two-prong confrontation outline for hostile witnesses:
- PRONG A (commitment): the witness commits to a factual position on the record.
- PRONG B (impeachment): if the commitment is denied, confront with the cited
  exhibit for impeachment under FRE 607/613 (lay the 613 foundation; weigh
  hearsay/purpose before offering).

A denial is not itself perjury: perjury requires a materially false, willful
statement proven to the tribunal, not merely an exhibit that contradicts it.
Use this engine to outline confrontation, never to claim an adjudication.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class PincerOutcome:
    prong_name: str  # ADMISSION or PERJURY_DENIAL
    witness_testimony: str
    evidentiary_consequence: str
    resulting_legal_effect: str
    impeachment_exhibits: List[str] = field(default_factory=list)


@dataclass
class PerjuryPincer:
    pincer_id: str
    target_witness: str
    target_fact: str
    statutory_element_tether: str
    impeaching_exhibit_id: str
    lock_in_question: str
    admission_prong: PincerOutcome
    denial_prong: PincerOutcome


class PerjuryPincerEngine:
    """Designs impeachment outlines (commitment → confrontation) for witnesses."""

    @classmethod
    def build_pincer(
        cls,
        pincer_id: str,
        target_witness: str,
        target_fact: str,
        statutory_element_tether: str,
        impeaching_exhibit_id: str,
        lock_in_question: str,
        admission_consequence: str,
        denial_consequence: str,
    ) -> PerjuryPincer:
        adm = PincerOutcome(
            prong_name="ADMISSION",
            witness_testimony="Witness admits the core allegation under oath.",
            evidentiary_consequence=admission_consequence,
            resulting_legal_effect=f"Satisfies element: {statutory_element_tether}",
            impeachment_exhibits=[],
        )

        den = PincerOutcome(
            prong_name="PERJURY_DENIAL",
            witness_testimony="Witness denies under oath, claiming the fact did not occur or that they had no knowledge.",
            evidentiary_consequence=f"Confront with Exhibit `{impeaching_exhibit_id}` for impeachment under FRE 607/613 (lay foundation first).",
            resulting_legal_effect=denial_consequence,
            impeachment_exhibits=[impeaching_exhibit_id],
        )

        return PerjuryPincer(
            pincer_id=pincer_id,
            target_witness=target_witness,
            target_fact=target_fact,
            statutory_element_tether=statutory_element_tether,
            impeaching_exhibit_id=impeaching_exhibit_id,
            lock_in_question=lock_in_question,
            admission_prong=adm,
            denial_prong=den,
        )

    @classmethod
    def format_pincer_brief(cls, pincer: PerjuryPincer) -> str:
        """Renders an impeachment-outline specification (not a perjury finding)."""
        lines = [
            f"# Impeachment Outline: {pincer.pincer_id}",
            f"- **Target Witness:** {pincer.target_witness}",
            f"- **Target Factual Truth:** {pincer.target_fact}",
            f"- **Statutory Element Tether:** {pincer.statutory_element_tether}",
            f"- **Certified Impeachment Exhibit:** `{pincer.impeaching_exhibit_id}`",
            "",
            "### Crucial Lock-In Question:",
            f"> \"{pincer.lock_in_question}\"",
            "",
            "### Two-Prong Outline (commitment or impeachment):",
            "1. **PRONG 1: ADMISSION**",
            f"   - *Testimony:* {pincer.admission_prong.witness_testimony}",
            f"   - *Effect:* {pincer.admission_prong.resulting_legal_effect}",
            f"   - *Legal Consequence:* {pincer.admission_prong.evidentiary_consequence}",
            "",
            "2. **PRONG 2: DENIAL (CONFRONTATION)**",
            f"   - *Testimony:* {pincer.denial_prong.witness_testimony}",
            f"   - *Action:* Confront with `{pincer.impeaching_exhibit_id}` under FRE 607/613 (after foundation).",
            f"   - *Effect:* {pincer.denial_prong.resulting_legal_effect}",
            "   - *Note:* Denial ≠ perjury. Perjury requires material falsity + willfulness judged by the tribunal.",
        ]
        return "\n".join(lines)
