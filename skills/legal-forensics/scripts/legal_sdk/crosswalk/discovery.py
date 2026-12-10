"""Discovery Target & Demand Synthesis Engine.

Transforms unproven factual propositions, gaps in evidence crosswalks,
and missing elements directly into affirmative discovery demands under
Federal Rules of Civil Procedure 30, 33, 34, and 45.
"""
from __future__ import annotations

from typing import List

from legal_sdk.crosswalk.proposition_graph import PropositionGraph, PropositionStatus
from legal_sdk.types import DiscoveryTarget


class DiscoverySynthesizer:
    """Generates formal discovery requests based on identified evidentiary voids."""

    @classmethod
    def synthesize_from_unproven_propositions(
        cls,
        graph: PropositionGraph,
        adverse_party_name: str,
    ) -> List[DiscoveryTarget]:
        targets: List[DiscoveryTarget] = []
        target_idx = 1

        for node_id, node in graph.nodes.items():
            if node.status in (PropositionStatus.UNPROVEN, PropositionStatus.VULNERABLE, PropositionStatus.CONTESTED):
                target = DiscoveryTarget(
                    target_id=f"DISC-AUTO-{target_idx:03d}",
                    missing_fact=node.statement,
                    target_entity=adverse_party_name,
                    discovery_vehicle="FRCP Rule 34 Request for Production & Rule 33 Interrogatories",
                    specific_materials_sought=[
                        f"All communications, electronic records, memos, and logs relating to: {node.statement}",
                        f"All internal policies, directives, and protocols governing {node.statutory_element or 'the alleged conduct'}",
                    ],
                    relevance_basis=f"Directly substantiates proposition '{node.statement}' regarding statutory element {node.statutory_element or 'liability'}.",
                    anticipated_objection="Relevance / Vague and ambiguous",
                    overcoming_argument="Tailored specifically to disputed material fact identified in operative pleadings.",
                )
                targets.append(target)
                target_idx += 1

        return targets

    @classmethod
    def format_formal_rfp_text(
        cls,
        case_caption: str,
        propounding_party: str,
        responding_party: str,
        targets: List[DiscoveryTarget],
    ) -> str:
        """Formats discovery targets into formal Request for Production (RFP) legal document text."""
        lines = [
            case_caption,
            "",
            f"{propounding_party.upper()}'S FIRST SET OF REQUESTS FOR PRODUCTION OF DOCUMENTS",
            f"PROPOUNDED ON {responding_party.upper()}",
            "=" * 72,
            "",
            "PLEASE TAKE NOTICE that pursuant to Rule 34 of the Federal Rules of Civil Procedure,",
            f"{propounding_party} requests that {responding_party} produce and permit inspection and copying",
            "of the documents and electronically stored information (ESI) set forth below within thirty (30) days.",
            "",
            "DEFINITIONS AND INSTRUCTIONS",
            "1. 'Document' and 'Electronically Stored Information' ('ESI') are used in the broadest sense",
            "   permissible under FRCP Rules 26 and 34, including native files, metadata, emails, and chat exports.",
            "2. All responsive ESI must be produced in native format with original metadata and FRE 902(13)/(14) hashes intact.",
            "",
            "REQUESTS FOR PRODUCTION",
            "",
        ]

        for idx, t in enumerate(targets, start=1):
            lines.append(f"REQUEST FOR PRODUCTION NO. {idx}:")
            for mat in t.specific_materials_sought:
                lines.append(f"  Produce {mat}.")
            lines.append(f"  [Evidentiary Basis: {t.relevance_basis}]")
            lines.append("")

        lines.extend([
            "DATED: Honolulu, Hawaii.",
            "",
            "Respectfully submitted,",
            f"/s/ {propounding_party}",
        ])

        return "\n".join(lines)
