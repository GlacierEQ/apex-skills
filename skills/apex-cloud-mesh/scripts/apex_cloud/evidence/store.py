from __future__ import annotations

import json
from typing import Any

from apex_cloud.evidence.hasher import EvidenceHasher
from apex_cloud.exceptions import EvidenceIngestionError
from apex_cloud.providers.base import BaseCloudProvider


class CloudEvidenceStore:
    def __init__(self, provider: BaseCloudProvider, root_prefix: str = "evidence") -> None:
        self.provider = provider
        self.root_prefix = root_prefix.strip("/")

    def _evidence_path(self, item_id: str, filename: str) -> str:
        return f"{self.root_prefix}/{item_id}/{filename}"

    def _manifest_path(self, item_id: str) -> str:
        return f"{self.root_prefix}/{item_id}/manifest.json"

    def ingest(
        self,
        item_id: str,
        data: bytes,
        filename: str,
        title: str,
        custodian: str,
        source_uri: str,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        target_path = self._evidence_path(item_id, filename)
        manifest_path = self._manifest_path(item_id)

        manifest = EvidenceHasher.build_manifest(
            item_id=item_id,
            data=data,
            title=title,
            custodian=custodian,
            source_uri=source_uri,
            tags=tags,
        )

        manifest["cloud_provider"] = self.provider.name
        manifest["cloud_path"] = target_path

        self.provider.write_bytes(target_path, data)
        self.provider.write_text(manifest_path, json.dumps(manifest, indent=2))

        return {
            "status": "INGESTED",
            "item_id": item_id,
            "provider": self.provider.name,
            "evidence_path": target_path,
            "manifest_path": manifest_path,
            "sha256": manifest["sha256"],
            "sha512": manifest["sha512"],
            "byte_size": manifest["byte_size"],
            "timestamp": manifest["timestamp"],
        }

    def verify_integrity(self, item_id: str, filename: str) -> dict[str, Any]:
        manifest_path = self._manifest_path(item_id)
        evidence_path = self._evidence_path(item_id, filename)

        if not self.provider.exists(manifest_path):
            raise EvidenceIngestionError(f"Evidence manifest not found for item: {item_id}")

        manifest_raw = self.provider.read_text(manifest_path)
        manifest = json.loads(manifest_raw)

        data = self.provider.read_bytes(evidence_path)
        hashes = EvidenceHasher.hash_bytes(data)

        matched = (hashes["sha256"] == manifest.get("sha256") and hashes["sha512"] == manifest.get("sha512"))
        return {
            "item_id": item_id,
            "matched": matched,
            "expected_sha256": manifest.get("sha256"),
            "calculated_sha256": hashes["sha256"],
            "expected_sha512": manifest.get("sha512"),
            "calculated_sha512": hashes["sha512"],
            "expected_size": manifest.get("byte_size"),
            "calculated_size": hashes["byte_size"],
        }
