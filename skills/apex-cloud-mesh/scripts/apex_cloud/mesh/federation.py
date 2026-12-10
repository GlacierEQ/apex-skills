from __future__ import annotations

import fnmatch
from typing import Any

from apex_cloud.exceptions import ProviderNotFoundError
from apex_cloud.mesh.mirror import TriCloudMirror
from apex_cloud.mesh.parity import CryptographicParityVerifier, ParityResult
from apex_cloud.providers.base import BaseCloudProvider


class CloudMeshFederation:
    def __init__(self, providers: list[BaseCloudProvider]) -> None:
        self._providers: dict[str, BaseCloudProvider] = {p.name: p for p in providers}
        self._mirror = TriCloudMirror(providers)
        self._verifier = CryptographicParityVerifier(providers)

    @property
    def providers(self) -> dict[str, BaseCloudProvider]:
        return self._providers

    def get_provider(self, name: str) -> BaseCloudProvider:
        if name not in self._providers:
            raise ProviderNotFoundError(f"Provider '{name}' is not registered in mesh.")
        return self._providers[name]

    def register_provider(self, provider: BaseCloudProvider) -> None:
        self._providers[provider.name] = provider
        self._mirror = TriCloudMirror(list(self._providers.values()))
        self._verifier = CryptographicParityVerifier(list(self._providers.values()))

    def search(self, pattern: str, base_path: str = "", recursive: bool = True) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for name, p in self._providers.items():
            try:
                files = p.list_files(base_path, recursive=recursive)
                for f in files:
                    if fnmatch.fnmatch(f.get("name", ""), pattern) or fnmatch.fnmatch(f.get("path", ""), pattern):
                        results.append(f)
            except Exception:
                continue
        return results

    def stat_all(self, path: str) -> dict[str, dict[str, Any]]:
        res: dict[str, dict[str, Any]] = {}
        for name, p in self._providers.items():
            try:
                res[name] = p.stat(path)
            except Exception as e:
                res[name] = {"provider": name, "path": path, "exists": False, "error": str(e)}
        return res

    def list_all(self, path: str = "", recursive: bool = False) -> dict[str, list[dict[str, Any]]]:
        res: dict[str, list[dict[str, Any]]] = {}
        for name, p in self._providers.items():
            try:
                res[name] = p.list_files(path, recursive=recursive)
            except Exception:
                res[name] = []
        return res

    def copy_inter_cloud(
        self,
        source_provider: str,
        source_path: str,
        target_provider: str,
        target_path: str,
        verify_parity: bool = True,
    ) -> dict[str, Any]:
        src = self.get_provider(source_provider)
        tgt = self.get_provider(target_provider)

        data = src.read_bytes(source_path)
        tgt.write_bytes(target_path, data)

        parity_res: ParityResult | None = None
        if verify_parity:
            parity_res = self._verifier.verify_transfer(
                source_provider=src,
                source_path=source_path,
                target_provider=tgt,
                target_path=target_path,
                raise_on_mismatch=False,
            )

        return {
            "source_provider": source_provider,
            "source_path": source_path,
            "target_provider": target_provider,
            "target_path": target_path,
            "bytes_transferred": len(data),
            "status": "SUCCESS",
            "parity": parity_res.to_dict() if parity_res else None,
        }

    def move_inter_cloud(
        self,
        source_provider: str,
        source_path: str,
        target_provider: str,
        target_path: str,
        verify_parity: bool = True,
    ) -> dict[str, Any]:
        res = self.copy_inter_cloud(
            source_provider=source_provider,
            source_path=source_path,
            target_provider=target_provider,
            target_path=target_path,
            verify_parity=verify_parity,
        )
        src = self.get_provider(source_provider)
        src.delete(source_path)
        res["source_deleted"] = True
        return res

    def mirror(
        self,
        source_provider: str,
        source_path: str,
        target_path: str | None = None,
        target_providers: list[str] | None = None,
        verify_parity: bool = True,
    ) -> dict[str, Any]:
        if target_providers:
            return self._mirror.mirror_bytes(
                source_provider_name=source_provider,
                source_path=source_path,
                target_provider_names=target_providers,
                target_path=target_path,
                verify_parity=verify_parity,
            )
        return self._mirror.mirror_all(
            source_provider_name=source_provider,
            source_path=source_path,
            target_path=target_path,
            verify_parity=verify_parity,
        )

    def check_parity(self, path: str, provider_names: list[str] | None = None) -> ParityResult:
        return self._verifier.verify_file(path=path, provider_names=provider_names)
