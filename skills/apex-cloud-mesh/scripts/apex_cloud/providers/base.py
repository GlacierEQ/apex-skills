from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseCloudProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def remote_prefix(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def list_files(self, path: str = "", recursive: bool = False) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def read_bytes(self, path: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def read_text(self, path: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def write_bytes(self, path: str, data: bytes) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def write_text(self, path: str, content: str) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def delete(self, path: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def stat(self, path: str) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def mkdir(self, path: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def exists(self, path: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def hash_file(self, path: str, algo: str = "sha256") -> str:
        raise NotImplementedError
