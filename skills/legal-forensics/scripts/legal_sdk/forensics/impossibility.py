"""Temporal & Physical Impossibility Detection Engine.

Dissects claims involving time-space transitions to establish physical impossibility.
Exemplified by the classic '39-second impossibility' where an adverse actor claims
to have conducted physical transit, reviewed voluminous files, or appeared at distant
locations in an impossibly compressed temporal window.
"""
from __future__ import annotations

import math

from legal_sdk.types import ForensicEvent, ImpossibilityFinding


class ImpossibilityDetector:
    """Calculates velocity requirements, duration feasibility, and flags physical impossibilities."""

    @classmethod
    def analyze_transition(
        cls,
        start_event: ForensicEvent,
        end_event: ForensicEvent,
        distance_miles: float,
        max_feasible_speed_mph: float = 75.0,
    ) -> ImpossibilityFinding:
        """
        Analyzes the physical transition between two events.
        If the required travel speed exceeds max_feasible_speed_mph, flags as physically impossible.
        """
        start_epoch = start_event.epoch_timestamp or 0.0
        end_epoch = end_event.epoch_timestamp or 0.0

        if distance_miles < 0:
            raise ValueError(f"distance_miles must be >= 0: {distance_miles!r}")
        if end_epoch < start_epoch:
            raise ValueError(
                f"end event precedes start event: {start_event.event_id} "
                f"({start_epoch}) -> {end_event.event_id} ({end_epoch})"
            )

        elapsed_seconds = end_epoch - start_epoch
        if elapsed_seconds <= 0:
            # Zero elapsed + zero distance is not impossibility; zero elapsed
            # + positive distance is impossible regardless of speed logic.
            elapsed_seconds = 0.0

        elapsed_hours = elapsed_seconds / 3600.0
        required_speed_mph = (
            (distance_miles / elapsed_hours) if elapsed_hours > 0 else float("inf")
            if distance_miles > 0
            else 0.0
        )

        is_impossible = required_speed_mph > max_feasible_speed_mph if distance_miles > 0 else False

        explanation = (
            f"Transition between '{start_event.location or 'Origin'}' and '{end_event.location or 'Destination'}' "
            f"spans {distance_miles:.2f} miles in {elapsed_seconds:.1f} seconds. "
            f"Requires an average transit speed of {required_speed_mph:.1f} MPH "
            f"(maximum terrestrial feasible speed: {max_feasible_speed_mph} MPH)."
        )
        if is_impossible:
            explanation = f"[PHYSICAL IMPOSSIBILITY CONFIRMED] {explanation}"

        return ImpossibilityFinding(
            finding_id=f"IMPOSS-{start_event.event_id}-{end_event.event_id}",
            actor=start_event.actor,
            start_event_id=start_event.event_id,
            end_event_id=end_event.event_id,
            elapsed_seconds=elapsed_seconds,
            distance_miles=distance_miles,
            required_speed_mph=required_speed_mph if math.isfinite(required_speed_mph) else 999999.0,
            is_physically_impossible=is_impossible,
            explanation=explanation,
        )

    @classmethod
    def evaluate_voluminous_review_impossibility(
        cls,
        event: ForensicEvent,
        page_count: int,
        elapsed_seconds: float,
        min_seconds_per_page: float = 15.0,
    ) -> ImpossibilityFinding:
        """
        Analyzes claims of reviewing voluminous records (e.g. reviewing 500 pages in 3 minutes).
        Calculates reading speed feasibility and flags impossibility.
        """
        if not isinstance(page_count, int) or page_count <= 0:
            raise ValueError(f"page_count must be a positive int: {page_count!r}")
        if elapsed_seconds < 0:
            raise ValueError(f"elapsed_seconds must be >= 0: {elapsed_seconds!r}")
        required_seconds = page_count * min_seconds_per_page
        is_impossible = elapsed_seconds < (required_seconds / 5.0)  # Beyond superhuman reading limit

        explanation = (
            f"Actor claims to have reviewed {page_count} pages in {elapsed_seconds:.1f} seconds "
            f"({elapsed_seconds / page_count:.2f} sec/page). Human minimum for comprehension is {min_seconds_per_page} sec/page. "
            f"Total minimum required time: {required_seconds:.1f} seconds."
        )
        if is_impossible:
            explanation = f"[COGNITIVE / READING IMPOSSIBILITY CONFIRMED] {explanation}"

        return ImpossibilityFinding(
            finding_id=f"REVIEW-IMPOSS-{event.event_id}",
            actor=event.actor,
            start_event_id=event.event_id,
            end_event_id=event.event_id,
            elapsed_seconds=elapsed_seconds,
            distance_miles=0.0,
            required_speed_mph=0.0,
            is_physically_impossible=is_impossible,
            explanation=explanation,
        )
