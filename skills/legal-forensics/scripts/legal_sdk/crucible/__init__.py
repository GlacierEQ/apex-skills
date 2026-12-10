"""Crucible subpackage for deposition interrogations, perjury pincers, and Rule 11 verification."""
from legal_sdk.crucible.perjury_pincer import (
    PerjuryPincer,
    PerjuryPincerEngine,
    PincerOutcome,
)
from legal_sdk.crucible.rule11 import (
    Rule11AuditReport,
    Rule11ComplianceAuditor,
)
from legal_sdk.crucible.sequence import (
    DepositionCrucibleSequence,
    DepositionQuestion,
    QuestionPhase,
)

__all__ = [
    "DepositionCrucibleSequence",
    "DepositionQuestion",
    "PerjuryPincer",
    "PerjuryPincerEngine",
    "PincerOutcome",
    "QuestionPhase",
    "Rule11AuditReport",
    "Rule11ComplianceAuditor",
]
