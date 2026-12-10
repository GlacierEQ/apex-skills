"""Base Cause of Action and Element Modeling Engine.

Provides generalized, rigorous structures for defining statutory and common law
claims, testing prima facie sufficiency, and mapping allegations to required elements.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional

from legal_sdk.types import CauseOfActionEvaluation


def is_element_supported(facts: List[str], evidence_ids: List[str]) -> bool:
    """True iff at least one non-blank fact and one non-blank evidence ID."""
    return any(str(f).strip() for f in (facts or [])) and any(
        str(e).strip() for e in (evidence_ids or [])
    )


@dataclass
class StatutoryElement:
    element_id: str
    name: str
    description: str
    statutory_cite: str
    is_mandatory: bool = True
    evidentiary_standard: str = "Preponderance of the Evidence"


class CauseOfAction(ABC):
    """Abstract base class for all statutory and constitutional causes of action."""

    def __init__(
        self,
        claim_id: str,
        claim_name: str,
        statute_or_doctrine: str,
        jurisdiction: str = "Federal",
    ):
        self.claim_id = claim_id
        self.claim_name = claim_name
        self.statute_or_doctrine = statute_or_doctrine
        self.jurisdiction = jurisdiction
        self.elements: List[StatutoryElement] = self._define_elements()

    @abstractmethod
    def _define_elements(self) -> List[StatutoryElement]:
        """Defines the statutory elements that must be satisfied."""

    @abstractmethod
    def evaluate(
        self,
        facts_by_element: Dict[str, List[str]],
        evidence_by_element: Dict[str, List[str]],
        defenses_raised: Optional[List[str]] = None,
    ) -> CauseOfActionEvaluation:
        """Evaluates whether the pleaded facts and evidence satisfy each element."""

    def generate_pleading_paragraphs(
        self,
        count_number: int,
        defendants: List[str],
        facts_by_element: Dict[str, List[str]],
    ) -> List[str]:
        """Generates standard numbered pleading paragraphs for this cause of action."""
        lines: List[str] = [
            f"COUNT {count_number}: {self.claim_name.upper()}",
            f"({self.statute_or_doctrine})",
            f"(Against Defendants {', '.join(defendants)})",
            "",
            "1. Plaintiff re-alleges and incorporates by reference all preceding paragraphs as though fully set forth herein.",
        ]
        para_idx = 2
        for el in self.elements:
            facts = facts_by_element.get(el.element_id, [])
            if facts:
                for f in facts:
                    lines.append(f"{para_idx}. In violation of {el.statutory_cite}, Defendants engaged in {el.name.lower()}: {f}")
                    para_idx += 1
            else:
                lines.append(
                    f"{para_idx}. [REVIEW REQUIRED: no facts pleaded for element {el.name} "
                    f"pursuant to {el.statutory_cite} — plead with particularity or omit this element.]"
                )
                para_idx += 1

        lines.append(
            f"{para_idx}. As a direct and proximate result of Defendants' unlawful conduct under {self.statute_or_doctrine}, "
            "Plaintiff sustained substantial damages and harm as set forth herein."
        )
        return lines
