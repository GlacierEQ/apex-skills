from __future__ import annotations

import datetime as dt
from typing import Any

from apex_cloud.mesh.parity import CryptographicParityVerifier, ParityResult
from apex_cloud.providers.base import BaseCloudProvider


class TriCloudMirror:
    def __init__(self, providers: list[BaseCloudProvider]) -> None:
        self.providers = {p.name: p for p in providers}

    def mirror_bytes(
        self,
        source_provider_name: str,
        source_path: str,
        target_provider_names: list[str],
        target_path: str | None = None,
        verify_parity: bool = True,
    ) -> dict[str, Any]:
        dest_path = target_path or source_path
        src = self.providers.get(source_provider_name)
        if not src:
            raise ValueError(f"Source provider not found: {source_provider_name}")

        data = src.read_bytes(source_path)
        write_results: dict[str, Any] = {}
        target_instances: list[BaseCloudProvider] = [src]

        for tgt_name in target_provider_names:
            tgt = self.providers.get(tgt_name)
            if not tgt:
                raise ValueError(f"Target provider not found: {tgt_name}")
            res = tgt.write_bytes(dest_path, data)
            write_results[tgt_name] = res
            target_instances.append(tgt)

        parity_result: ParityResult | None = None
        if verify_parity:
            verifier = CryptographicParityVerifier(target_instances)
            parity_result = verifier.verify_file(
                dest_path,
                provider_names=[src.name] + target_provider_names,
                raise_on_mismatch=False,
            )

        return {
            "source_provider": source_provider_name,
            "source_path": source_path,
            "target_path": dest_path,
            "bytes_transferred": len(data),
            "targets": write_results,
            "parity": parity_result.to_dict() if parity_result else None,
            "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        }

    def mirror_all(
        self,
        source_provider_name: str,
        source_path: str,
        target_path: str | None = None,
        verify_parity: bool = True,
    ) -> dict[str, Any]:
        other_names = [name for name in self.providers.keys() if name != source_provider_name]
        return self.mirror_bytes(
            source_provider_name=source_provider_name,
            source_path=source_path,
            target_provider_names=other_names,
            target_path=target_path,
            verify_parity=verify_parity,
        )
