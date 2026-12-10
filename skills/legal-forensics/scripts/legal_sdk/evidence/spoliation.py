"""Spoliation and Evidence Tampering Audit Engine.

Detects unauthorized alterations, intentional byte modification, missing artifacts,
and generates audit reports under Federal Rule of Civil Procedure 37(e)
(Failure to Preserve Electronically Stored Information) and state spoliation doctrines.

Sanction fields in findings are hypothesized targets for counsel review, not
adjudicated consequences; FRCP 37(e)(2) adverse inferences require intent to
deprive, which this engine does not assess.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from legal_sdk.evidence.fre902 import FRE902Engine
from legal_sdk.types import EvidenceItem


@dataclass
class SpoliationFinding:
    item_id: str
    target_path: str
    finding_type: str  # DELETION, BYTE_ALTERATION, SIZE_ANOMALY, METADATA_CORRUPTION
    baseline_hash: str
    observed_hash: Optional[str]
    severity: str  # CRITICAL, HIGH, MEDIUM
    details: str
    frcp_37e_sanction_target: str  # ADVERSE_INFERENCE, MANDATORY_FACT_PRESUMPTION, CONTEMPT


class SpoliationDetector:
    """Audits live evidence stores against baseline cryptographic source locks."""

    @classmethod
    def audit_evidence_item(cls, item: EvidenceItem) -> Tuple[bool, Optional[SpoliationFinding]]:
        """Audits a single evidence item against disk."""
        if not item.source_path or item.source_path == "in-memory-bytes":
            return True, None

        p = Path(item.source_path)
        if not p.exists():
            finding = SpoliationFinding(
                item_id=item.item_id,
                target_path=item.source_path,
                finding_type="DELETION",
                baseline_hash=item.sha256,
                observed_hash=None,
                severity="CRITICAL",
                details=f"Electronic artifact completely missing from recorded path: {item.source_path}",
                frcp_37e_sanction_target="ADVERSE_INFERENCE",
            )
            return False, finding

        cur_sha, _, cur_bytes = FRE902Engine.hash_file(p)
        if cur_sha != item.sha256:
            finding = SpoliationFinding(
                item_id=item.item_id,
                target_path=item.source_path,
                finding_type="BYTE_ALTERATION",
                baseline_hash=item.sha256,
                observed_hash=cur_sha,
                severity="CRITICAL",
                details=(
                    f"Cryptographic hash mismatch. Baseline: {item.sha256}, "
                    f"Observed: {cur_sha}. File was modified post-custody."
                ),
                frcp_37e_sanction_target="MANDATORY_FACT_PRESUMPTION",
            )
            return False, finding

        if cur_bytes != item.byte_size:
            finding = SpoliationFinding(
                item_id=item.item_id,
                target_path=item.source_path,
                finding_type="SIZE_ANOMALY",
                baseline_hash=item.sha256,
                observed_hash=cur_sha,
                severity="HIGH",
                details=f"Byte size discrepancy. Baseline: {item.byte_size}, Observed: {cur_bytes}",
                frcp_37e_sanction_target="ADVERSE_INFERENCE",
            )
            return False, finding

        return True, None

    @classmethod
    def run_suite_audit(cls, items: List[EvidenceItem]) -> Dict[str, Any]:
        """Audits an entire collection of evidence items."""
        intact_count = 0
        findings: List[SpoliationFinding] = []

        for it in items:
            intact, finding = cls.audit_evidence_item(it)
            if intact:
                intact_count += 1
            elif finding:
                findings.append(finding)

        is_clean = len(findings) == 0
        return {
            "is_clean": is_clean,
            "total_items": len(items),
            "intact_items": intact_count,
            "spoliation_findings_count": len(findings),
            "findings": [
                {
                    "item_id": f.item_id,
                    "target_path": f.target_path,
                    "finding_type": f.finding_type,
                    "baseline_hash": f.baseline_hash,
                    "observed_hash": f.observed_hash,
                    "severity": f.severity,
                    "details": f.details,
                    "frcp_37e_sanction_target": f.frcp_37e_sanction_target,
                }
                for f in findings
            ],
        }
