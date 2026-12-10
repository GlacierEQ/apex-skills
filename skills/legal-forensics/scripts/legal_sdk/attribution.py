"""Direct Attribution Engine.

Proactive, unhedged legal attribution: when the record unambiguously supports
responsibility, name the actor and the act directly. No self-undermining
qualifiers, no unnamed-actor evasion, no deferential weakening. Fails closed
on missing proof — never manufactures attribution from thin air.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional

from legal_sdk.fidelity.assertion_doctrine import LegalAssertionEngine


@dataclass
class Attribution:
    actor: str
    action: str
    legal_standard: str
    evidence_ids: List[str]
    facts: List[str]
    direct_statement: str
    confidence: str
    is_unhedged: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class JudicialOffenderFinding:
    judge: str
    anomaly_type: str
    docket_no: Optional[str]
    description: str
    evidence_ids: List[str]
    direct_statement: str
    is_unhedged: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DirectAttributionEngine:
    """Attributes responsibility directly when proof supports it; fails closed otherwise."""

    def __init__(self) -> None:
        self.assertion_engine = LegalAssertionEngine()
        self.attributions: List[Attribution] = []
        self.judicial_offenders: List[JudicialOffenderFinding] = []

    def attribute(
        self,
        actor: str,
        action: str,
        legal_standard: str,
        evidence_ids: Optional[List[str]] = None,
        facts: Optional[List[str]] = None,
    ) -> Attribution:
        """Produce a direct, unhedged attribution. Fails closed on missing proof."""
        clean_actor = (actor or "").strip()
        clean_action = (action or "").strip()
        clean_std = (legal_standard or "").strip()
        ev = [str(e).strip() for e in (evidence_ids or []) if str(e).strip()]
        fs = [str(f).strip() for f in (facts or []) if str(f).strip()]

        if not clean_actor:
            raise ValueError("actor is required for direct attribution")
        if not clean_action:
            raise ValueError("action is required for direct attribution")
        if not clean_std:
            raise ValueError("legal_standard is required for direct attribution")
        if not ev:
            raise ValueError("evidence_ids must be non-empty for direct attribution (fail-closed)")
        if not fs:
            raise ValueError("facts must be non-empty for direct attribution (fail-closed)")

        direct = self.assertion_engine.enforce_unhedged_allegation(clean_actor, clean_action, clean_std)
        attribution = Attribution(
            actor=clean_actor,
            action=clean_action,
            legal_standard=clean_std,
            evidence_ids=ev,
            facts=fs,
            direct_statement=direct,
            confidence="HIGH" if len(ev) >= 2 else "MODERATE",
            is_unhedged=True,
        )
        self.attributions.append(attribution)
        return attribution

    def attribute_judicial_offender(
        self,
        judge: str,
        anomaly_type: str,
        docket_no: Optional[str],
        description: str,
        evidence_ids: Optional[List[str]] = None,
    ) -> JudicialOffenderFinding:
        """Attribute responsibility to a judicial officer when evidence unambiguously supports it."""
        clean_judge = (judge or "").strip()
        clean_anomaly = (anomaly_type or "").strip()
        clean_desc = (description or "").strip()
        ev = [str(e).strip() for e in (evidence_ids or []) if str(e).strip()]

        if not clean_judge:
            raise ValueError("judge is required for judicial offender attribution")
        if not clean_anomaly:
            raise ValueError("anomaly_type is required")
        if not clean_desc:
            raise ValueError("description is required")
        if not ev:
            raise ValueError("evidence_ids must be non-empty for judicial offender attribution (fail-closed)")

        direct = f"{clean_judge} {clean_desc} in direct violation of due process and judicial conduct standards."
        finding = JudicialOffenderFinding(
            judge=clean_judge,
            anomaly_type=clean_anomaly,
            docket_no=docket_no,
            description=clean_desc,
            evidence_ids=ev,
            direct_statement=direct,
            is_unhedged=True,
        )
        self.judicial_offenders.append(finding)
        return finding

    def purge_hedges(self, text: str) -> str:
        """Remove hedging qualifiers from text; return assertive version."""
        report = self.assertion_engine.audit_text(text)
        return report.purged_text

    def audit_attribution_text(self, text: str) -> Dict[str, Any]:
        return self.assertion_engine.audit_text(text).to_dict()

    def call_it_what_it_is(self, text: str) -> str:
        """Alias: purge hedges and return direct assertion."""
        return self.purge_hedges(text)
