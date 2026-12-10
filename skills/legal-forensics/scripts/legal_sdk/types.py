"""Core domain types and data contracts for the APEX Legal SDK."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class StandardOfProof(str, Enum):
    PREPONDERANCE = "preponderance_of_evidence"
    CLEAR_AND_CONVINCING = "clear_and_convincing"
    BEYOND_REASONABLE_DOUBT = "beyond_reasonable_doubt"
    PROBABLE_CAUSE = "probable_cause"
    PRIMA_FACIE = "prima_facie"


class EvidenceType(str, Enum):
    DOCUMENT = "document"
    AUDIO = "audio"
    VIDEO = "video"
    TRANSCRIPT = "transcript"
    ELECTRONIC_RECORD = "electronic_record"
    FORENSIC_EXTRACTION = "forensic_extraction"
    METADATA_MANIFEST = "metadata_manifest"
    SWORN_DECLARATION = "sworn_declaration"


class CustodyAction(str, Enum):
    COLLECTED = "COLLECTED"
    HASH_VERIFIED = "HASH_VERIFIED"
    TRANSFERRED = "TRANSFERRED"
    ANALYZED = "ANALYZED"
    SEALED = "SEALED"
    TETHERED_TO_PLEADING = "TETHERED_TO_PLEADING"


@dataclass
class CustodyEntry:
    timestamp: str
    actor: str
    action: CustodyAction
    details: str
    sha256_at_step: str
    verified: bool = True


@dataclass
class EvidenceItem:
    item_id: str
    description: str
    source_path: Optional[str] = None
    evidence_type: EvidenceType = EvidenceType.ELECTRONIC_RECORD
    sha256: str = ""
    sha512: Optional[str] = None
    byte_size: int = 0
    created_at: Optional[str] = None
    bates_number: Optional[str] = None
    fre_rule: str = "FRE 902(13)/(14)"
    custody_chain: List[CustodyEntry] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Empty stays allowed (placeholder); non-empty must be a 64-hex SHA-256.
        if self.sha256:
            s = self.sha256.strip().lower()
            if len(s) != 64 or any(c not in "0123456789abcdef" for c in s):
                raise ValueError(f"sha256 must be 64 hex chars: {self.sha256!r}")
            if self.byte_size < 0:
                raise ValueError(f"byte_size must be >= 0: {self.byte_size!r}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "description": self.description,
            "source_path": self.source_path,
            "evidence_type": self.evidence_type.value if isinstance(self.evidence_type, EvidenceType) else self.evidence_type,
            "sha256": self.sha256,
            "sha512": self.sha512,
            "byte_size": self.byte_size,
            "created_at": self.created_at,
            "bates_number": self.bates_number,
            "fre_rule": self.fre_rule,
            "custody_chain": [
                {
                    "timestamp": c.timestamp,
                    "actor": c.actor,
                    "action": c.action.value if isinstance(c.action, CustodyAction) else c.action,
                    "details": c.details,
                    "sha256_at_step": c.sha256_at_step,
                    "verified": c.verified,
                }
                for c in self.custody_chain
            ],
            "metadata": self.metadata,
        }


@dataclass
class FRE902Manifest:
    manifest_id: str
    case_identifier: str
    declarant_name: str
    declarant_title: str
    generated_at: str
    exhibits: List[EvidenceItem] = field(default_factory=list)
    overall_sha256: str = ""
    certification_text: str = ""
    is_valid: bool = True
    errors: List[str] = field(default_factory=list)


@dataclass
class DiscoveryTarget:
    target_id: str
    missing_fact: str
    target_entity: str
    discovery_vehicle: str  # RFP, Interrogatory, Rule 45 Subpoena, 30(b)(6) Deposition
    specific_materials_sought: List[str] = field(default_factory=list)
    relevance_basis: str = ""
    anticipated_objection: str = ""
    overcoming_argument: str = ""


@dataclass
class PipelineStage:
    stage_name: str
    order_index: int
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    verified: bool = False
    validation_notes: List[str] = field(default_factory=list)


@dataclass
class FidelityReport:
    ok: bool
    objective: str
    stages_evaluated: int
    stages_passed: int
    invariants_checked: int
    invariants_passed: int
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    stage_results: Dict[str, bool] = field(default_factory=dict)


@dataclass
class ForensicEvent:
    event_id: str
    timestamp: str  # ISO 8601 or HH:MM:SS
    epoch_timestamp: Optional[float] = None
    source_name: str = ""
    actor: str = ""
    location: Optional[str] = None
    action_description: str = ""
    verbatim_text: Optional[str] = None
    evidence_item_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Contradiction:
    contradiction_id: str
    actor: str
    topic: str
    event_a_id: str
    event_a_claim: str
    event_a_source: str
    event_b_id: str
    event_b_claim: str
    event_b_source: str
    inconsistency_type: str  # STATEMENT_VS_STATEMENT, STATEMENT_VS_RECORD, TEMPORAL_IMPOSSIBILITY
    impeachment_utility: str
    severity: str = "HIGH"  # CRITICAL, HIGH, MEDIUM


@dataclass
class ImpossibilityFinding:
    finding_id: str
    actor: str
    start_event_id: str
    end_event_id: str
    elapsed_seconds: float
    distance_miles: Optional[float] = None
    required_speed_mph: Optional[float] = None
    is_physically_impossible: bool = True
    explanation: str = ""


@dataclass
class ElementEvaluation:
    element_id: str
    element_name: str
    statutory_cite: str
    burden_met: bool
    supporting_facts: List[str] = field(default_factory=list)
    supporting_evidence_ids: List[str] = field(default_factory=list)
    counter_arguments: List[str] = field(default_factory=list)
    discovery_needs: List[str] = field(default_factory=list)


@dataclass
class CauseOfActionEvaluation:
    claim_id: str
    claim_name: str
    statute_or_doctrine: str
    jurisdiction: str
    elements: List[ElementEvaluation] = field(default_factory=list)
    is_viable: bool = False
    rebuttal_strategy: str = ""
    viable_actors: List[str] = field(default_factory=list)
    total_statutory_basis: str = ""


@dataclass
class DamagesItem:
    item_id: str
    category: str  # ECONOMIC, NON_ECONOMIC, PUNITIVE, STATUTORY_TREBLE
    description: str
    base_amount: float
    is_treble_eligible: bool = False
    treble_multiplier: float = 1.0
    prejudgment_interest_eligible: bool = False
    annual_interest_rate: float = 0.0
    interest_start_date: Optional[str] = None


@dataclass
class DamagesSummary:
    total_base_economic: float
    total_base_non_economic: float
    total_trebled_additional: float
    total_statutory_penalties: float
    total_prejudgment_interest: float
    grand_total_exposure: float
    items: List[DamagesItem] = field(default_factory=list)
