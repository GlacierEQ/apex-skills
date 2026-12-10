from __future__ import annotations

import datetime as dt
from typing import Any

from apex_cloud.exceptions import ParityMismatchError
from apex_cloud.providers.base import BaseCloudProvider


class ParityResult:
    def __init__(self, path: str, matched: bool, hashes: dict[str, dict[str, str]], sizes: dict[str, int]) -> None:
        self.path = path
        self.matched = matched
        self.hashes = hashes
        self.sizes = sizes
        self.timestamp = dt.datetime.now(dt.timezone.utc).isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "matched": self.matched,
            "hashes": self.hashes,
            "sizes": self.sizes,
            "timestamp": self.timestamp,
        }

class CryptographicParityVerifier:
    def __init__(self, providers: list[BaseCloudProvider]) -> None:
        self._providers = {p.name: p for p in providers}

    def verify_file(self, path: str, provider_names: list[str] | None = None, raise_on_mismatch: bool = False) -> ParityResult:
        targets = [self._providers[name] for name in (provider_names or list(self._providers.keys())) if name in self._providers]
        if not targets:
            raise ValueError("No matching providers found for parity verification.")

        hashes: dict[str, dict[str, str]] = {}
        sizes: dict[str, int] = {}
        for p in targets:
            sha256_val = p.hash_file(path, "sha256")
            sha512_val = p.hash_file(path, "sha512")
            st = p.stat(path)
            hashes[p.name] = {"sha256": sha256_val, "sha512": sha512_val}
            sizes[p.name] = st.get("size", 0)

        first_sha256 = next(iter(hashes.values()))["sha256"]
        first_sha512 = next(iter(hashes.values()))["sha512"]
        first_size = next(iter(sizes.values()))

        matched = True
        for name, h in hashes.items():
            if h["sha256"] != first_sha256 or h["sha512"] != first_sha512:
                matched = False
                break
        for name, sz in sizes.items():
            if sz != first_size:
                matched = False
                break

        res = ParityResult(path=path, matched=matched, hashes=hashes, sizes=sizes)
        if not matched and raise_on_mismatch:
            raise ParityMismatchError(f"Parity mismatch detected for '{path}': {hashes}")
        return res

    def verify_transfer(
        self,
        source_provider: BaseCloudProvider,
        source_path: str,
        target_provider: BaseCloudProvider,
        target_path: str,
        raise_on_mismatch: bool = False,
    ) -> ParityResult:
        src_sha256 = source_provider.hash_file(source_path, "sha256")
        src_sha512 = source_provider.hash_file(source_path, "sha512")
        src_st = source_provider.stat(source_path)

        tgt_sha256 = target_provider.hash_file(target_path, "sha256")
        tgt_sha512 = target_provider.hash_file(target_path, "sha512")
        tgt_st = target_provider.stat(target_path)

        hashes = {
            source_provider.name: {"sha256": src_sha256, "sha512": src_sha512},
            target_provider.name: {"sha256": tgt_sha256, "sha512": tgt_sha512},
        }
        sizes = {
            source_provider.name: src_st.get("size", 0),
            target_provider.name: tgt_st.get("size", 0),
        }

        matched = (src_sha256 == tgt_sha256 and src_sha512 == tgt_sha512 and sizes[source_provider.name] == sizes[target_provider.name])
        res = ParityResult(path=f"{source_path}->{target_path}", matched=matched, hashes=hashes, sizes=sizes)
        if not matched and raise_on_mismatch:
            raise ParityMismatchError(f"Transfer parity mismatch between {source_path} and {target_path}")
        return res
