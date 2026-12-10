from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Rule11AuditReport:
    is_compliant: bool
    risk_score: float  # 0.0 to 1.0 (0.0 = zero risk, 1.0 = severe sanction risk)
    unsupported_allegations: list[str] = field(default_factory=list)
    frivolous_legal_theories: list[str] = field(default_factory=list)
    remediation_recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_compliant": self.is_compliant,
            "risk_score": round(self.risk_score, 4),
            "unsupported_allegations": self.unsupported_allegations,
            "frivolous_legal_theories": self.frivolous_legal_theories,
            "remediation_recommendations": self.remediation_recommendations,
        }


class Rule11ComplianceAuditor:
    """FRCP 11(b) pleading-support checklist (not a compliance determination).

    Flags allegations without evidence or information-and-belief qualification
    (11(b)(3) signal) and theories without statute or citation text (11(b)(2)
    signal). ``risk_score`` is an undocumented heuristic — treat it as a
    review prioritization aid, never as a sanction probability.
    ``strict_evidence_threshold`` is retained for API compatibility and is
    currently unused.
    """

    def __init__(self, strict_evidence_threshold: float = 0.8) -> None:
        self.strict_evidence_threshold = strict_evidence_threshold

    def audit_claim_assertions(
        self,
        allegations: list[dict[str, Any]],
        legal_theories: list[dict[str, Any]],
    ) -> Rule11AuditReport:
        unsupported: list[str] = []
        frivolous: list[str] = []
        remediation: list[str] = []

        for alleg in allegations:
            claim_id = alleg.get("id", "unknown")
            text = alleg.get("text", "")
            # Whitespace-only IDs are not support (FRCP 11(b)(3) signal check).
            raw_ids = alleg.get("evidence_ids", []) or []
            evidence_count = len([x for x in raw_ids if isinstance(x, str) and x.strip()])
            is_information_and_belief = alleg.get("information_and_belief", False)

            if evidence_count == 0 and not is_information_and_belief:
                unsupported.append(f"Allegation [{claim_id}]: '{text}' has 0 evidence citations and no 11(b)(3) qualification")
                remediation.append(f"Tag [{claim_id}] as 'upon information and belief' or attach supporting exhibit")

        for theory in legal_theories:
            name = theory.get("name", "unnamed_theory")
            statute = (theory.get("statute") or "").strip() if isinstance(theory.get("statute"), str) else ""
            common_law = (theory.get("common_law_rule") or "").strip() if isinstance(theory.get("common_law_rule"), str) else ""
            has_statutory_basis = bool(statute or common_law)
            raw_cites = theory.get("citations", []) or []
            case_citations = len([c for c in raw_cites if isinstance(c, str) and c.strip()])

            if not has_statutory_basis and case_citations == 0:
                frivolous.append(f"Legal theory '{name}' lacks both statutory citation and case authority")
                remediation.append(f"Provide controlling or persuasive authority for theory '{name}' or withdraw under 11(b)(2)")

        total_issues = len(unsupported) + len(frivolous)
        total_checked = max(1, len(allegations) + len(legal_theories))
        risk_score = min(1.0, total_issues / total_checked)
        is_compliant = (total_issues == 0)

        return Rule11AuditReport(
            is_compliant=is_compliant,
            risk_score=risk_score,
            unsupported_allegations=unsupported,
            frivolous_legal_theories=frivolous,
            remediation_recommendations=remediation,
        )
