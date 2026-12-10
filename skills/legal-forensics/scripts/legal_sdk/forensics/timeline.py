"""Forensic Chronology & Multi-Source Timeline Engine.

Ingests, normalizes, and aligns contemporaneous electronic records, chat logs,
police dispatch data, medical admissions, and court dockets into a unified,
second-by-second master timeline.
"""
from __future__ import annotations

import datetime
import math
from typing import Any, Dict, List, Optional

from legal_sdk.types import ForensicEvent


class ForensicTimeline:
    """Master chronological sequence manager for evidentiary events."""

    def __init__(self, matter_name: str = "Forensic Investigation"):
        self.matter_name = matter_name
        self.events: List[ForensicEvent] = []

    @staticmethod
    def parse_iso_or_epoch(timestamp_str: str) -> float:
        """Parses an ISO 8601 string or numeric string into epoch seconds.

        Raises ValueError on unparseable or non-finite input (previously
        returned epoch 0.0, silently poisoning sort order and windows).
        """
        if not isinstance(timestamp_str, str) or not timestamp_str.strip():
            raise ValueError(f"unparseable timestamp: {timestamp_str!r}")
        s = timestamp_str.strip()
        # Try epoch float first
        try:
            v = float(s)
            if math.isfinite(v):
                return v
        except ValueError:
            pass

        # Try standard ISO formats
        for fmt in (
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M:%S%z",
            "%Y-%m-%d",
        ):
            try:
                dt = datetime.datetime.strptime(s, fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=datetime.timezone.utc)
                return dt.timestamp()
            except ValueError:
                continue

        raise ValueError(f"unparseable timestamp: {timestamp_str!r}")

    def add_event(
        self,
        event_id: str,
        timestamp: str,
        actor: str,
        action_description: str,
        source_name: str = "",
        location: Optional[str] = None,
        verbatim_text: Optional[str] = None,
        evidence_item_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ForensicEvent:
        epoch = self.parse_iso_or_epoch(timestamp)
        ev = ForensicEvent(
            event_id=event_id,
            timestamp=timestamp,
            epoch_timestamp=epoch,
            source_name=source_name,
            actor=actor,
            location=location,
            action_description=action_description,
            verbatim_text=verbatim_text,
            evidence_item_id=evidence_item_id,
            metadata=metadata or {},
        )
        self.events.append(ev)
        self.events.sort(key=lambda x: x.epoch_timestamp or 0.0)
        return ev

    def get_events_for_actor(self, actor: str) -> List[ForensicEvent]:
        return [e for e in self.events if e.actor.lower() == actor.lower()]

    def get_events_between(self, start_iso: str, end_iso: str) -> List[ForensicEvent]:
        start_epoch = self.parse_iso_or_epoch(start_iso)
        end_epoch = self.parse_iso_or_epoch(end_iso)
        return [
            e for e in self.events
            if e.epoch_timestamp is not None and start_epoch <= e.epoch_timestamp <= end_epoch
        ]

    def export_chronology_table(self) -> str:
        """Renders an evidentiary chronology table in Markdown format."""
        lines = [
            f"# Evidentiary Master Chronology: {self.matter_name}",
            "",
            "| Timestamp | Actor | Location | Action / Statement | Evidence Source |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
        for e in self.events:
            loc = e.location or "-"
            src = f"`{e.evidence_item_id}` ({e.source_name})" if e.evidence_item_id else (e.source_name or "-")
            text = e.verbatim_text if e.verbatim_text else e.action_description
            lines.append(f"| {e.timestamp} | **{e.actor}** | {loc} | {text} | {src} |")

        return "\n".join(lines)
