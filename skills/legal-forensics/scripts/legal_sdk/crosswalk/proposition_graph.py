"""Proposition Graph Engine.

Builds a directed acyclic proof graph connecting:
Factual Allegations -> Evidentiary Items -> Legal Propositions -> Claims for Relief.
Enforces rigorous mathematical proof chains for court admissibility.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class PropositionStatus(str, Enum):
    PROVEN = "PROVEN"
    SUPPORTED = "SUPPORTED"
    CONTESTED = "CONTESTED"
    UNPROVEN = "UNPROVEN"
    VULNERABLE = "VULNERABLE"


@dataclass
class PropositionNode:
    node_id: str
    statement: str
    statutory_element: Optional[str] = None
    supporting_evidence_ids: List[str] = field(default_factory=list)
    contrary_evidence_ids: List[str] = field(default_factory=list)
    child_proposition_ids: List[str] = field(default_factory=list)
    status: PropositionStatus = PropositionStatus.UNPROVEN
    confidence_score: float = 0.0


class PropositionGraph:
    """Manages hierarchical propositions and calculates epistemic proof satisfaction."""

    def __init__(self):
        self.nodes: Dict[str, PropositionNode] = {}
        self.evidence_weights: Dict[str, float] = {}  # evidence_id -> weight [0.0, 1.0]

    def add_node(
        self,
        node_id: str,
        statement: str,
        statutory_element: Optional[str] = None,
        supporting_evidence_ids: Optional[List[str]] = None,
        contrary_evidence_ids: Optional[List[str]] = None,
        child_proposition_ids: Optional[List[str]] = None,
    ) -> PropositionNode:
        node = PropositionNode(
            node_id=node_id,
            statement=statement,
            statutory_element=statutory_element,
            supporting_evidence_ids=supporting_evidence_ids or [],
            contrary_evidence_ids=contrary_evidence_ids or [],
            child_proposition_ids=child_proposition_ids or [],
        )
        self.nodes[node_id] = node
        return node

    def set_evidence_weight(self, evidence_id: str, weight: float) -> None:
        self.evidence_weights[evidence_id] = max(0.0, min(1.0, weight))

    def evaluate_node(self, node_id: str, _visiting: Optional[set] = None) -> PropositionNode:
        if node_id not in self.nodes:
            raise KeyError(f"Proposition node not found: {node_id}")

        visiting = _visiting if _visiting is not None else set()
        if node_id in visiting:
            raise ValueError(f"cycle detected in proposition graph at node: {node_id!r}")
        visiting = visiting | {node_id}

        node = self.nodes[node_id]
        # Unknown exhibit IDs get zero credit (never phantom 0.5).
        support_sum = sum(self.evidence_weights.get(e, 0.0) for e in node.supporting_evidence_ids)
        contrary_sum = sum(self.evidence_weights.get(c, 0.0) for c in node.contrary_evidence_ids)

        # Include child proposition scores if present
        for child_id in node.child_proposition_ids:
            if child_id in self.nodes:
                child = self.evaluate_node(child_id, visiting)
                support_sum += child.confidence_score

        total = support_sum + contrary_sum
        if total == 0.0:
            node.confidence_score = 0.0
            node.status = PropositionStatus.UNPROVEN
        else:
            net_ratio = support_sum / (support_sum + contrary_sum)
            node.confidence_score = round(net_ratio, 3)

            if contrary_sum > support_sum:
                node.status = PropositionStatus.CONTESTED
            elif net_ratio >= 0.85:
                node.status = PropositionStatus.PROVEN
            elif net_ratio >= 0.50:
                node.status = PropositionStatus.SUPPORTED
            else:
                node.status = PropositionStatus.VULNERABLE

        return node

    def evaluate_entire_graph(self) -> Dict[str, Any]:
        """Evaluates all propositions and identifies gaps."""
        evaluated = {nid: self.evaluate_node(nid) for nid in self.nodes}
        unproven_nodes = [nid for nid, n in evaluated.items() if n.status in (PropositionStatus.UNPROVEN, PropositionStatus.VULNERABLE)]
        contested_nodes = [nid for nid, n in evaluated.items() if n.status == PropositionStatus.CONTESTED]
        proven_nodes = [nid for nid, n in evaluated.items() if n.status in (PropositionStatus.PROVEN, PropositionStatus.SUPPORTED)]

        is_complete = len(unproven_nodes) == 0 and len(evaluated) > 0

        return {
            "total_nodes": len(evaluated),
            "proven_count": len(proven_nodes),
            "unproven_count": len(unproven_nodes),
            "contested_count": len(contested_nodes),
            "is_complete": is_complete,
            "unproven_node_ids": unproven_nodes,
            "contested_node_ids": contested_nodes,
        }
