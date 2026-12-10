"""Crosswalk subpackage for evidence matrix mapping, proposition graphs, and discovery synthesis."""
from legal_sdk.crosswalk.discovery import DiscoverySynthesizer
from legal_sdk.crosswalk.matrix import CrosswalkEntry, EvidenceMatrixCrosswalk
from legal_sdk.crosswalk.proposition_graph import (
    PropositionGraph,
    PropositionNode,
    PropositionStatus,
)

__all__ = [
    "CrosswalkEntry",
    "DiscoverySynthesizer",
    "EvidenceMatrixCrosswalk",
    "PropositionGraph",
    "PropositionNode",
    "PropositionStatus",
]
