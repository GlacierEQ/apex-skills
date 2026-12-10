"""Antigravity Agent Tools & Skills Integration for legal_sdk.

Provides native Google Antigravity custom tools exposing sovereign legal capabilities:
- FRE 902(13)/(14) Digital Certification
- Cause of Action Evaluation (Civil RICO, § 1983, CFAA)
- 28-Line Legal Pleading Paper Generation
- Temporal Impossibility & Contradiction Detection
- Statutory Treble Damages Modeling
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from legal_sdk.claims.civil_rights import Section1983Claim
from legal_sdk.claims.rico import CivilRICOClaim
from legal_sdk.cloud.ingester import CloudEvidenceIngester
from legal_sdk.cloud.manager import CloudStorageManager
from legal_sdk.cloud.mesh import CloudMeshFederation
from legal_sdk.damages.calculator import DamagesCalculator
from legal_sdk.evidence.fre902 import FRE902Engine
from legal_sdk.forensics.impossibility import ImpossibilityDetector
from legal_sdk.pleadings.assembler import PleadingAssembler
from legal_sdk.types import ForensicEvent


def legal_certify_fre902(
    file_paths: List[str],
    case_identifier: str = "MATTER-RECORD",
    declarant_name: str = "Authorized Forensic Operator",
    declarant_title: str = "Evidence Custodian",
) -> Dict[str, Any]:
    """
    Antigravity Tool: Hashes files under FRE 902(13)/(14) and generates a self-authenticating certification manifest.
    """
    items = []
    for idx, fp in enumerate(file_paths, start=1):
        p = Path(fp)
        if not p.is_file():
            return {"error": f"File not found: {fp}", "is_valid": False}
        item = FRE902Engine.create_evidence_item(
            item_id=f"EX-{idx:03d}",
            description=f"Electronic artifact: {p.name}",
            file_path=p,
            declarant_actor=declarant_name,
        )
        items.append(item)

    manifest = FRE902Engine.generate_manifest(
        case_identifier=case_identifier,
        declarant_name=declarant_name,
        declarant_title=declarant_title,
        exhibits=items,
    )
    return {
        "manifest_id": manifest.manifest_id,
        "case_identifier": manifest.case_identifier,
        "overall_sha256": manifest.overall_sha256,
        "certification_text": manifest.certification_text,
        "exhibits": [e.to_dict() for e in manifest.exhibits],
        "is_valid": manifest.is_valid,
    }


def legal_evaluate_civil_rico(
    facts_by_element: Dict[str, List[str]],
    evidence_by_element: Dict[str, List[str]],
    is_conspiracy: bool = False,
) -> Dict[str, Any]:
    """
    Antigravity Tool: Evaluates whether pleaded facts and evidence satisfy elements of Civil RICO (18 U.S.C. § 1962).
    """
    claim = CivilRICOClaim(is_conspiracy=is_conspiracy)
    eval_res = claim.evaluate(facts_by_element=facts_by_element, evidence_by_element=evidence_by_element)
    return {
        "ok": True,
        "errors": [] if eval_res.is_viable else ["One or more elements lack non-blank facts/evidence."],
        "claim_name": eval_res.claim_name,
        "statute": eval_res.statute_or_doctrine,
        "is_viable": eval_res.is_viable,
        "elements": [
            {
                "element_id": el.element_id,
                "name": el.element_name,
                "burden_met": el.burden_met,
                "supporting_facts": el.supporting_facts,
                "supporting_evidence": el.supporting_evidence_ids,
                "discovery_needs": el.discovery_needs,
            }
            for el in eval_res.elements
        ],
        "rebuttal_strategy": eval_res.rebuttal_strategy,
        "statutory_basis": eval_res.total_statutory_basis,
    }


def legal_evaluate_civil_rights_1983(
    facts_by_element: Dict[str, List[str]],
    evidence_by_element: Dict[str, List[str]],
    constitutional_right: str = "Fourteenth Amendment Due Process",
    is_monell: bool = False,
    clearly_established_precedents: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Antigravity Tool: Evaluates 42 U.S.C. § 1983 claim viability and qualified immunity defeat.
    """
    claim = Section1983Claim(constitutional_right=constitutional_right, is_monell=is_monell)
    eval_res = claim.evaluate(facts_by_element=facts_by_element, evidence_by_element=evidence_by_element)
    qi_res = claim.test_qualified_immunity_defeat(clearly_established_precedents or [])
    return {
        "ok": True,
        "errors": [] if eval_res.is_viable else ["One or more elements lack non-blank facts/evidence."],
        "claim_name": eval_res.claim_name,
        "statute": eval_res.statute_or_doctrine,
        "is_viable": eval_res.is_viable,
        "qualified_immunity_defeated": qi_res["immunity_defeated"],
        "qualified_immunity_rationale": qi_res["rationale"],
        "elements": [
            {
                "element_id": el.element_id,
                "name": el.element_name,
                "burden_met": el.burden_met,
                "supporting_facts": el.supporting_facts,
                "supporting_evidence": el.supporting_evidence_ids,
            }
            for el in eval_res.elements
        ],
    }


def legal_detect_impossibility(
    actor: str,
    start_loc: str,
    end_loc: str,
    distance_miles: float,
    elapsed_seconds: float,
    max_speed_mph: float = 75.0,
) -> Dict[str, Any]:
    """
    Antigravity Tool: Detects physical and temporal impossibilities (e.g. 39-second travel impossibility).
    """
    ev1 = ForensicEvent(
        event_id="EV-START",
        timestamp="START",
        epoch_timestamp=0.0,
        actor=actor,
        location=start_loc,
        action_description=f"Present at {start_loc}",
    )
    ev2 = ForensicEvent(
        event_id="EV-END",
        timestamp="END",
        epoch_timestamp=elapsed_seconds,
        actor=actor,
        location=end_loc,
        action_description=f"Present at {end_loc}",
    )
    finding = ImpossibilityDetector.analyze_transition(
        start_event=ev1,
        end_event=ev2,
        distance_miles=distance_miles,
        max_feasible_speed_mph=max_speed_mph,
    )
    return {
        "actor": finding.actor,
        "elapsed_seconds": finding.elapsed_seconds,
        "distance_miles": finding.distance_miles,
        "required_speed_mph": finding.required_speed_mph,
        "is_physically_impossible": finding.is_physically_impossible,
        "explanation": finding.explanation,
    }


def legal_calculate_damages(
    economic_damages: float,
    treble_rico: bool = False,
    non_economic_damages: float = 0.0,
    annual_interest_rate: float = 0.0,
    interest_start_date: Optional[str] = None,
    as_of_date: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Antigravity Tool: Computes itemized economic damages, statutory RICO 3x trebling, and prejudgment interest.

    Safe defaults: no trebling and no interest unless explicitly requested
    (pass treble_rico=True + annual_interest_rate + interest_start_date).
    """
    calc = DamagesCalculator()
    calc.add_item(
        item_id="DMG-001",
        category="ECONOMIC",
        description="Economic and Out-of-Pocket Losses",
        base_amount=economic_damages,
        is_treble_eligible=treble_rico,
        prejudgment_interest_eligible=bool(interest_start_date),
        annual_interest_rate=annual_interest_rate,
        interest_start_date=interest_start_date,
    )
    if non_economic_damages > 0:
        calc.add_item(
            item_id="DMG-002",
            category="NON_ECONOMIC",
            description="Constitutional Harm / General Damages",
            base_amount=non_economic_damages,
            is_treble_eligible=False,
        )

    summary = calc.compute_summary(as_of_date_iso=as_of_date)
    return {
        "base_economic": summary.total_base_economic,
        "base_non_economic": summary.total_base_non_economic,
        "trebled_addition": summary.total_trebled_additional,
        "prejudgment_interest": summary.total_prejudgment_interest,
        "grand_total_exposure": summary.grand_total_exposure,
    }


def legal_assemble_pleading_28_line(
    court_name: str,
    case_no: str,
    document_title: str,
    plaintiff_name: str,
    defendant_name: str,
    jurisdiction_venue_text: str,
    factual_allegations: List[str],
    cause_of_action_title: str,
    cause_of_action_paragraphs: List[str],
    relief_items: List[str],
    additional_plaintiffs: Optional[List[str]] = None,
    additional_defendants: Optional[List[str]] = None,
    execution_location: str = "Honolulu, Hawaii",
    demand_jury_trial: bool = True,
) -> str:
    """
    Antigravity Tool: Assembles and paginates a court-ready document in 28-line numbered pleading paper.
    """
    assembler = PleadingAssembler(
        court_name=court_name,
        case_no=case_no,
        document_title=document_title,
        plaintiffs=[plaintiff_name, *(additional_plaintiffs or [])],
        defendants=[defendant_name, *(additional_defendants or [])],
        execution_location=execution_location,
        demand_jury_trial=demand_jury_trial,
    )
    assembler.add_section("Jurisdiction and Venue", [jurisdiction_venue_text])
    assembler.add_section("General Factual Allegations", factual_allegations)
    assembler.add_count(cause_of_action_title, cause_of_action_paragraphs)
    for r in relief_items:
        assembler.add_relief(r)

    return assembler.render_28_line_pleading()


def legal_cloud_storage_status() -> Dict[str, Any]:
    mgr = CloudStorageManager()
    return mgr.check_health()


def legal_cloud_list_files(remote_path: str, recursive: bool = False) -> List[Dict[str, Any]]:
    mgr = CloudStorageManager()
    return mgr.list_files(remote_path=remote_path, recursive=recursive)


def legal_cloud_ingest_evidence(
    remote_file_path: str,
    case_id: Optional[str] = None,
    expected_sha256: Optional[str] = None,
) -> Dict[str, Any]:
    case_id = case_id or os.environ.get("APEX_DEFAULT_CASE_ID", "CASE-DEFAULT-0000000")
    ingester = CloudEvidenceIngester()
    try:
        item = ingester.ingest_file(
            remote_file_path=remote_file_path,
            case_id=case_id,
            expected_sha256=expected_sha256,
        )
        return {
            "success": True,
            "evidence_id": item.evidence_id,
            "local_path": item.local_path,
            "sha256": item.sha256_hash,
            "sha512": item.sha512_hash,
            "file_size": item.file_size_bytes,
            "provider": item.provider.value,
            "is_tampered": item.is_tampered_or_spoliated,
            "notes": item.notes,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def legal_cloud_read_file(remote_file_path: str, max_bytes: Optional[int] = None) -> str:
    mgr = CloudStorageManager()
    return mgr.read_file(remote_file_path, max_bytes=max_bytes)


def legal_cloud_write_file(remote_file_path: str, content: str) -> bool:
    mgr = CloudStorageManager()
    return mgr.write_file(remote_file_path, content)


def legal_cloud_stat(remote_path: str) -> Dict[str, Any]:
    mgr = CloudStorageManager()
    return mgr.stat_file(remote_path)


def legal_cloud_search(remote_path: str, query: str) -> List[Dict[str, Any]]:
    mgr = CloudStorageManager()
    return mgr.search_files(remote_path, query)


def legal_cloud_mkdir(remote_dir_path: str) -> bool:
    mgr = CloudStorageManager()
    return mgr.mkdir(remote_dir_path)


def legal_cloud_delete(remote_path: str, is_dir: bool = False, confirm: bool = False) -> bool:
    mgr = CloudStorageManager()
    return mgr.delete_dir(remote_path, confirm=confirm) if is_dir else mgr.delete_file(remote_path)


def legal_cloud_copy(source_path: str, destination_path: str) -> bool:
    mgr = CloudStorageManager()
    return mgr.copy(source_path, destination_path)


def legal_cloud_move(source_path: str, destination_path: str) -> bool:
    mgr = CloudStorageManager()
    return mgr.move(source_path, destination_path)


def legal_cloud_sync(source_path: str, destination_path: str, dry_run: bool = False) -> Dict[str, Any]:
    mgr = CloudStorageManager()
    return mgr.sync(source_path, destination_path, dry_run=dry_run)


def legal_cloud_compare(source_path: str, destination_path: str) -> Dict[str, Any]:
    mgr = CloudStorageManager()
    return mgr.compare(source_path, destination_path)


def legal_cloud_mesh_overview() -> Dict[str, Any]:
    fed = CloudMeshFederation()
    return fed.get_mesh_overview()


def legal_cloud_mesh_search(query: str, remotes: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    fed = CloudMeshFederation()
    results = fed.global_search(query, remotes=remotes)
    return [
        {
            "remote": r.remote_name,
            "provider": r.provider.value,
            "path": r.path,
            "name": r.name,
            "size": r.size,
            "is_dir": r.is_dir,
            "modified": r.mod_time,
        }
        for r in results
    ]


def legal_cloud_mesh_mirror(source_path: str, target_remotes: List[str]) -> Dict[str, Any]:
    fed = CloudMeshFederation()
    res = fed.mirror(source_path, target_remotes)
    return {
        "source": res.source,
        "total_targets": res.total_targets,
        "successful_targets": res.successful_targets,
        "all_replicated": res.all_replicated,
        "target_results": res.target_results,
        "errors": res.errors,
    }


def legal_cloud_mesh_parity(source_path: str, target_paths: List[str]) -> Dict[str, Any]:
    fed = CloudMeshFederation()
    rep = fed.verify_mesh_parity(source_path, target_paths)
    return {
        "source": rep.source,
        "is_mesh_in_parity": rep.is_mesh_in_parity,
        "parity_by_target": rep.parity_by_target,
    }




def legal_attribute_direct(
    actor: str,
    action: str,
    legal_standard: str,
    evidence_ids: Optional[List[str]] = None,
    facts: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Antigravity Tool: Produce a direct, unhedged attribution (fails closed on missing proof)."""
    from legal_sdk.attribution import DirectAttributionEngine

    engine = DirectAttributionEngine()
    try:
        attr = engine.attribute(
            actor=actor,
            action=action,
            legal_standard=legal_standard,
            evidence_ids=evidence_ids or [],
            facts=facts or [],
        )
    except ValueError as exc:
        return {"ok": False, "errors": [str(exc)]}
    return {
        "ok": True,
        "errors": [],
        "actor": attr.actor,
        "action": attr.action,
        "legal_standard": attr.legal_standard,
        "direct_statement": attr.direct_statement,
        "confidence": attr.confidence,
        "is_unhedged": attr.is_unhedged,
    }


def legal_attribute_judicial_offender(
    judge: str,
    anomaly_type: str,
    description: str,
    evidence_ids: Optional[List[str]] = None,
    docket_no: Optional[str] = None,
) -> Dict[str, Any]:
    """Antigravity Tool: Attribute responsibility to a judicial officer (fails closed on missing proof)."""
    from legal_sdk.attribution import DirectAttributionEngine

    engine = DirectAttributionEngine()
    try:
        finding = engine.attribute_judicial_offender(
            judge=judge,
            anomaly_type=anomaly_type,
            docket_no=docket_no,
            description=description,
            evidence_ids=evidence_ids or [],
        )
    except ValueError as exc:
        return {"ok": False, "errors": [str(exc)]}
    return {"ok": True, "errors": [], **finding.to_dict()}


def legal_call_it_what_it_is(text: str) -> Dict[str, Any]:
    """Antigravity Tool: Purge hedging qualifiers from text and return direct assertion."""
    from legal_sdk.attribution import DirectAttributionEngine

    engine = DirectAttributionEngine()
    purged = engine.call_it_what_it_is(text)
    report = engine.audit_attribution_text(text)
    return {
        "ok": True,
        "errors": [],
        "purged_text": purged,
        "is_compliant": report.get("is_compliant", False),
        "findings_count": report.get("findings_count", 0),
    }

ANTIGRAVITY_LEGAL_TOOLS = [
    legal_certify_fre902,
    legal_evaluate_civil_rico,
    legal_evaluate_civil_rights_1983,
    legal_detect_impossibility,
    legal_calculate_damages,
    legal_assemble_pleading_28_line,
    legal_cloud_storage_status,
    legal_cloud_list_files,
    legal_cloud_read_file,
    legal_cloud_write_file,
    legal_cloud_stat,
    legal_cloud_search,
    legal_cloud_mkdir,
    legal_cloud_delete,
    legal_cloud_copy,
    legal_cloud_move,
    legal_cloud_sync,
    legal_cloud_compare,
    legal_cloud_ingest_evidence,
    legal_cloud_mesh_overview,
    legal_cloud_mesh_search,
    legal_cloud_mesh_mirror,
    legal_cloud_mesh_parity,
    legal_attribute_direct,
    legal_attribute_judicial_offender,
    legal_call_it_what_it_is,
]
