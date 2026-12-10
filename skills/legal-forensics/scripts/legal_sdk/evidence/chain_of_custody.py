"""Chain of Custody Ledger & Verification Engine.

Enforces unbroken, verifiable chain of custody records for forensic and legal artifacts
pursuant to Federal Rule of Evidence 901 and state evidence codes.
"""
from __future__ import annotations

import datetime
from typing import List, Optional, Tuple

from legal_sdk.types import CustodyAction, CustodyEntry, EvidenceItem


class ChainOfCustodyLedger:
    """Manages sequential custody records with cryptographic hash continuity."""

    def __init__(self, item: EvidenceItem):
        self.item = item

    def record_transfer(
        self,
        from_actor: str,
        to_actor: str,
        reason: str,
        current_sha256: str,
        timestamp: Optional[str] = None,
    ) -> CustodyEntry:
        """Records a transfer of physical or electronic custody."""
        ts = timestamp or datetime.datetime.now(datetime.timezone.utc).isoformat()
        verified = (current_sha256 == self.item.sha256)

        entry = CustodyEntry(
            timestamp=ts,
            actor=f"{from_actor} -> {to_actor}",
            action=CustodyAction.TRANSFERRED,
            details=f"Transfer from {from_actor} to {to_actor}. Reason: {reason}",
            sha256_at_step=current_sha256,
            verified=verified,
        )
        self.item.custody_chain.append(entry)
        return entry

    def record_analysis(
        self,
        examiner: str,
        tool_name: str,
        analysis_description: str,
        current_sha256: str,
        timestamp: Optional[str] = None,
    ) -> CustodyEntry:
        """Records forensic tool execution or analytical inspection."""
        ts = timestamp or datetime.datetime.now(datetime.timezone.utc).isoformat()
        verified = (current_sha256 == self.item.sha256)

        entry = CustodyEntry(
            timestamp=ts,
            actor=examiner,
            action=CustodyAction.ANALYZED,
            details=f"Analyzed using {tool_name}: {analysis_description}",
            sha256_at_step=current_sha256,
            verified=verified,
        )
        self.item.custody_chain.append(entry)
        return entry

    def verify_chain_continuity(self) -> Tuple[bool, List[str]]:
        """
        Validates that every custody entry preserves the item's cryptographic hash
        and that no unauthorized alterations occurred.
        """
        errors: List[str] = []

        if not self.item.custody_chain:
            return False, ["Custody chain is empty"]

        for idx, entry in enumerate(self.item.custody_chain):
            if entry.sha256_at_step != self.item.sha256:
                errors.append(
                    f"Break in custody chain at step {idx+1} ({entry.timestamp}, actor: {entry.actor}): "
                    f"hash changed from baseline {self.item.sha256[:12]} to {entry.sha256_at_step[:12]}"
                )
            if not entry.verified:
                errors.append(f"Step {idx+1} ({entry.timestamp}) is marked unverified")

        return len(errors) == 0, errors
