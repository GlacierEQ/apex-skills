"""Bidirectional Evidence Matrix & Crosswalk Engine.

Establishes and verifies rigorous two-way mapping between:
1. Forward declarations: Exhibits -> Claims, Motions, and Defendants.
2. Reverse crosswalks: Motion / Claim -> Supporting Exhibits.
Ensures zero unevidenced claims and zero orphaned exhibits.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Set


@dataclass
class CrosswalkEntry:
    exhibit_id: str
    target_motions_or_claims: List[str]
    defendants_implicated: List[str] = field(default_factory=list)
    description: str = ""


class EvidenceMatrixCrosswalk:
    """Manages forward and reverse indices between legal instruments and exhibits."""

    def __init__(self):
        self.forward_index: Dict[str, Set[str]] = {}  # exhibit_id -> set(claim/motion_ids)
        self.reverse_index: Dict[str, Set[str]] = {}  # claim/motion_id -> set(exhibit_ids)
        self.exhibit_metadata: Dict[str, Dict[str, Any]] = {}
        self.claim_metadata: Dict[str, Dict[str, Any]] = {}

    def register_exhibit(self, exhibit_id: str, description: str = "", metadata: Dict[str, Any] | None = None) -> None:
        if exhibit_id not in self.forward_index:
            self.forward_index[exhibit_id] = set()
        self.exhibit_metadata[exhibit_id] = {
            "description": description,
            **(metadata or {}),
        }

    def register_claim_or_motion(self, claim_id: str, title: str = "", metadata: Dict[str, Any] | None = None) -> None:
        if claim_id not in self.reverse_index:
            self.reverse_index[claim_id] = set()
        self.claim_metadata[claim_id] = {
            "title": title,
            **(metadata or {}),
        }

    def link(self, exhibit_id: str, claim_or_motion_id: str) -> None:
        """Establishes a bidirectional link between an exhibit and a claim/motion."""
        if exhibit_id not in self.forward_index:
            self.register_exhibit(exhibit_id)
        if claim_or_motion_id not in self.reverse_index:
            self.register_claim_or_motion(claim_or_motion_id)

        self.forward_index[exhibit_id].add(claim_or_motion_id)
        self.reverse_index[claim_or_motion_id].add(exhibit_id)

    def unlink(self, exhibit_id: str, claim_or_motion_id: str) -> None:
        """Removes a bidirectional link; unknown IDs raise KeyError."""
        if exhibit_id not in self.forward_index:
            raise KeyError(f"Unknown exhibit: {exhibit_id!r}")
        if claim_or_motion_id not in self.reverse_index:
            raise KeyError(f"Unknown claim/motion: {claim_or_motion_id!r}")
        self.forward_index[exhibit_id].discard(claim_or_motion_id)
        self.reverse_index[claim_or_motion_id].discard(exhibit_id)

    def get_exhibits_for_claim(self, claim_or_motion_id: str) -> List[str]:
        return sorted(self.reverse_index.get(claim_or_motion_id, set()))

    def get_claims_for_exhibit(self, exhibit_id: str) -> List[str]:
        return sorted(self.forward_index.get(exhibit_id, set()))

    def validate_crosswalk(self) -> Dict[str, Any]:
        """
        Validates bidirectional consistency:
        - Mismatches between forward and reverse indices.
        - Orphan exhibits (exhibits not linked to any claim/motion).
        - Unsupported claims (claims with zero supporting exhibits).
        """
        mismatches: List[Dict[str, Any]] = []
        orphan_exhibits: List[str] = []
        unsupported_claims: List[str] = []

        # Check forward -> reverse consistency
        for ex_id, targets in self.forward_index.items():
            if not targets:
                orphan_exhibits.append(ex_id)
            for t_id in targets:
                if t_id not in self.reverse_index or ex_id not in self.reverse_index[t_id]:
                    mismatches.append({
                        "type": "FORWARD_UNMAPPED_IN_REVERSE",
                        "exhibit": ex_id,
                        "target": t_id,
                    })

        # Check reverse -> forward consistency
        for t_id, exhibits in self.reverse_index.items():
            if not exhibits:
                unsupported_claims.append(t_id)
            for ex_id in exhibits:
                if ex_id not in self.forward_index or t_id not in self.forward_index[ex_id]:
                    mismatches.append({
                        "type": "REVERSE_UNMAPPED_IN_FORWARD",
                        "target": t_id,
                        "exhibit": ex_id,
                    })

        is_valid = len(mismatches) == 0 and len(unsupported_claims) == 0 and len(orphan_exhibits) == 0

        return {
            "valid": is_valid,
            "total_exhibits": len(self.forward_index),
            "total_claims_or_motions": len(self.reverse_index),
            "orphan_exhibits": sorted(orphan_exhibits),
            "unsupported_claims": sorted(unsupported_claims),
            "mismatches": mismatches,
        }

    def export_markdown_table(self) -> str:
        """Exports an aligned Markdown table showing bidirectional associations."""
        lines = [
            "# Evidence Crosswalk Matrix",
            "",
            "## EXHIBIT → CLAIM/MOTION CROSSWALK",
            "| Exhibit ID | Description | Associated Claims / Motions |",
            "| :--- | :--- | :--- |",
        ]
        for ex_id in sorted(self.forward_index.keys()):
            desc = self.exhibit_metadata.get(ex_id, {}).get("description", "")
            targets = ", ".join(sorted(self.forward_index[ex_id])) or "*Unassigned*"
            lines.append(f"| `{ex_id}` | {desc} | {targets} |")

        lines.extend([
            "",
            "## CLAIM/MOTION → SUPPORTING EXHIBITS CROSSWALK",
            "| Claim / Motion ID | Title | Supporting Exhibits |",
            "| :--- | :--- | :--- |",
        ])
        for cl_id in sorted(self.reverse_index.keys()):
            title = self.claim_metadata.get(cl_id, {}).get("title", "")
            exhibits = ", ".join(f"`{e}`" for e in sorted(self.reverse_index[cl_id])) or "*NO EXHIBITS*"
            lines.append(f"| `{cl_id}` | {title} | {exhibits} |")

        return "\n".join(lines)
