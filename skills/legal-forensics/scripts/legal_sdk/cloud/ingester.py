from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from legal_sdk.cloud.manager import CloudProvider, CloudStorageManager
from legal_sdk.evidence.chain_of_custody import ChainOfCustodyLedger
from legal_sdk.evidence.fre902 import FRE902Engine, FRE902Manifest
from legal_sdk.types import EvidenceItem, EvidenceType


@dataclass
class IngestedEvidenceItem:
    evidence_id: str
    original_remote_path: str
    local_path: str
    file_name: str
    file_size_bytes: int
    sha256_hash: str
    sha512_hash: str
    provider: CloudProvider
    manifest: FRE902Manifest
    evidence_item: EvidenceItem
    ledger: ChainOfCustodyLedger
    is_tampered_or_spoliated: bool = False
    notes: str = ""


@dataclass
class CloudIngestionResult:
    total_requested: int
    total_ingested: int
    total_bytes: int
    items: List[IngestedEvidenceItem] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    ledger_entries_recorded: int = 0


class CloudEvidenceIngester:
    def __init__(
        self,
        cloud_manager: Optional[CloudStorageManager] = None,
        target_evidence_dir: Optional[str] = None,
    ):
        self.cloud_mgr = cloud_manager or CloudStorageManager()
        # Safe default under cwd (no hardcoded host-specific absolute path).
        self.evidence_dir = Path(target_evidence_dir or Path.cwd() / "cloud_ingest")
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.fre902 = FRE902Engine()

    def ingest_file(
        self,
        remote_file_path: str,
        case_id: Optional[str] = None,
        expected_sha256: Optional[str] = None,
    ) -> IngestedEvidenceItem:
        case_id = case_id or os.environ.get("APEX_DEFAULT_CASE_ID", "CASE-DEFAULT-0000000")
        parts = remote_file_path.split(":", 1)
        remote_name = parts[0]
        remote = self.cloud_mgr.get_remote(remote_name)
        provider = remote.provider if remote else CloudProvider.GENERIC

        local_file = self.cloud_mgr.download_file(remote_file_path, str(self.evidence_dir))
        if not local_file or not local_file.exists():
            raise FileNotFoundError(f"Failed to download cloud file: {remote_file_path}")

        sha256, sha512, file_size = self.fre902.hash_file(local_file)

        is_tampered = False
        notes = "Ingested from cloud storage with FRE 902 dual-hash certification."
        if expected_sha256 and sha256.lower() != expected_sha256.lower():
            is_tampered = True
            notes = f"SPOLIATION ALERT: Hash mismatch! Expected {expected_sha256}, got {sha256}"

        evidence_item = self.fre902.create_evidence_item(
            item_id=f"EX-CLOUD-{local_file.name}",
            description=f"Cloud ESI: {local_file.name} from {remote_file_path}",
            file_path=local_file,
            evidence_type=EvidenceType.ELECTRONIC_RECORD,
            declarant_actor="APEX Cloud Evidence Ingester",
            metadata={"provider": provider.value, "remote_path": remote_file_path, "case_id": case_id},
        )

        manifest = self.fre902.generate_manifest(
            case_identifier=case_id,
            declarant_name="APEX Sovereign Cloud Ingester",
            declarant_title="Electronic Evidence Custodian",
            exhibits=[evidence_item],
        )

        ledger = ChainOfCustodyLedger(item=evidence_item)
        ledger.record_transfer(
            from_actor=f"Cloud Storage ({provider.name} - {remote_name})",
            to_actor="APEX Cloud Evidence Ingester",
            reason=f"Forensic ESI Ingestion for {case_id}",
            current_sha256=sha256,
        )

        return IngestedEvidenceItem(
            evidence_id=manifest.manifest_id,
            original_remote_path=remote_file_path,
            local_path=str(local_file),
            file_name=local_file.name,
            file_size_bytes=file_size,
            sha256_hash=sha256,
            sha512_hash=sha512,
            provider=provider,
            manifest=manifest,
            evidence_item=evidence_item,
            ledger=ledger,
            is_tampered_or_spoliated=is_tampered,
            notes=notes,
        )

    def ingest_directory(
        self,
        remote_dir_path: str,
        case_id: Optional[str] = None,
        recursive: bool = False,
    ) -> CloudIngestionResult:
        case_id = case_id or os.environ.get("APEX_DEFAULT_CASE_ID", "CASE-DEFAULT-0000000")
        files = self.cloud_mgr.list_files(remote_dir_path, recursive=recursive)
        result = CloudIngestionResult(total_requested=len(files), total_ingested=0, total_bytes=0)

        remote_prefix = remote_dir_path.rstrip("/")
        for f in files:
            if f.get("IsDir", False):
                continue

            rel_path = f.get("Path", f.get("Name", ""))
            # rclone Path may already include the remote prefix — don't double it.
            if rel_path == remote_prefix or rel_path.startswith(remote_prefix + "/"):
                full_remote = rel_path
            else:
                full_remote = f"{remote_prefix}/{rel_path}"

            try:
                item = self.ingest_file(full_remote, case_id=case_id)
                result.items.append(item)
                result.total_ingested += 1
                result.total_bytes += item.file_size_bytes
            except Exception as e:
                result.errors.append(f"{full_remote}: {e!s}")

        result.ledger_entries_recorded = sum(
            len(item.evidence_item.custody_chain) for item in result.items
        )
        return result
