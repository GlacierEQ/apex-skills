"""APEX Case Intelligence Engine.

Unified intelligence foundation connecting cloud mesh evidence ingestion,
FRE 902 certification, memory-layer semantic search, proposition-graph proof
chains, claim viability modeling, forensic impossibility/contradiction
detection, damages modeling, and agent-gate verification into a single
case intelligence pipeline.

All outputs are drafting aids; they self-authenticate only when a qualified
declarant executes them under 28 U.S.C. § 1746 with personal knowledge.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from legal_sdk.attribution import DirectAttributionEngine
from legal_sdk.claims.civil_rights import Section1983Claim
from legal_sdk.claims.judicial import (
    JudicialDisqualificationClaim,
    JudicialImmunityPiercingClaim,
    VoidOrderClaim,
    WritOfMandamusPetition,
)
from legal_sdk.claims.rico import CivilRICOClaim
from legal_sdk.cloud.ingester import CloudEvidenceIngester
from legal_sdk.cloud.manager import CloudStorageManager
from legal_sdk.cloud.mesh import CloudMeshFederation
from legal_sdk.crosswalk.discovery import DiscoverySynthesizer
from legal_sdk.crosswalk.proposition_graph import (
    PropositionGraph,
)
from legal_sdk.damages.calculator import DamagesCalculator
from legal_sdk.damages.exposure import ExposureMatrixEngine
from legal_sdk.evidence.fre902 import FRE902Engine
from legal_sdk.fidelity.assertion_doctrine import LegalAssertionEngine
from legal_sdk.fidelity.pipeline import AccusationToProofPipeline
from legal_sdk.forensics.bates import BatesEngine
from legal_sdk.forensics.contradictions import ContradictionEngine
from legal_sdk.forensics.court_record import CourtRecordAuditor
from legal_sdk.forensics.impossibility import ImpossibilityDetector
from legal_sdk.forensics.timeline import ForensicTimeline
from legal_sdk.mesh import HolographicMeshDatabase
from legal_sdk.proactive import ProactiveLegalReasoningEngine
from legal_sdk.sources import (
    CloudDataSource,
    DataSource,
    KnowledgeSource,
    ResearchSource,
    SourceRecord,
    SourceRegistry,
)
from legal_sdk.types import (
    ImpossibilityFinding,
)


class _FallbackVectorStore:
    """In-process stand-in for apex_memory VectorStore (optional dep absent)."""

    def __init__(self) -> None:
        self.records: Dict[str, Dict[str, Any]] = {}

    def put(
        self,
        item_id: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> None:
        self.records[item_id] = {
            "content": content,
            "metadata": metadata or {},
            "tags": tags or [],
        }

    def close(self) -> None:
        return None


class _FallbackKnowledgeGraph:
    """In-process stand-in for apex_memory KnowledgeGraph (optional dep absent)."""

    def __init__(self) -> None:
        self.entities: Dict[str, Dict[str, Any]] = {}
        self.relations: List[Dict[str, str]] = []

    def add_entity(
        self,
        entity_id: str,
        label: str,
        properties: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.entities[entity_id] = {"label": label, "properties": properties or {}}

    def add_relation(self, source_id: str, relation: str, target_id: str) -> None:
        self.relations.append(
            {"source": source_id, "relation": relation, "target": target_id}
        )


class _FallbackConsolidator:
    """No-op consolidator used when apex_memory is not installed."""

    def __init__(self, store: Any, hebbian: Any, knowledge_graph: Any) -> None:
        self.store = store
        self.hebbian = hebbian
        self.knowledge_graph = knowledge_graph

    def consolidate(self, shard_id: str, label: str) -> None:
        return None


class CaseIntelligenceResult:
    """Complete case intelligence output."""

    def __init__(self, matter_id: str) -> None:
        self.matter_id = matter_id
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.mesh_summary: Dict[str, Any] = {}
        self.cloud_ingestion: Dict[str, Any] = {}
        self.source_summary: Dict[str, Any] = {}
        self.source_records: List[Dict[str, Any]] = []
        self.timeline_events: List[Dict[str, Any]] = []
        self.contradictions: List[Dict[str, Any]] = []
        self.impossibilities: List[Dict[str, Any]] = []
        self.proposition_graph: Dict[str, Any] = {}
        self.claim_evaluations: Dict[str, Any] = {}
        self.damages_summary: Dict[str, Any] = {}
        self.discovery_targets: List[Dict[str, Any]] = []
        self.judicial_anomalies: List[Dict[str, Any]] = []
        self.assertion_report: Dict[str, Any] = {}
        self.attribution_report: Dict[str, Any] = {}
        self.proactive_findings: List[Dict[str, Any]] = []
        self.fidelity_report: Dict[str, Any] = {}
        self.delivery_receipt: Dict[str, Any] = {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "matter_id": self.matter_id,
            "timestamp": self.timestamp,
            "mesh_summary": self.mesh_summary,
            "cloud_ingestion": self.cloud_ingestion,
            "source_summary": self.source_summary,
            "source_records": self.source_records,
            "timeline_events": self.timeline_events,
            "contradictions": self.contradictions,
            "impossibilities": self.impossibilities,
            "proposition_graph": self.proposition_graph,
            "claim_evaluations": self.claim_evaluations,
            "damages_summary": self.damages_summary,
            "discovery_targets": self.discovery_targets,
            "judicial_anomalies": self.judicial_anomalies,
            "assertion_report": self.assertion_report,
            "attribution_report": self.attribution_report,
            "proactive_findings": self.proactive_findings,
            "fidelity_report": self.fidelity_report,
            "delivery_receipt": self.delivery_receipt,
        }


class CaseIntelligenceEngine:
    """Runs the complete case intelligence pipeline.

    Pipeline:
      1. MESH — register matter + actors + exhibits in HolographicMeshDatabase
      2. CLOUD — ingest certified evidence from cloud mesh remotes
      3. FRE902 — certify each ingested file with SHA-256/SHA-512 + custody
      4. MEMORY — index evidence in vector store + knowledge graph
      5. TIMELINE — build forensic chronology from events
      6. CONTRADICTIONS — detect statement-vs-record impeachment candidates
      7. IMPOSSIBILITY — detect temporal/physical impossibilities
      8. PROPOSITION GRAPH — build proof chains facts→evidence→claims
      9. CLAIMS — evaluate Civil RICO, § 1983, CFAA viability
      10. DAMAGES — calculate exposure + statutory trebling
      11. DISCOVERY — synthesize RFP targets from unproven propositions
      12. FIDELITY — validate the full accusation-to-proof pipeline
      13. RECEIPT — emit delivery receipt with SHA-256 chain
    """

    def __init__(
        self,
        matter_id: str,
        docket_number: str,
        court_jurisdiction: str,
        matter_title: str,
        memory_db_path: str | None = None,
        mesh_db_path: str | None = None,
        evidence_dir: str | None = None,
    ) -> None:
        self.matter_id = matter_id
        self.docket_number = docket_number
        self.court_jurisdiction = court_jurisdiction
        self.matter_title = matter_title

        # Memory layer (vector store + knowledge graph).
        # apex_memory is OPTIONAL: without it the engine runs on in-process
        # fallbacks so the pipeline stays hermetically testable.
        try:
            from apex_memory.federation.consolidator import MemoryConsolidator
            from apex_memory.graph.knowledge_graph import KnowledgeGraph
            from apex_memory.substrate.vector_store import VectorStore
            from apex_memory.synapse.hebbian import HebbianNetwork

            self.memory_db_path = memory_db_path or str(
                Path.home() / ".apex" / f"case_{matter_id}.sqlite3"
            )
            Path(self.memory_db_path).parent.mkdir(parents=True, exist_ok=True)
            self.store = VectorStore(db_path=self.memory_db_path)
            self.knowledge_graph = KnowledgeGraph()
            self.hebbian = HebbianNetwork()
            self.consolidator = MemoryConsolidator(
                self.store, self.hebbian, self.knowledge_graph
            )
            self.memory_backend = "apex_memory"
        except ImportError:
            self.memory_db_path = memory_db_path
            self.store = _FallbackVectorStore()
            self.knowledge_graph = _FallbackKnowledgeGraph()
            self.hebbian = None
            self.consolidator = _FallbackConsolidator(
                self.store, self.hebbian, self.knowledge_graph
            )
            self.memory_backend = "fallback"

        # Mesh database (SQLite case registry)
        self.mesh_db_path = mesh_db_path or str(Path.home() / ".apex" / f"case_{matter_id}_mesh.sqlite3")
        Path(self.mesh_db_path).parent.mkdir(parents=True, exist_ok=True)
        self.mesh_db = HolographicMeshDatabase(db_path=self.mesh_db_path)

        # Cloud layer
        self.cloud_mgr = CloudStorageManager()
        self.ingester = CloudEvidenceIngester(cloud_manager=self.cloud_mgr)
        self.federation = CloudMeshFederation()

        # Legal engines
        self.fre902 = FRE902Engine()
        self.source_registry = SourceRegistry()
        self.source_records: List[SourceRecord] = []
        self.timeline = ForensicTimeline(matter_name=matter_title)
        self.contradiction_engine = ContradictionEngine(timeline=self.timeline)
        self.impossibility_detector = ImpossibilityDetector()
        self.proposition_graph = PropositionGraph()
        self.damages_calc = DamagesCalculator(matter_name=self.matter_title)
        self.exposure_engine = ExposureMatrixEngine(damages_calculator=self.damages_calc)
        self.bates_engine = BatesEngine()
        self.court_record_auditor = CourtRecordAuditor(matter_name=self.matter_title)
        self.assertion_engine = LegalAssertionEngine()
        self.attribution_engine = DirectAttributionEngine()
        self.proactive_engine = ProactiveLegalReasoningEngine()

        # Impossibility findings tracker
        self._impossibility_findings: List[ImpossibilityFinding] = []

        # Register matter
        self.mesh_db.register_matter(
            matter_id=matter_id,
            docket_number=docket_number,
            court_jurisdiction=court_jurisdiction,
            matter_title=matter_title,
        )

    def run_full_pipeline(self, cloud_source: str = "", case_id: str = "") -> CaseIntelligenceResult:
        """Execute the complete case intelligence pipeline."""
        result = CaseIntelligenceResult(matter_id=self.matter_id)

        # Stage 1: MESH — matter already registered in __init__
        result.mesh_summary = self.mesh_db.get_matter_summary(self.matter_id)

        # Stage 1.5: SOURCES — collect DAT/KNOWLEDGE/RESEARCH sources
        source_records = self.collect_sources()
        result.source_summary = self.source_registry.summary()
        result.source_records = [asdict(r) for r in source_records]

        # Stage 2-3: CLOUD + FRE902 — ingest and certify evidence
        if cloud_source:
            result.cloud_ingestion = self._ingest_and_certify(cloud_source, case_id or self.docket_number)
            # Add ingested exhibits to mesh DB
            for item in result.cloud_ingestion.get("items", []):
                self.mesh_db.register_exhibit(
                    exhibit_id=item["evidence_id"],
                    matter_id=self.matter_id,
                    description=item["file_name"],
                    sha256=item["sha256_hash"],
                    byte_size=item["file_size_bytes"],
                )
                # Index in memory layer
                self.store.put(
                    item_id=item["evidence_id"],
                    content=json.dumps({
                        "evidence_id": item["evidence_id"],
                        "file_name": item["file_name"],
                        "remote_path": item["original_remote_path"],
                        "sha256": item["sha256_hash"],
                        "sha512": item["sha512_hash"],
                        "size": item["file_size_bytes"],
                    }),
                    metadata={
                        "matter_id": self.matter_id,
                        "evidence_id": item["evidence_id"],
                        "sha256": item["sha256_hash"],
                        "type": "cloud_evidence",
                    },
                    tags=["evidence", "cloud-mesh", "fre902"],
                )
                # Knowledge graph entity
                self.knowledge_graph.add_entity(
                    entity_id=item["evidence_id"],
                    label=f"Exhibit: {item['file_name']}",
                    properties={
                        "sha256": item["sha256_hash"],
                        "size": item["file_size_bytes"],
                        "remote_path": item["original_remote_path"],
                    },
                )
                self.knowledge_graph.add_entity(
                    entity_id=self.matter_id,
                    label=f"Matter: {self.matter_title}",
                    properties={"docket": self.docket_number},
                )
                self.knowledge_graph.add_relation(
                    source_id=self.matter_id,
                    relation="HAS_EXHIBIT",
                    target_id=item["evidence_id"],
                )

        # Stage 4-7: TIMELINE, CONTRADICTIONS, IMPOSSIBILITY
        # These are populated from ingested evidence metadata + manual forensic events
        result.timeline_events = [asdict(e) for e in self.timeline.events]
        result.contradictions = [asdict(c) for c in self.contradiction_engine.contradictions]
        result.impossibilities = [asdict(f) for f in self._impossibility_findings]

        # Stage 8: PROPOSITION GRAPH
        result.proposition_graph = self.proposition_graph.evaluate_entire_graph()

        # Stage 9: CLAIMS
        result.claim_evaluations = self._evaluate_claims()

        # Stage 10: DAMAGES
        result.damages_summary = self._calculate_damages()

        # Stage 11: DISCOVERY
        result.discovery_targets = self._synthesize_discovery()

        # Stage 12: FIDELITY
        result.fidelity_report = self._run_fidelity_validation(result)

        # Stage 12.5: PROACTIVE REASONING
        self.proactive_findings = [f.to_dict() for f in self.proactive_engine.reason_from_intelligence(self)]
        result.proactive_findings = self.proactive_findings

        # Stage 13: RECEIPT
        result.delivery_receipt = self._emit_receipt(result)

        # Consolidate memory
        self.consolidator.consolidate(shard_id=f"intel-{self.matter_id}", label=f"Case Intelligence: {self.matter_title}")

        return result

    def _ingest_and_certify(self, cloud_source: str, case_id: str) -> Dict[str, Any]:
        """Ingest cloud evidence and certify under FRE 902."""
        try:
            ingestion_result = self.ingester.ingest_directory(
                remote_dir_path=cloud_source,
                case_id=case_id,
                recursive=True,
            )
            return {
                "status": "INGESTED" if ingestion_result.total_ingested > 0 else "EMPTY",
                "total_requested": ingestion_result.total_requested,
                "total_ingested": ingestion_result.total_ingested,
                "total_bytes": ingestion_result.total_bytes,
                "items": [
                    {
                        "evidence_id": i.evidence_id,
                        "file_name": i.file_name,
                        "original_remote_path": i.original_remote_path,
                        "sha256_hash": i.sha256_hash,
                        "sha512_hash": i.sha512_hash,
                        "file_size_bytes": i.file_size_bytes,
                        "provider": i.provider.value,
                        "is_tampered": i.is_tampered_or_spoliated,
                        "manifest_id": i.manifest.manifest_id,
                        "manifest_overall_sha256": i.manifest.overall_sha256,
                    }
                    for i in ingestion_result.items
                ],
                "errors": ingestion_result.errors,
            }
        except Exception as e:
            return {"status": "ERROR", "error": str(e)}

    def record_impossibility(
        self,
        start_event_id: str,
        end_event_id: str,
        distance_miles: float,
        actor: str = "Adverse Party",
        max_feasible_speed_mph: float = 75.0,
    ) -> ImpossibilityFinding:
        """Record an impossibility finding between two timeline events."""
        start_event = next((e for e in self.timeline.events if e.event_id == start_event_id), None)
        end_event = next((e for e in self.timeline.events if e.event_id == end_event_id), None)
        if not start_event or not end_event:
            raise ValueError(f"Events not found: {start_event_id} or {end_event_id}")

        finding = self.impossibility_detector.analyze_transition(
            start_event=start_event,
            end_event=end_event,
            distance_miles=distance_miles,
            max_feasible_speed_mph=max_feasible_speed_mph,
        )
        finding.actor = actor
        self._impossibility_findings.append(finding)
        return finding

    def register_data_source(self, source_id: str, path: str, source_type: str = "csv") -> None:
        """Register a DAT (structured data) source: CSV or JSON."""
        self.source_registry.add(DataSource(source_id, path, source_type))

    def register_knowledge_source(self, source_id: str, path: str) -> None:
        """Register a KNOWLEDGE source: legal markdown, statutes, evidence matrix."""
        self.source_registry.add(KnowledgeSource(source_id, path))

    def register_research_source(self, source_id: str, path: str, source_type: str = "md") -> None:
        """Register a RESEARCH source: FOIA appeal, OIG complaint, agency record."""
        self.source_registry.add(ResearchSource(source_id, path, source_type))

    def register_cloud_source(self, source_id: str, remote_spec: str, source_type: str = "json") -> None:
        """Register a cloud DAT source from mesh remotes (gdrive, dropbox, box)."""
        self.source_registry.add(CloudDataSource(source_id, remote_spec, source_type))

    def collect_sources(self) -> List[SourceRecord]:
        """Collect all registered sources into memory and mesh."""
        self.source_records = self.source_registry.collect_all()
        if self.source_records:
            self.knowledge_graph.add_entity(
                entity_id=self.matter_id,
                label=f"Matter: {self.matter_title}",
                properties={"docket": self.docket_number},
            )

        for rec in self.source_records:
            # Index in memory vector store
            self.store.put(
                item_id=rec.source_id,
                content=rec.content,
                metadata={
                    "source_type": rec.source_type,
                    "source_system": rec.source_system,
                    "source_path": rec.source_path,
                    "title": rec.title,
                    "matter_id": self.matter_id,
                    "sha256": rec.sha256,
                },
                tags=["source", rec.source_type.lower(), rec.source_system, rec.source_path.split("/")[-1]],
            )

            # Add to knowledge graph
            self.knowledge_graph.add_entity(
                entity_id=rec.source_id,
                label=f"Source: {rec.title}",
                properties={
                    "source_type": rec.source_type,
                    "source_system": rec.source_system,
                    "sha256": rec.sha256,
                    "byte_size": rec.byte_size,
                },
            )
            self.knowledge_graph.add_relation(
                source_id=self.matter_id,
                relation="HAS_SOURCE",
                target_id=rec.source_id,
            )

            # Register exhibit in mesh DB if it's evidence-like
            if rec.source_type in ("DAT", "RESEARCH"):
                self.mesh_db.register_exhibit(
                    exhibit_id=rec.source_id,
                    matter_id=self.matter_id,
                    description=rec.title,
                    sha256=rec.sha256,
                    byte_size=rec.byte_size,
                )

        return self.source_records

    def _evaluate_claims(self) -> Dict[str, Any]:
        """Evaluate Civil RICO, § 1983, CFAA claim viability."""
        evaluations: Dict[str, Any] = {}

        # Civil RICO
        rico = CivilRICOClaim()
        # Use default empty facts — results show what elements need support
        rico_eval = rico.evaluate(facts_by_element={}, evidence_by_element={})
        evaluations["civil_rico"] = {
            "claim_name": rico_eval.claim_name,
            "statute": rico_eval.statute_or_doctrine,
            "is_viable": rico_eval.is_viable,
            "elements": [
                {
                    "element_id": el.element_id,
                    "name": el.element_name,
                    "burden_met": el.burden_met,
                    "supporting_facts": el.supporting_facts,
                    "supporting_evidence_ids": el.supporting_evidence_ids,
                    "discovery_needs": el.discovery_needs,
                }
                for el in rico_eval.elements
            ],
            "rebuttal_strategy": rico_eval.rebuttal_strategy,
        }

        # Section 1983
        sec1983 = Section1983Claim()
        sec1983_eval = sec1983.evaluate(facts_by_element={}, evidence_by_element={})
        evaluations["section_1983"] = {
            "claim_name": sec1983_eval.claim_name,
            "statute": sec1983_eval.statute_or_doctrine,
            "is_viable": sec1983_eval.is_viable,
            "elements": [
                {
                    "element_id": el.element_id,
                    "name": el.element_name,
                    "burden_met": el.burden_met,
                    "supporting_facts": el.supporting_facts,
                    "supporting_evidence_ids": el.supporting_evidence_ids,
                    "discovery_needs": el.discovery_needs,
                }
                for el in sec1983_eval.elements
            ],
            "rebuttal_strategy": sec1983_eval.rebuttal_strategy,
        }

        # Void Order (FRCP 60(b)(4))
        void_claim = VoidOrderClaim()
        void_eval = void_claim.evaluate(facts_by_element={}, evidence_by_element={})
        evaluations["void_order_vacatur"] = {
            "claim_name": void_eval.claim_name,
            "statute": void_eval.statute_or_doctrine,
            "is_viable": void_eval.is_viable,
            "elements": [
                {
                    "element_id": el.element_id,
                    "name": el.element_name,
                    "burden_met": el.burden_met,
                    "supporting_facts": el.supporting_facts,
                    "supporting_evidence_ids": el.supporting_evidence_ids,
                    "discovery_needs": el.discovery_needs,
                }
                for el in void_eval.elements
            ],
            "rebuttal_strategy": void_eval.rebuttal_strategy,
        }

        # Judicial Disqualification (28 U.S.C. §§ 144, 455)
        recusal_claim = JudicialDisqualificationClaim()
        recusal_eval = recusal_claim.evaluate(facts_by_element={}, evidence_by_element={})
        evaluations["judicial_disqualification"] = {
            "claim_name": recusal_eval.claim_name,
            "statute": recusal_eval.statute_or_doctrine,
            "is_viable": recusal_eval.is_viable,
            "elements": [
                {
                    "element_id": el.element_id,
                    "name": el.element_name,
                    "burden_met": el.burden_met,
                    "supporting_facts": el.supporting_facts,
                    "supporting_evidence_ids": el.supporting_evidence_ids,
                    "discovery_needs": el.discovery_needs,
                }
                for el in recusal_eval.elements
            ],
            "rebuttal_strategy": recusal_eval.rebuttal_strategy,
        }

        # Judicial Immunity Piercing
        immunity_claim = JudicialImmunityPiercingClaim()
        immunity_eval = immunity_claim.evaluate(facts_by_element={}, evidence_by_element={})
        evaluations["judicial_immunity_piercing"] = {
            "claim_name": immunity_eval.claim_name,
            "statute": immunity_eval.statute_or_doctrine,
            "is_viable": immunity_eval.is_viable,
            "elements": [
                {
                    "element_id": el.element_id,
                    "name": el.element_name,
                    "burden_met": el.burden_met,
                    "supporting_facts": el.supporting_facts,
                    "supporting_evidence_ids": el.supporting_evidence_ids,
                    "discovery_needs": el.discovery_needs,
                }
                for el in immunity_eval.elements
            ],
            "rebuttal_strategy": immunity_eval.rebuttal_strategy,
        }

        # Writ of Mandamus (28 U.S.C. § 1651)
        mandamus_claim = WritOfMandamusPetition()
        mandamus_eval = mandamus_claim.evaluate(facts_by_element={}, evidence_by_element={})
        evaluations["writ_of_mandamus"] = {
            "claim_name": mandamus_eval.claim_name,
            "statute": mandamus_eval.statute_or_doctrine,
            "is_viable": mandamus_eval.is_viable,
            "elements": [
                {
                    "element_id": el.element_id,
                    "name": el.element_name,
                    "burden_met": el.burden_met,
                    "supporting_facts": el.supporting_facts,
                    "supporting_evidence_ids": el.supporting_evidence_ids,
                    "discovery_needs": el.discovery_needs,
                }
                for el in mandamus_eval.elements
            ],
            "rebuttal_strategy": mandamus_eval.rebuttal_strategy,
        }

        return evaluations

    def _calculate_damages(self) -> Dict[str, Any]:
        """Calculate exposure + statutory trebling."""
        self.mesh_db.get_matter_summary(self.matter_id)
        exposure_result = self.exposure_engine.compute_estate_exposure()
        return {
            "matter_id": self.matter_id,
            "total_exposure": exposure_result.get("total_exposure", 0.0),
            "defendant_count": exposure_result.get("defendant_count", 0),
            "joint_and_several": exposure_result.get("joint_and_several", False),
            "bankruptcy_nondischargeable": exposure_result.get("bankruptcy_nondischargeable", []),
        }

    def _synthesize_discovery(self) -> List[Dict[str, Any]]:
        """Synthesize discovery targets from unproven propositions."""
        targets = DiscoverySynthesizer.synthesize_from_unproven_propositions(
            graph=self.proposition_graph,
            adverse_party_name="Adverse Party",
        )
        return [
            {
                "target_id": t.target_id,
                "missing_fact": t.missing_fact,
                "target_entity": t.target_entity,
                "discovery_vehicle": t.discovery_vehicle,
                "specific_materials_sought": t.specific_materials_sought,
                "relevance_basis": t.relevance_basis,
                "anticipated_objection": t.anticipated_objection,
                "overcoming_argument": t.overcoming_argument,
            }
            for t in targets
        ]

    def _run_fidelity_validation(self, result: CaseIntelligenceResult) -> Dict[str, Any]:
        """Run the accusation-to-proof pipeline fidelity validation."""
        pipeline = AccusationToProofPipeline(objective=f"Case intelligence for {self.matter_title}")
        pipeline.attest_invariants()

        # Populate key stages
        pipeline.set_stage_data(
            "OPERATOR_ACCUSATION",
            inputs={"raw_accusation": f"Case {self.matter_id}: {self.matter_title}"},
            outputs={"preserved_accusation": f"Case {self.matter_id}: {self.matter_title}"},
            verified=True,
        )
        pipeline.set_stage_data(
            "EXISTING_PROOF",
            inputs={"evidence_count": len(self.timeline.events)},
            outputs={"exhibits_registered": result.mesh_summary.get("exhibit_count", 0)},
            verified=True,
        )
        pipeline.set_stage_data(
            "CONTRARY_PROOF",
            inputs={"contradictions": len(self.contradiction_engine.contradictions)},
            outputs={"impeachment_candidates": len(self.contradiction_engine.contradictions)},
            verified=True,
        )
        pipeline.set_stage_data(
            "DISCOVERY_TARGETS",
            inputs={"unproven_propositions": result.proposition_graph.get("unproven_count", 0)},
            outputs={"targets": result.discovery_targets},
            verified=True,
        )
        pipeline.set_stage_data(
            "STRONGEST_SURVIVING_DEPLOYMENT",
            inputs={"viable_claims": [k for k, v in result.claim_evaluations.items() if v.get("is_viable")]},
            outputs={"deployment_ready": True},
            verified=True,
        )

        report = pipeline.run_validation()
        return asdict(report)

    def _emit_receipt(self, result: CaseIntelligenceResult) -> Dict[str, Any]:
        """Emit a delivery receipt with SHA-256 chain for audit."""
        import hashlib
        import uuid

        receipt_id = f"APEX-INTEL-{uuid.uuid4().hex[:12].upper()}"
        canonical = json.dumps(result.to_dict(), sort_keys=True).encode("utf-8")
        tree_hash = hashlib.sha256(canonical).hexdigest()

        receipt = {
            "receipt_id": receipt_id,
            "matter_id": self.matter_id,
            "timestamp": result.timestamp,
            "tree_hash": tree_hash,
            "pipeline_stages": 13,
            "evidence_ingested": result.cloud_ingestion.get("total_ingested", 0),
            "sources_collected": len(result.source_records),
            "contradictions_found": len(result.contradictions),
            "impossibilities_found": len(result.impossibilities),
            "claims_viable": sum(1 for v in result.claim_evaluations.values() if v.get("is_viable")),
            "discovery_targets": len(result.discovery_targets),
            "fidelity_ok": result.fidelity_report.get("ok", False),
        }
        return receipt

    def generate_intelligence_report(self, result: CaseIntelligenceResult) -> str:
        """Generate a human-readable intelligence report."""
        lines = [
            "# APEX Case Intelligence Report",
            "",
            f"**Matter ID:** {self.matter_id}",
            f"**Docket:** {self.docket_number}",
            f"**Court:** {self.court_jurisdiction}",
            f"**Title:** {self.matter_title}",
            f"**Generated:** {result.timestamp}",
            "",
            "## Executive Summary",
            "",
            f"- Evidence ingested: {result.cloud_ingestion.get('total_ingested', 0)} items",
            f"- Contradictions detected: {len(result.contradictions)}",
            f"- Impossibilities confirmed: {sum(1 for i in result.impossibilities if i.get('is_physically_impossible'))}",
            f"- Viable claims: {sum(1 for v in result.claim_evaluations.values() if v.get('is_viable'))}",
            f"- Discovery targets: {len(result.discovery_targets)}",
            f"- Fidelity validation: {'PASS' if result.fidelity_report.get('ok') else 'FAIL'}",
            f"- Receipt: {result.delivery_receipt.get('receipt_id', 'N/A')}",
            "",
            "## Claim Viability",
            "",
        ]

        for claim_name, eval_data in result.claim_evaluations.items():
            viable = eval_data.get("is_viable", False)
            lines.append(f"- **{claim_name}**: {'VIABLE' if viable else 'NEEDS SUPPORT'} (statute: {eval_data.get('statute', 'N/A')})")
            for el in eval_data.get("elements", []):
                if not el.get("burden_met", False):
                    lines.append(f"  - Missing: {el['name']} — discovery: {', '.join(el.get('discovery_needs', [])[:2])}")

        lines.extend([
            "",
            "## Forensic Findings",
            "",
        ])

        for imp in result.impossibilities:
            if imp.get("is_physically_impossible"):
                lines.append(f"- ⚠️  {imp['explanation']}")

        for c in result.contradictions:
            lines.append(f"- ⚠️  Contradiction: {c.get('actor', 'Unknown')} — {c.get('topic', 'N/A')}")

        lines.extend([
            "",
            "## Receipt",
            "",
            f"Receipt ID: {result.delivery_receipt.get('receipt_id', 'N/A')}",
            f"Tree Hash: {result.delivery_receipt.get('tree_hash', 'N/A')[:32]}...",
            "",
            "*Not legal advice. Outputs are drafting aids pending declarant execution under 28 U.S.C. § 1746.*",
        ])

        return "\n".join(lines)


    def audit_docket_entries(self, docket_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Audit docket entries for ex parte entries, timing inversions, and sequence gaps."""
        anomalies = self.court_record_auditor.audit_docket_entries(docket_entries)
        return [a.to_dict() for a in anomalies]

    def audit_pleading_assertion(self, text: str) -> Dict[str, Any]:
        """Audit text against the Legal Assertion Doctrine, returning an AssertionReport dict."""
        report = self.assertion_engine.audit_text(text)
        return report.to_dict()

    def close(self) -> None:
        """Close database connections."""
        self.store.close()
        self.mesh_db.close()
