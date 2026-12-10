"""Contradiction & Impeachment-Outline Engine.

Dissects testimony against contemporaneous forensic records to detect:
1. Statement vs. Statement candidates (prior inconsistent statements, FRE 613).
2. Statement vs. Objective Record candidates (impeachment by electronic record/metadata).

Keyword co-occurrence flags CANDIDATES FOR REVIEW — a lawyer must assess
negation, context, and hearsay purpose before confrontation. Outputs are
impeachment outlines, not perjury adjudications (material falsity + willfulness
+ proof beyond the cited exhibit are for the tribunal under FRE 607/613).
"""
from __future__ import annotations

from typing import List, Optional

from legal_sdk.forensics.timeline import ForensicTimeline
from legal_sdk.types import Contradiction, ForensicEvent


class ContradictionEngine:
    """Detects and formulates perjury and contradiction findings."""

    def __init__(self, timeline: Optional[ForensicTimeline] = None):
        self.timeline = timeline or ForensicTimeline()
        self.contradictions: List[Contradiction] = []

    def record_contradiction(
        self,
        contradiction_id: str,
        actor: str,
        topic: str,
        event_a: ForensicEvent,
        event_b: ForensicEvent,
        inconsistency_type: str = "STATEMENT_VS_RECORD",
        impeachment_utility: str = "",
        severity: str = "HIGH",
    ) -> Contradiction:
        """Explicitly records an identified factual contradiction between two evidentiary events."""
        c = Contradiction(
            contradiction_id=contradiction_id,
            actor=actor,
            topic=topic,
            event_a_id=event_a.event_id,
            event_a_claim=event_a.verbatim_text or event_a.action_description,
            event_a_source=event_a.source_name,
            event_b_id=event_b.event_id,
            event_b_claim=event_b.verbatim_text or event_b.action_description,
            event_b_source=event_b.source_name,
            inconsistency_type=inconsistency_type,
            impeachment_utility=impeachment_utility or f"Witness cannot reconcile {event_a.source_name} with {event_b.source_name}",
            severity=severity,
        )
        self.contradictions.append(c)
        return c

    def scan_topic_inconsistencies(self, topic_keywords: List[str], actor: str) -> List[Contradiction]:
        """Flags CANDIDATE pairs for human review (keyword co-occurrence).

        Not a finding of contradiction: the caller must verify negation and
        context before any confrontation.
        """
        actor_events = self.timeline.get_events_for_actor(actor)
        topic_events: List[ForensicEvent] = []

        for ev in actor_events:
            combined_text = f"{ev.action_description} {ev.verbatim_text or ''}".lower()
            if any(kw.lower() in combined_text for kw in topic_keywords):
                topic_events.append(ev)

        findings: List[Contradiction] = []
        for i in range(len(topic_events)):
            for j in range(i + 1, len(topic_events)):
                ev1 = topic_events[i]
                ev2 = topic_events[j]
                # If different sources or timestamps, check potential friction
                # Flag pairs for review
                if ev1.source_name != ev2.source_name and ev1.action_description != ev2.action_description:
                    c = self.record_contradiction(
                        contradiction_id=f"CONTRA-{ev1.event_id}-{ev2.event_id}",
                        actor=actor,
                        topic=", ".join(topic_keywords),
                        event_a=ev1,
                        event_b=ev2,
                        inconsistency_type="STATEMENT_VS_STATEMENT",
                        impeachment_utility=f"Confront {actor} with prior statement in {ev1.source_name} against subsequent assertion in {ev2.source_name}.",
                    )
                    findings.append(c)

        return findings

    def export_perjury_trap_matrix(self) -> str:
        """Exports an impeachment-outline matrix in Markdown format."""
        lines = [
            "# Impeachment Outline & Contradiction Candidates",
            "",
            "| ID | Actor | Topic | Event A (Statement/Source) | Event B (Refuting Record/Source) | Impeachment Strategy | Severity |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]

        def _esc(s: str) -> str:
            return str(s).replace("|", "\\|").replace("\n", " ")

        for c in self.contradictions:
            lines.append(
                f"| `{c.contradiction_id}` | **{_esc(c.actor)}** | {_esc(c.topic)} | "
                f"\"{_esc(c.event_a_claim)}\" *({_esc(c.event_a_source)})* | "
                f"\"{_esc(c.event_b_claim)}\" *({_esc(c.event_b_source)})* | "
                f"{_esc(c.impeachment_utility)} | `{c.severity}` |"
            )

        return "\n".join(lines)
