from __future__ import annotations

import datetime as dt
import hashlib
from typing import Any


class EvidenceHasher:
    @staticmethod
    def hash_bytes(data: bytes) -> dict[str, Any]:
        sha256_hash = hashlib.sha256(data).hexdigest()
        sha512_hash = hashlib.sha512(data).hexdigest()
        return {
            "sha256": sha256_hash,
            "sha512": sha512_hash,
            "byte_size": len(data),
            "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        }

    @staticmethod
    def build_manifest(
        item_id: str,
        data: bytes,
        title: str,
        custodian: str,
        source_uri: str,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        hashes = EvidenceHasher.hash_bytes(data)
        return {
            "manifest_version": "1.0",
            "rule": "FRE 902(13)/(14)",
            "item_id": item_id,
            "title": title,
            "custodian": custodian,
            "source_uri": source_uri,
            "sha256": hashes["sha256"],
            "sha512": hashes["sha512"],
            "byte_size": hashes["byte_size"],
            "timestamp": hashes["timestamp"],
            "tags": tags or [],
        }
