"""Forensics subpackage for chronology alignment, contradiction detection, impossibility analysis, Bates stamping, court record audits, redaction auditing, and citation extraction."""
from legal_sdk.forensics.bates import BatesEngine, BatesRange
from legal_sdk.forensics.citation_extractor import (
    CitationAuditReport,
    CitationCategory,
    ExtractedCitation,
    LegalCitationExtractor,
)
from legal_sdk.forensics.contradictions import ContradictionEngine
from legal_sdk.forensics.court_record import CourtRecordAuditor, DocketAnomaly, DocketAnomalyType
from legal_sdk.forensics.impossibility import ImpossibilityDetector
from legal_sdk.forensics.redaction_audit import (
    RedactionAuditor,
    RedactionAuditReport,
    RedactionDefectType,
    RedactionFinding,
)
from legal_sdk.forensics.timeline import ForensicTimeline

__all__ = [
    "BatesEngine",
    "BatesRange",
    "CitationAuditReport",
    "CitationCategory",
    "ContradictionEngine",
    "CourtRecordAuditor",
    "DocketAnomaly",
    "DocketAnomalyType",
    "ExtractedCitation",
    "ForensicTimeline",
    "ImpossibilityDetector",
    "LegalCitationExtractor",
    "RedactionAuditReport",
    "RedactionAuditor",
    "RedactionDefectType",
    "RedactionFinding",
]
