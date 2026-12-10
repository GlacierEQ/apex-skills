"""Litigation Instrument & Pleading Packet Assembler.

Assembles fully integrated, verified legal instruments:
1. Court Caption
2. Nature of Action & Jurisdictional Grounds
3. Identification of Parties & Co-Conspirators
4. General Factual Allegations
5. Enumerated Causes of Action (Counts)
6. Prayer for Relief (Compensatory, Statutory Treble, Punitive, Injunctive)
7. Formal Jury Demand
8. 28 U.S.C. § 1746 Verification
9. Certificate of Service
10. Paginated 28-Line Numbered Legal Paper
"""
from __future__ import annotations

import datetime
from typing import Dict, List, Optional

from legal_sdk.pleadings.captions import CourtCaptionGenerator
from legal_sdk.pleadings.pleading_28_line import Pleading28LineFormatter


class PleadingAssembler:
    """Orchestrates document structure, verification, service certificates, and 28-line pagination."""

    def __init__(
        self,
        court_name: str,
        case_no: str,
        document_title: str,
        plaintiffs: List[str],
        defendants: List[str],
        judge_name: Optional[str] = None,
        jurisdiction_type: str = "Federal",
        execution_location: str = "Honolulu, Hawaii",
        demand_jury_trial: bool = True,
    ):
        if not plaintiffs or not any(str(p).strip() for p in plaintiffs):
            raise ValueError("plaintiffs must be a non-empty list of party names")
        if not defendants or not any(str(d).strip() for d in defendants):
            raise ValueError("defendants must be a non-empty list of party names")
        self.court_name = court_name
        self.case_no = case_no
        self.document_title = document_title
        self.plaintiffs = plaintiffs
        self.defendants = defendants
        self.judge_name = judge_name
        self.jurisdiction_type = jurisdiction_type
        self.execution_location = execution_location

        self.sections: List[str] = []
        self.counts: List[str] = []
        self.relief_items: List[str] = []
        # Jury demand is opt-out: many claims have no jury right.
        self.demand_jury: bool = demand_jury_trial

    def add_section(self, heading: str, paragraphs: List[str]) -> None:
        """Adds a titled section with body paragraphs."""
        self.sections.append(f"### {heading.upper()}\n\n" + "\n\n".join(paragraphs))

    def add_count(self, count_title: str, paragraphs: List[str]) -> None:
        """Adds an enumerated cause of action count."""
        count_idx = len(self.counts) + 1
        body = f"COUNT {count_idx}: {count_title.upper()}\n" + "\n".join(paragraphs)
        self.counts.append(body)

    def add_relief(self, relief_description: str) -> None:
        self.relief_items.append(relief_description)

    def generate_verification(self, declarant_name: str, location: str = "Honolulu, Hawaii") -> str:
        """Generates 28 U.S.C. § 1746 verification under penalty of perjury."""
        date_str = datetime.date.today().strftime("%B %d, %Y")
        return (
            "VERIFICATION PURSUANT TO 28 U.S.C. § 1746\n\n"
            f"I, {declarant_name}, declare under penalty of perjury under the laws of the "
            "United States of America that I am the Plaintiff in the above-captioned action; "
            "that I have read the foregoing Complaint and know the contents thereof; and that "
            "the factual matters stated therein are true and correct of my own personal knowledge, "
            "except as to matters stated upon information and belief, and as to those matters, "
            "I believe them to be true.\n\n"
            f"Executed on {date_str} at {location}.\n\n"
            f"/s/ {declarant_name}\n"
            f"Plaintiff Pro Se / Authorized Declarant"
        )

    def generate_certificate_of_service(self, served_parties: List[Dict[str, str]]) -> str:
        """Generates Certificate of Service for CM/ECF and certified mail."""
        date_str = datetime.date.today().strftime("%B %d, %Y")
        lines = [
            "CERTIFICATE OF SERVICE",
            "",
            f"I hereby certify that on {date_str}, a true and correct copy of the foregoing document was served "
            "upon the following parties via the Court's Electronic Filing System (CM/ECF) or Certified U.S. Mail:",
            "",
        ]
        for p in served_parties:
            name = p.get("name", "Adverse Party")
            method = p.get("method", "Certified Mail Return Receipt Requested")
            addr = p.get("address", "")
            lines.append(f"- **{name}**: {method} ({addr})")

        lines.extend([
            "",
            f"DATED: {self.execution_location}, {date_str}.",
            "",
            f"/s/ {self.plaintiffs[0]}",
        ])
        return "\n".join(lines)

    def render_markdown(self) -> str:
        """Renders the entire legal instrument in standard GitHub Flavored Markdown."""
        caption = CourtCaptionGenerator.format_federal_caption(
            court_name=self.court_name,
            plaintiffs=self.plaintiffs,
            defendants=self.defendants,
            case_no=self.case_no,
            document_title=self.document_title,
            judge_name=self.judge_name,
            demand_jury_trial=self.demand_jury,
        )

        doc_parts = [caption]
        doc_parts.extend(self.sections)

        if self.counts:
            doc_parts.append("### CAUSES OF ACTION\n\n" + "\n\n".join(self.counts))

        if self.relief_items:
            relief_text = "### PRAYER FOR RELIEF\n\nWHEREFORE, Plaintiff prays for judgment against Defendants as follows:\n\n"
            for idx, r in enumerate(self.relief_items, start=1):
                relief_text += f"{idx}. {r}\n"
            relief_text += f"{len(self.relief_items)+1}. For such other and further relief as the Court deems just and proper.\n"
            doc_parts.append(relief_text)

        if self.demand_jury:
            doc_parts.append("### DEMAND FOR JURY TRIAL\n\nPlaintiff hereby demands a trial by jury on all claims and issues so triable.")

        doc_parts.append(
            self.generate_verification(declarant_name=self.plaintiffs[0], location=self.execution_location)
        )
        return "\n\n".join(doc_parts)

    def render_28_line_pleading(self) -> str:
        """Renders the entire pleading formatted into official 28-line numbered pleading paper."""
        md = self.render_markdown()
        paragraphs = md.split("\n\n")
        return Pleading28LineFormatter.paginate_document(
            paragraphs=paragraphs,
            running_header=f"{self.case_no} — {self.document_title[:45]}",
        )
