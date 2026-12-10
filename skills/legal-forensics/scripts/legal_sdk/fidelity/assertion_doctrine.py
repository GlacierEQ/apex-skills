from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple


@dataclass
class AssertionAuditFinding:
    line_number: int
    hedged_phrase: str
    category: str
    suggested_assertion: str
    explanation: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "line_number": self.line_number,
            "hedged_phrase": self.hedged_phrase,
            "category": self.category,
            "suggested_assertion": self.suggested_assertion,
            "explanation": self.explanation,
        }


@dataclass
class AssertionReport:
    assertion_index: float
    total_sentences_checked: int
    is_compliant: bool
    findings: List[AssertionAuditFinding] = field(default_factory=list)
    purged_text: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assertion_index": self.assertion_index,
            "total_sentences_checked": self.total_sentences_checked,
            "is_compliant": self.is_compliant,
            "findings_count": len(self.findings),
            "findings": [f.to_dict() for f in self.findings],
            "purged_text": self.purged_text,
        }


class LegalAssertionEngine:

    HEDGE_PATTERNS: List[Tuple[str, str, str, str]] = [
        (
            r"\b(it appears that|it seems that|it appears|it seems)\b",
            "EVIDENTIARY_HEDGE",
            "The record establishes that",
            "Hedging undermines operative pleading; assert the fact directly.",
        ),
        (
            r"\b(may have|might have|could have|may possibly|could possibly)\b",
            "EVIDENTIARY_HEDGE",
            "did in fact",
            "Name the act as executed fact; proof is developed in discovery.",
        ),
        (
            r"\b(we respectfully suggest that|we respectfully submit that the court erred)\b",
            "DEFERENTIAL_WEAKENING",
            "Judge [Actor] acted without jurisdiction and in violation of law",
            "Do not plead deferential suggestions; name the judicial violation plainly.",
        ),
        (
            r"\b(this does not in itself prove|standing alone this does not establish|this alone does not prove)\b",
            "SELF_UNDERMINING_QUALIFIER",
            "This evidence directly demonstrates",
            "Never inject adverse party arguments or qualifiers into operator pleadings.",
        ),
        (
            r"\b(someone in the court|unidentified court personnel|court staff may have mistakenly)\b",
            "UNNAMED_ACTOR_EVASION",
            "Defendant [Name] and Court Clerk [Name]",
            "Refusing to name the adverse actor is a refusal to prosecute.",
        ),
        (
            r"\b(arguably|purportedly|presumably)\b",
            "SPECULATIVE_DILUTION",
            "specifically",
            "Eliminate speculative adverbs that dilute prima facie allegations.",
        ),
    ]

    def audit_text(self, text: str) -> AssertionReport:
        lines = text.splitlines()
        findings: List[AssertionAuditFinding] = []
        purged_lines: List[str] = []

        total_sentences = max(len([s for s in re.split(r"[.!?]+", text) if s.strip()]), 1)

        for line_idx, line in enumerate(lines, start=1):
            purged_line = line
            for pattern, category, replacement, explanation in self.HEDGE_PATTERNS:
                matches = list(re.finditer(pattern, line, flags=re.IGNORECASE))
                for m in matches:
                    matched_text = m.group(0)
                    findings.append(
                        AssertionAuditFinding(
                            line_number=line_idx,
                            hedged_phrase=matched_text,
                            category=category,
                            suggested_assertion=replacement,
                            explanation=explanation,
                        )
                    )
                purged_line = re.sub(pattern, replacement, purged_line, flags=re.IGNORECASE)
            purged_lines.append(purged_line)

        finding_count = len(findings)
        deduction = (float(finding_count) * 0.2) / float(total_sentences)
        score = max(0.0, min(1.0, 1.0 - deduction))
        rounded_index = round(score, 3)
        compliant = finding_count == 0

        return AssertionReport(
            assertion_index=rounded_index,
            total_sentences_checked=total_sentences,
            is_compliant=compliant,
            findings=findings,
            purged_text="\n".join(purged_lines),
        )

    def enforce_unhedged_allegation(self, actor: str, action: str, legal_standard: str) -> str:
        clean_actor = actor.strip()
        clean_action = action.strip()
        clean_std = legal_standard.strip()
        return f"{clean_actor} {clean_action} in direct violation of {clean_std}."
