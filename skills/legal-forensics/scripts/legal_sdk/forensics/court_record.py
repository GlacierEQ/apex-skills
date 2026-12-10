from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class DocketAnomalyType(str, Enum):
    TIMESTAMP_INVERSION = "TIMESTAMP_INVERSION"
    EX_PARTE_COLLUSION = "EX_PARTE_COLLUSION"
    MISSING_MINUTES = "MISSING_MINUTES"
    UNSERVED_ORDER = "UNSERVED_ORDER"
    SEQUENCE_GAP = "SEQUENCE_GAP"
    RETROACTIVE_DOCKETING = "RETROACTIVE_DOCKETING"
    TRANSCRIPT_ALTERATION = "TRANSCRIPT_ALTERATION"


@dataclass
class DocketAnomaly:
    anomaly_type: DocketAnomalyType
    docket_no: Optional[str]
    timestamp: str
    description: str
    actors_involved: List[str] = field(default_factory=list)
    severity: str = "HIGH"
    fre902_evidence_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "anomaly_type": self.anomaly_type.value if isinstance(self.anomaly_type, DocketAnomalyType) else self.anomaly_type,
            "docket_no": self.docket_no,
            "timestamp": self.timestamp,
            "description": self.description,
            "actors_involved": self.actors_involved,
            "severity": self.severity,
            "fre902_evidence_ids": self.fre902_evidence_ids,
        }


class CourtRecordAuditor:

    def __init__(self, matter_name: str = "ESTATE-LITIGATION") -> None:
        self.matter_name = matter_name

    def audit_docket_entries(
        self,
        docket_entries: List[Dict[str, Any]],
    ) -> List[DocketAnomaly]:
        anomalies: List[DocketAnomaly] = []
        parsed_entries = self._normalize_entries(docket_entries)

        anomalies.extend(self._detect_sequence_gaps(parsed_entries))
        anomalies.extend(self._detect_timestamp_and_ex_parte_anomalies(parsed_entries))
        return anomalies

    def _normalize_entries(self, entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized: List[Dict[str, Any]] = []
        for e in entries:
            item = dict(e)
            raw_seq = item.get("sequence_number") or item.get("docket_no") or item.get("docket_number")
            seq_val: Optional[int] = None
            if raw_seq is not None:
                cleaned = "".join(ch for ch in str(raw_seq) if ch.isdigit())
                if cleaned:
                    seq_val = int(cleaned)
            item["_seq"] = seq_val
            normalized.append(item)
        return normalized

    def _detect_sequence_gaps(self, entries: List[Dict[str, Any]]) -> List[DocketAnomaly]:
        gaps: List[DocketAnomaly] = []
        valid_seqs = sorted([e["_seq"] for e in entries if e.get("_seq") is not None])
        if len(valid_seqs) < 2:
            return gaps

        for i in range(len(valid_seqs) - 1):
            curr_seq = valid_seqs[i]
            next_seq = valid_seqs[i + 1]
            if next_seq > curr_seq + 1:
                missing_range = f"{curr_seq + 1}..{next_seq - 1}" if next_seq > curr_seq + 2 else str(curr_seq + 1)
                gaps.append(
                    DocketAnomaly(
                        anomaly_type=DocketAnomalyType.SEQUENCE_GAP,
                        docket_no=f"Dkt-{missing_range}",
                        timestamp=datetime.now().isoformat(),
                        description=f"Omitted or concealed docket sequence gap detected between Dkt {curr_seq} and Dkt {next_seq} (missing: {missing_range}).",
                        actors_involved=["Court Clerk"],
                        severity="CRITICAL",
                    )
                )
        return gaps

    def _detect_timestamp_and_ex_parte_anomalies(self, entries: List[Dict[str, Any]]) -> List[DocketAnomaly]:
        findings: List[DocketAnomaly] = []
        for e in entries:
            docket_id = str(e.get("docket_no") or e.get("_seq") or "UNKNOWN")
            filed_time_str = str(e.get("filed_at") or e.get("timestamp") or "")
            served = e.get("served", True)
            is_ex_parte = e.get("is_ex_parte", False)
            title = str(e.get("title") or e.get("description") or "").lower()
            author = str(e.get("author") or e.get("filed_by") or "UNKNOWN")
            sign_time_str = str(e.get("signed_at") or "")

            if is_ex_parte and not served:
                findings.append(
                    DocketAnomaly(
                        anomaly_type=DocketAnomalyType.EX_PARTE_COLLUSION,
                        docket_no=docket_id,
                        timestamp=filed_time_str or datetime.now().isoformat(),
                        description=f"Ex parte entry filed without notice or certificate of service to operator: {e.get('title')}",
                        actors_involved=[author],
                        severity="CRITICAL",
                    )
                )

            if any(k in title for k in ("order", "decree", "judgment", "ruling", "injunction")) and not served:
                findings.append(
                    DocketAnomaly(
                        anomaly_type=DocketAnomalyType.UNSERVED_ORDER,
                        docket_no=docket_id,
                        timestamp=filed_time_str or datetime.now().isoformat(),
                        description=f"Judicial order or decree signed or docketed without transmission of notice to adverse pro se party: {e.get('title')}",
                        actors_involved=[author, "Court Clerk"],
                        severity="CRITICAL",
                    )
                )

            if sign_time_str and filed_time_str:
                self._check_timing_inversion(sign_time_str, filed_time_str, docket_id, title, author, findings)

        return findings

    def _check_timing_inversion(
        self,
        sign_str: str,
        filed_str: str,
        docket_id: str,
        title: str,
        author: str,
        findings: List[DocketAnomaly],
    ) -> None:
        try:
            sign_dt = datetime.fromisoformat(sign_str.replace("Z", "+00:00"))
            filed_dt = datetime.fromisoformat(filed_str.replace("Z", "+00:00"))
            delta_seconds = (sign_dt - filed_dt).total_seconds()
            if delta_seconds < 0:
                findings.append(
                    DocketAnomaly(
                        anomaly_type=DocketAnomalyType.TIMESTAMP_INVERSION,
                        docket_no=docket_id,
                        timestamp=filed_str,
                        description=f"Order signature predates motion filing by {abs(delta_seconds)} seconds (predetermined ruling / ex parte collusion): {title}",
                        actors_involved=[author],
                        severity="CRITICAL",
                    )
                )
            elif 0 <= delta_seconds < 30 and ("complex" in title or "decree" in title or "findings" in title):
                findings.append(
                    DocketAnomaly(
                        anomaly_type=DocketAnomalyType.TIMESTAMP_INVERSION,
                        docket_no=docket_id,
                        timestamp=filed_str,
                        description=f"Complex order signed merely {delta_seconds} seconds after motion filing (temporal impossibility of judicial review): {title}",
                        actors_involved=[author],
                        severity="CRITICAL",
                    )
                )
        except ValueError:
            return

    def audit_transcript_integrity(
        self,
        audio_duration_seconds: float,
        transcript_word_count: int,
        omitted_statements: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        omissions = omitted_statements or []
        minutes = max(audio_duration_seconds / 60.0, 0.01)
        words_per_minute = float(transcript_word_count) / minutes

        abnormal_speed = words_per_minute < 70.0 or words_per_minute > 260.0
        altered = abnormal_speed or len(omissions) > 0

        findings: List[str] = []
        if abnormal_speed:
            findings.append(
                f"Statistical speaking rate anomaly: {words_per_minute:.1f} WPM deviates from normal human speech (70-260 WPM), indicating redacted colloquy."
            )
        for om in omissions:
            spkr = om.get("speaker", "UNKNOWN")
            txt = om.get("text", "")
            findings.append(f"Omission confirmed in official transcript: Speaker {spkr} stated '{txt}' which is absent from certified transcript.")

        return {
            "is_altered": altered,
            "audio_duration_seconds": audio_duration_seconds,
            "transcript_word_count": transcript_word_count,
            "computed_words_per_minute": round(words_per_minute, 2),
            "omissions_count": len(omissions),
            "findings": findings,
            "remedy": "Demand production of raw court reporter audio recordings under FRE 902(13) and motion to correct transcript under FRAP 10(e) / FRCP 60(a).",
        }
