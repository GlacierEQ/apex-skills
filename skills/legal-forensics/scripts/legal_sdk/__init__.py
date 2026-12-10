"""APEX Sovereign Legal Capability SDK (legal_sdk).

Industrial-grade legal capability engines:
- Fidelity & Accusation-to-Proof (12-stage non-inverting pipeline)
- Electronic Evidence & FRE 902(13)/(14) Certification Manifests
- Evidence Matrix & Proposition Crosswalk (Bidirectional mapping)
- Forensic Chronology, Contradictions, Impossibility, and Bates Stamping
- Court Record Forensics & Docket Tampering Audits
- Legal Assertion Doctrine & Hedge-Purging Engine
- Statutory Cause of Action Modelers (RICO, § 1983, CFAA, Void Orders, FTCA)
- Judicial Malfeasance, Mandatory Recusal, Immunity Piercing, and Mandamus
- Deposition Cross-Examination Crucible & Impeachment Outlines (FRE 607/613)
- 28-Line Numbered Legal Pleading Assembly (confirm local rules)
- Statutory Trebling Damages & Adverse Exposure Matrix
- Redaction Auditing (x-ray) & Legal Citation Extraction (eyecite)
"""

from legal_sdk.attribution import (
    Attribution,
    DirectAttributionEngine,
    JudicialOffenderFinding,
)
from legal_sdk.claims import (
    AdministrativeTortClaim,
    CauseOfAction,
    CFAAClaim,
    CivilRICOClaim,
    FraudUponCourtClaim,
    JudicialDisqualificationClaim,
    JudicialImmunityPiercingClaim,
    Section1983Claim,
    StatutoryElement,
    VoidOrderClaim,
    WritOfMandamusPetition,
)
from legal_sdk.cloud import (
    CloudEvidenceIngester,
    CloudIngestionResult,
    CloudMeshFederation,
    CloudProvider,
    CloudRemote,
    CloudStorageManager,
    IngestedEvidenceItem,
)
from legal_sdk.crosswalk import (
    CrosswalkEntry,
    DiscoverySynthesizer,
    EvidenceMatrixCrosswalk,
    PropositionGraph,
    PropositionNode,
    PropositionStatus,
)
from legal_sdk.crucible import (
    DepositionCrucibleSequence,
    DepositionQuestion,
    PerjuryPincer,
    PerjuryPincerEngine,
    PincerOutcome,
    QuestionPhase,
    Rule11AuditReport,
    Rule11ComplianceAuditor,
)
from legal_sdk.damages import (
    DamagesCalculator,
    DefendantExposureProfile,
    ExposureMatrixEngine,
)
from legal_sdk.evidence import (
    ChainOfCustodyLedger,
    FRE902Engine,
    SpoliationDetector,
    SpoliationFinding,
)
from legal_sdk.exporters import (
    LegalDocumentExporter,
)
from legal_sdk.fidelity import (
    LEGAL_OPERATOR_INVARIANTS,
    PIPELINE_STAGES,
    REQUIRED_ADVANCE_POLICIES,
    AccusationToProofPipeline,
    AssertionAuditFinding,
    AssertionReport,
    CapabilityNonDiminutionEngine,
    FidelityInvariantChecker,
    LegalAssertionEngine,
)
from legal_sdk.forensics import (
    BatesEngine,
    BatesRange,
    CitationAuditReport,
    CitationCategory,
    ContradictionEngine,
    CourtRecordAuditor,
    DocketAnomaly,
    DocketAnomalyType,
    ExtractedCitation,
    ForensicTimeline,
    ImpossibilityDetector,
    LegalCitationExtractor,
    RedactionAuditor,
    RedactionAuditReport,
    RedactionDefectType,
    RedactionFinding,
)
from legal_sdk.intelligence import CaseIntelligenceEngine, CaseIntelligenceResult
from legal_sdk.knowledge import DISCLAIMER as LEGAL_DISCLAIMER
from legal_sdk.knowledge import KNOWLEDGE, get_knowledge_section, statute_table
from legal_sdk.mesh import (
    HolographicMeshDatabase,
    MeshMatter,
)
from legal_sdk.pleadings import (
    CourtCaptionGenerator,
    Pleading28LineFormatter,
    PleadingAssembler,
)
from legal_sdk.proactive import (
    ProactiveFinding,
    ProactiveLegalReasoningEngine,
)
from legal_sdk.sources import (
    CloudDataSource,
    DataSource,
    KnowledgeSource,
    ResearchSource,
    SourceRecord,
    SourceRegistry,
)
from legal_sdk.types import (
    CauseOfActionEvaluation,
    Contradiction,
    CustodyAction,
    CustodyEntry,
    DamagesItem,
    DamagesSummary,
    DiscoveryTarget,
    ElementEvaluation,
    EvidenceItem,
    EvidenceType,
    FidelityReport,
    ForensicEvent,
    FRE902Manifest,
    ImpossibilityFinding,
    PipelineStage,
    StandardOfProof,
)

__version__ = "1.5.0"
__all__ = [
    # Knowledge
    "KNOWLEDGE",
    "LEGAL_DISCLAIMER",
    "get_knowledge_section",
    "statute_table",
    # Types
    "EvidenceItem",
    "EvidenceType",
    "CustodyAction",
    "CustodyEntry",
    "FRE902Manifest",
    "DiscoveryTarget",
    "PipelineStage",
    "FidelityReport",
    "ForensicEvent",
    "Contradiction",
    "ImpossibilityFinding",
    "CauseOfActionEvaluation",
    "ElementEvaluation",
    "DamagesItem",
    "DamagesSummary",
    "StandardOfProof",
    # Fidelity
    "LEGAL_OPERATOR_INVARIANTS",
    "FidelityInvariantChecker",
    "PIPELINE_STAGES",
    "AccusationToProofPipeline",
    "REQUIRED_ADVANCE_POLICIES",
    "CapabilityNonDiminutionEngine",
    "LegalAssertionEngine",
    "AssertionReport",
    "AssertionAuditFinding",
    # Evidence
    "FRE902Engine",
    "ChainOfCustodyLedger",
    "SpoliationDetector",
    "SpoliationFinding",
    # Crosswalk
    "CrosswalkEntry",
    "EvidenceMatrixCrosswalk",
    "PropositionGraph",
    "PropositionNode",
    "PropositionStatus",
    "DiscoverySynthesizer",
    # Forensics
    "ForensicTimeline",
    "ContradictionEngine",
    "ImpossibilityDetector",
    "BatesEngine",
    "BatesRange",
    "CourtRecordAuditor",
    "DocketAnomaly",
    "DocketAnomalyType",
    "LegalCitationExtractor",
    "CitationCategory",
    "ExtractedCitation",
    "CitationAuditReport",
    "RedactionAuditor",
    "RedactionDefectType",
    "RedactionFinding",
    "RedactionAuditReport",
    # Claims
    "CauseOfAction",
    "StatutoryElement",
    "CivilRICOClaim",
    "Section1983Claim",
    "CFAAClaim",
    "FraudUponCourtClaim",
    "AdministrativeTortClaim",
    "JudicialDisqualificationClaim",
    "VoidOrderClaim",
    "JudicialImmunityPiercingClaim",
    "WritOfMandamusPetition",
    # Crucible
    "DepositionCrucibleSequence",
    "DepositionQuestion",
    "QuestionPhase",
    "PerjuryPincer",
    "PerjuryPincerEngine",
    "PincerOutcome",
    "Rule11ComplianceAuditor",
    "Rule11AuditReport",
    # Pleadings
    "Pleading28LineFormatter",
    "CourtCaptionGenerator",
    "PleadingAssembler",
    "LegalDocumentExporter",
    # Damages
    "DamagesCalculator",
    "DefendantExposureProfile",
    "ExposureMatrixEngine",
    # Intelligence
    "CaseIntelligenceEngine",
    "CaseIntelligenceResult",
    # Sources
    "CloudDataSource",
    "DataSource",
    "KnowledgeSource",
    "ResearchSource",
    "SourceRecord",
    "SourceRegistry",
    # Mesh
    "HolographicMeshDatabase",
    "MeshMatter",
    # Cloud
    "CloudProvider",
    "CloudRemote",
    "CloudStorageManager",
    "CloudEvidenceIngester",
    "CloudIngestionResult",
    "IngestedEvidenceItem",
    "CloudMeshFederation",
    # Attribution
    "Attribution",
    "DirectAttributionEngine",
    "JudicialOffenderFinding",
    "ProactiveFinding",
    "ProactiveLegalReasoningEngine",
]
