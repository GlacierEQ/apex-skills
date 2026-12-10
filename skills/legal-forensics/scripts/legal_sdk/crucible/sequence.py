"""Deposition Cross-Examination Sequence Engine.

Constructs four-stage interrogation sequences:
1. FOUNDATIONAL: Establishes witness background, duties, recordkeeping obligations, and memory limits.
2. COMMITMENT: Pins the witness down to an absolute factual commitment before revealing exhibits.
3. CONFRONTATION: Introduces certified forensic records (FRE 902) contradicting the commitment.
4. LOCK-IN: Forces the witness to acknowledge the contradiction, authenticating the exhibit and closing escape routes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class QuestionPhase(str, Enum):
    FOUNDATIONAL = "FOUNDATIONAL"
    COMMITMENT = "COMMITMENT"
    CONFRONTATION = "CONFRONTATION"
    LOCK_IN = "LOCK_IN"


@dataclass
class DepositionQuestion:
    question_id: str
    phase: QuestionPhase
    question_text: str
    target_admission: str
    supporting_exhibit_id: Optional[str] = None
    if_witness_admits: str = ""
    if_witness_denies: str = ""
    follow_up_question_ids: List[str] = field(default_factory=list)


class DepositionCrucibleSequence:
    """Manages an interrogation sequence against an adverse or hostile witness."""

    def __init__(self, target_witness: str, matter_title: str):
        self.target_witness = target_witness
        self.matter_title = matter_title
        self.questions: Dict[str, DepositionQuestion] = {}
        self.execution_order: List[str] = []

    def add_question(
        self,
        question_id: str,
        phase: QuestionPhase,
        question_text: str,
        target_admission: str,
        supporting_exhibit_id: Optional[str] = None,
        if_witness_admits: str = "",
        if_witness_denies: str = "",
    ) -> DepositionQuestion:
        if question_id in self.questions:
            raise ValueError(f"duplicate question_id: {question_id!r}")
        q = DepositionQuestion(
            question_id=question_id,
            phase=phase,
            question_text=question_text,
            target_admission=target_admission,
            supporting_exhibit_id=supporting_exhibit_id,
            if_witness_admits=if_witness_admits,
            if_witness_denies=if_witness_denies,
        )
        self.questions[question_id] = q
        self.execution_order.append(question_id)
        return q

    def render_interrogation_outline(self) -> str:
        """Renders a structured, court-ready deposition outline in Markdown format."""
        lines = [
            f"# Deposition Cross-Examination Crucible: {self.target_witness.upper()}",
            f"Matter: {self.matter_title}",
            "",
            "> [!IMPORTANT]",
            "> Rules of Engagement: Do not show the impeaching exhibit during Phase 1 or 2. "
            "Secure an absolute, unequivocal commitment on the record before confronting the witness.",
            "",
        ]

        current_phase = None
        for qid in self.execution_order:
            q = self.questions[qid]
            if q.phase != current_phase:
                current_phase = q.phase
                lines.extend([
                    f"## Phase: {current_phase.value}",
                    "",
                ])

            lines.extend([
                f"### [{q.question_id}] Q: \"{q.question_text}\"",
                f"- **Target Admission:** {q.target_admission}",
            ])
            if q.supporting_exhibit_id:
                lines.append(f"- **Anchored Exhibit:** `{q.supporting_exhibit_id}`")
            if q.if_witness_admits:
                lines.append(f"- *If Admits:* {q.if_witness_admits}")
            if q.if_witness_denies:
                lines.append(f"- *If Denies:* {q.if_witness_denies}")
            lines.append("")

        return "\n".join(lines)
