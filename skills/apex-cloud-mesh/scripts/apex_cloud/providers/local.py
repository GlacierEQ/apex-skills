from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Any

from apex_cloud.exceptions import CloudExecutionError
from apex_cloud.providers.base import BaseCloudProvider


class LocalProvider(BaseCloudProvider):
    def __init__(self, base_dir: str | Path, display_name: str = "Local") -> None:
        self._base_dir = Path(base_dir).resolve()
        self._display_name = display_name
        self._base_dir.mkdir(parents=True, exist_ok=True)

    @property
    def name(self) -> str:
        return self._display_name

    @property
    def remote_prefix(self) -> str:
        return f"file://{self._base_dir}/"

    def _resolve(self, path: str) -> Path:
        clean = path.strip("/")
        return (self._base_dir / clean).resolve()

    def list_files(self, path: str = "", recursive: bool = False) -> list[dict[str, Any]]:
        target = self._resolve(path)
        if not target.exists():
            return []
        results = []
        iterator = target.rglob("*") if recursive else target.iterdir()
        for p in iterator:
            rel = str(p.relative_to(self._base_dir))
            stat_res = p.stat()
            results.append({
                "provider": self.name,
                "path": rel,
                "name": p.name,
                "size": stat_res.st_size if not p.is_dir() else 0,
                "is_dir": p.is_dir(),
                "mod_time": str(stat_res.st_mtime),
                "mime_type": "application/octet-stream" if not p.is_dir() else "inode/directory",
            })
        return results

    def read_bytes(self, path: str) -> bytes:
        target = self._resolve(path)
        if not target.exists() or target.is_dir():
            raise CloudExecutionError(f"File not found: {path}")
        return target.read_bytes()

    def read_text(self, path: str) -> str:
        return self.read_bytes(path).decode("utf-8", errors="replace")

    def write_bytes(self, path: str, data: bytes) -> dict[str, Any]:
        target = self._resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return {
            "provider": self.name,
            "path": path,
            "bytes_written": len(data),
            "status": "SUCCESS",
        }

    def write_text(self, path: str, content: str) -> dict[str, Any]:
        return self.write_bytes(path, content.encode("utf-8"))

    def delete(self, path: str) -> bool:
        target = self._resolve(path)
        if not target.exists():
            return False
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return True

    def stat(self, path: str) -> dict[str, Any]:
        target = self._resolve(path)
        if not target.exists():
            return {"provider": self.name, "path": path, "exists": False}
        st = target.stat()
        return {
            "provider": self.name,
            "path": path.strip("/"),
            "name": target.name,
            "size": st.st_size if not target.is_dir() else 0,
            "is_dir": target.is_dir(),
            "mod_time": str(st.st_mtime),
            "mime_type": "application/octet-stream" if not target.is_dir() else "inode/directory",
            "exists": True,
        }

    def mkdir(self, path: str) -> bool:
        target = self._resolve(path)
        target.mkdir(parents=True, exist_ok=True)
        return True

    def exists(self, path: str) -> bool:
        return self._resolve(path).exists()

    def hash_file(self, path: str, algo: str = "sha256") -> str:
        data = self.read_bytes(path)
        if algo.lower() == "sha512":
            return hashlib.sha512(data).hexdigest()
        return hashlib.sha256(data).hexdigest()
