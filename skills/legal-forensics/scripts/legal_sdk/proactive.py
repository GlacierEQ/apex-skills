"""Proactive Legal Reasoning Engine.

Synthesizes the full case-intelligence state into proactive, asserted
findings: contradiction-driven impeachment, impossibility-driven vacatur,
docket-anomaly-driven judicial offender attribution, and discovery-driven
next steps. Asserts directly when the record supports; fails closed otherwise.
No hedging, no unnamed-actor evasion.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List

from legal_sdk.attribution import DirectAttributionEngine


@dataclass
class ProactiveFinding:
    category: str
    actor: str
    assertion: str
    evidence_ids: List[str]
    confidence: str
    is_unhedged: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ProactiveLegalReasoningEngine:
    """Produces proactive asserted findings from case intelligence state."""

    def __init__(self) -> None:
        self.attribution_engine = DirectAttributionEngine()
        self.findings: List[ProactiveFinding] = []

    def reason_from_intelligence(self, engine: Any) -> List[ProactiveFinding]:
        """Derive proactive findings from a CaseIntelligenceEngine (or dict snapshot)."""
        self.findings = []

        # Contradictions → impeachment assertions
        contradictions = getattr(engine, "contradiction_engine", None)
        if contradictions is not None:
            for c in getattr(contradictions, "contradictions", []):
                actor = getattr(c, "actor", None) or (c.get("actor") if isinstance(c, dict) else None)
                topic = getattr(c, "topic", None) or (c.get("topic") if isinstance(c, dict) else None)
                ev_ids = []
                if isinstance(c, dict):
                    ev_ids = [c.get("event_a_id"), c.get("event_b_id")]
                else:
                    ev_ids = [getattr(c, "event_a_id", None), getattr(c, "event_b_id", None)]
                ev_ids = [str(x) for x in ev_ids if x]
                if actor and topic and ev_ids:
                    attr = self.attribution_engine.attribute(
                        actor=actor,
                        action=f"made inconsistent statements regarding {topic}",
                        legal_standard="FRE 613 prior inconsistent statement impeachment",
                        evidence_ids=ev_ids,
                        facts=[f"Contradiction on topic: {topic}"],
                    )
                    self.findings.append(ProactiveFinding(
                        category="IMPEACHMENT",
                        actor=actor,
                        assertion=attr.direct_statement,
                        evidence_ids=ev_ids,
                        confidence=attr.confidence,
                    ))

        # Impossibility findings → vacatur / fraud-on-court assertions
        impossibilities = getattr(engine, "_impossibility_findings", None)
        if impossibilities is None and hasattr(engine, "impossibilities"):
            impossibilities = engine.impossibilities
        for imp in (impossibilities or []):
            is_imp = imp.get("is_physically_impossible") if isinstance(imp, dict) else getattr(imp, "is_physically_impossible", False)
            if not is_imp:
                continue
            actor = imp.get("actor") if isinstance(imp, dict) else getattr(imp, "actor", None)
            expl = imp.get("explanation") if isinstance(imp, dict) else getattr(imp, "explanation", None)
            fid = imp.get("finding_id") if isinstance(imp, dict) else getattr(imp, "finding_id", None)
            ev_ids = [str(fid)] if fid else []
            if actor and ev_ids:
                attr = self.attribution_engine.attribute(
                    actor=actor,
                    action="engaged in physically impossible conduct",
                    legal_standard="FRCP 60(b)(4) void order / fraud on the court",
                    evidence_ids=ev_ids,
                    facts=[expl or "Physical impossibility confirmed"],
                )
                self.findings.append(ProactiveFinding(
                    category="IMPOSSIBILITY",
                    actor=actor,
                    assertion=attr.direct_statement,
                    evidence_ids=ev_ids,
                    confidence=attr.confidence,
                ))

        # Docket anomalies → judicial offender attribution
        auditor = getattr(engine, "court_record_auditor", None)
        if auditor is not None and hasattr(engine, "audit_docket_entries"):
            pass
        # Use any precomputed anomalies if present
        anomalies = getattr(engine, "judicial_anomalies_cache", None)
        if anomalies:
            for a in anomalies:
                judge = a.get("actors_involved", [None])[0] if isinstance(a, dict) else None
                if not judge or judge in ("Court Clerk", "UNKNOWN"):
                    continue
                ev_ids = a.get("fre902_evidence_ids") if isinstance(a, dict) else None
                if not ev_ids:
                    continue
                jf = self.attribution_engine.attribute_judicial_offender(
                    judge=judge,
                    anomaly_type=a.get("anomaly_type", "DOCKET_ANOMALY"),
                    docket_no=a.get("docket_no"),
                    description=a.get("description", "committed docket anomaly"),
                    evidence_ids=ev_ids,
                )
                self.findings.append(ProactiveFinding(
                    category="JUDICIAL_OFFENDER",
                    actor=judge,
                    assertion=jf.direct_statement,
                    evidence_ids=ev_ids,
                    confidence="HIGH",
                ))

        return self.findings

    def to_dict(self) -> Dict[str, Any]:
        return {"findings_count": len(self.findings), "findings": [f.to_dict() for f in self.findings]}
