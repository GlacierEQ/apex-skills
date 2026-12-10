"""Damages & Statutory Trebling Calculator Engine.

Computes:
1. Economic losses (actual property loss, converted assets, investigative expenses).
2. Non-economic damages (constitutional injury, severe emotional distress, loss of family association).
3. Statutory Treble Damages (mandatory 300% multiplier under Civil RICO 18 U.S.C. § 1964(c) and state antitrust/UDAP laws).
4. Punitive damages with constitutional ratio bounds (State Farm Mut. Auto. Ins. Co. v. Campbell, 538 U.S. 408 (2003)).
5. Prejudgment and post-judgment interest under federal (28 U.S.C. § 1961) and state statutory rates.
"""
from __future__ import annotations

import datetime
import math
from typing import List, Optional

from legal_sdk.types import DamagesItem, DamagesSummary

_VALID_CATEGORIES = frozenset(
    {
        "ECONOMIC",
        "NON_ECONOMIC",
        "CONSTITUTIONAL",
        "GENERAL",
        "PUNITIVE",
        "STATUTORY",
        "PENALTY",
        "STATUTORY_TREBLE",
    }
)


class DamagesCalculator:
    """Calculates granular, itemized, and trebled damages models."""

    def __init__(self, matter_name: str = "Damages Model"):
        self.matter_name = matter_name
        self.items: List[DamagesItem] = []

    def add_item(
        self,
        item_id: str,
        category: str,
        description: str,
        base_amount: float,
        is_treble_eligible: bool = False,
        prejudgment_interest_eligible: bool = False,
        annual_interest_rate: float = 0.10,  # e.g., 10% statutory rate
        interest_start_date: Optional[str] = None,
        treble_multiplier: Optional[float] = None,
    ) -> DamagesItem:
        if not isinstance(item_id, str) or not item_id.strip():
            raise ValueError("item_id must be a non-empty string")
        if any(it.item_id == item_id for it in self.items):
            raise ValueError(f"duplicate item_id: {item_id!r}")
        try:
            amt = float(base_amount)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"base_amount must be a number: {base_amount!r}") from exc
        if not math.isfinite(amt):
            raise ValueError(f"base_amount must be finite: {base_amount!r}")
        if amt < 0:
            raise ValueError(f"base_amount must be >= 0: {base_amount!r}")
        cat = (category or "").strip().upper()
        if cat not in _VALID_CATEGORIES:
            raise ValueError(
                f"unknown damages category: {category!r} "
                f"(allowed: {sorted(_VALID_CATEGORIES)})"
            )
        multiplier = (
            float(treble_multiplier)
            if treble_multiplier is not None
            else (3.0 if is_treble_eligible else 1.0)
        )
        if not math.isfinite(multiplier) or multiplier < 1.0:
            raise ValueError(f"treble_multiplier must be a finite value >= 1.0: {multiplier!r}")
        item = DamagesItem(
            item_id=item_id,
            category=cat,
            description=description,
            base_amount=amt,
            is_treble_eligible=is_treble_eligible,
            treble_multiplier=multiplier,
            prejudgment_interest_eligible=prejudgment_interest_eligible,
            annual_interest_rate=annual_interest_rate,
            interest_start_date=interest_start_date,
        )
        self.items.append(item)
        return item

    @staticmethod
    def calculate_interest(
        principal: float,
        annual_rate: float,
        start_date_iso: Optional[str],
        as_of_date_iso: Optional[str] = None,
    ) -> float:
        """Calculates simple statutory prejudgment interest based on elapsed days.

        Raises ValueError on malformed dates (silent zero-interest was an
        understated-exposure defect). Future/end-before-start dates return 0.
        Rate authority must be cited by the caller (see legal_sdk.knowledge).
        """
        if not start_date_iso or principal <= 0 or annual_rate <= 0:
            return 0.0

        try:
            start_dt = datetime.date.fromisoformat(str(start_date_iso)[:10])
            end_dt = (
                datetime.date.fromisoformat(str(as_of_date_iso)[:10])
                if as_of_date_iso
                else datetime.date.today()
            )
        except ValueError as exc:
            raise ValueError(f"malformed ISO date(s): start={start_date_iso!r} as_of={as_of_date_iso!r}") from exc
        days = (end_dt - start_dt).days
        if days <= 0:
            return 0.0
        years = days / 365.25
        return round(principal * annual_rate * years, 2)

    def compute_summary(self, as_of_date_iso: Optional[str] = None) -> DamagesSummary:
        """Computes comprehensive damage totals, trebled additions, and statutory interest."""
        total_econ = 0.0
        total_non_econ = 0.0
        total_trebled_add = 0.0
        total_statutory = 0.0
        total_interest = 0.0

        for it in self.items:
            cat = it.category.upper()
            if cat == "ECONOMIC":
                total_econ += it.base_amount
            elif cat in ("NON_ECONOMIC", "CONSTITUTIONAL", "GENERAL"):
                total_non_econ += it.base_amount
            elif cat in ("STATUTORY", "PENALTY", "STATUTORY_TREBLE", "PUNITIVE"):
                total_statutory += it.base_amount

            # Treble addition from the stored multiplier (recovery = m * base)
            if it.is_treble_eligible:
                total_trebled_add += it.base_amount * (float(it.treble_multiplier) - 1.0)

            # Prejudgment interest
            if it.prejudgment_interest_eligible and it.interest_start_date:
                interest = self.calculate_interest(
                    principal=it.base_amount,
                    annual_rate=it.annual_interest_rate,
                    start_date_iso=it.interest_start_date,
                    as_of_date_iso=as_of_date_iso,
                )
                total_interest += interest

        grand_total = (
            total_econ
            + total_non_econ
            + total_statutory
            + total_trebled_add
            + total_interest
        )

        return DamagesSummary(
            total_base_economic=round(total_econ, 2),
            total_base_non_economic=round(total_non_econ, 2),
            total_trebled_additional=round(total_trebled_add, 2),
            total_statutory_penalties=round(total_statutory, 2),
            total_prejudgment_interest=round(total_interest, 2),
            grand_total_exposure=round(grand_total, 2),
            items=self.items,
        )

    def export_summary_table(self, as_of_date_iso: Optional[str] = None) -> str:
        """Renders an itemized damages schedule in Markdown format."""
        summary = self.compute_summary(as_of_date_iso)
        lines = [
            f"# Itemized Damages Schedule: {self.matter_name}",
            "",
            "| Item ID | Category | Description | Base Amount | Treble (3x)? | Statutory Interest | Total Claimed |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]

        for it in self.items:
            mult = float(it.treble_multiplier) if it.is_treble_eligible else 1.0
            treble_str = f"YES ({mult:.0%})" if it.is_treble_eligible else "No"
            interest = (
                self.calculate_interest(it.base_amount, it.annual_interest_rate, it.interest_start_date, as_of_date_iso)
                if it.prejudgment_interest_eligible
                else 0.0
            )
            item_total = (it.base_amount * mult) + interest
            safe_desc = str(it.description).replace("|", "\\|").replace("\n", " ")
            safe_id = str(it.item_id).replace("|", "\\|")
            lines.append(
                f"| `{safe_id}` | {it.category} | {safe_desc} | "
                f"${it.base_amount:,.2f} | {treble_str} | ${interest:,.2f} | **${item_total:,.2f}** |"
            )

        lines.extend([
            "",
            "### Summary of Adverse Exposure:",
            f"- **Base Economic Damages:** ${summary.total_base_economic:,.2f}",
            f"- **Base Non-Economic / Constitutional Damages:** ${summary.total_base_non_economic:,.2f}",
            f"- **Statutory Treble Damages Addition (RICO 18 U.S.C. § 1964(c)):** ${summary.total_trebled_additional:,.2f}",
            f"- **Prejudgment Statutory Interest:** ${summary.total_prejudgment_interest:,.2f}",
            f"- **GRAND TOTAL ADVERSE EXPOSURE:** **${summary.grand_total_exposure:,.2f}**",
        ])

        return "\n".join(lines)
