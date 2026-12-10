from __future__ import annotations

import hashlib
import configparser
import json
import shutil
import subprocess
from typing import Any

from apex_cloud.exceptions import CloudExecutionError
from apex_cloud.providers.base import BaseCloudProvider


class RcloneProvider(BaseCloudProvider):
    def __init__(self, remote_name: str, display_name: str | None = None, rclone_bin: str | None = None) -> None:
        self._remote_name = remote_name.rstrip(":")
        self._display_name = display_name or self._remote_name
        self._rclone_bin = rclone_bin or shutil.which("rclone") or "/usr/bin/rclone"

    @property
    def name(self) -> str:
        return self._display_name

    @property
    def display_name(self) -> str:
        return self._display_name

    @property
    def remote_prefix(self) -> str:
        return f"{self._remote_name}:"

    def _qualify(self, path: str) -> str:
        clean = path.strip("/")
        if clean:
            return f"{self.remote_prefix}{clean}"
        return self.remote_prefix

    def _run(self, cmd: list[str], input_bytes: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
        full_cmd = [self._rclone_bin] + cmd
        proc = subprocess.run(
            full_cmd,
            input=input_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", errors="replace").strip()
            raise CloudExecutionError(f"rclone command failed ({proc.returncode}): {' '.join(full_cmd)} - {err}")
        return proc

    def list_files(self, path: str = "", recursive: bool = False) -> list[dict[str, Any]]:
        target = self._qualify(path)
        cmd = ["lsjson", target]
        if recursive:
            cmd.append("-R")
        res = self._run(cmd)
        raw = json.loads(res.stdout.decode("utf-8", errors="replace"))
        results = []
        for item in raw:
            results.append({
                "provider": self.name,
                "path": item.get("Path", ""),
                "name": item.get("Name", ""),
                "size": item.get("Size", 0),
                "is_dir": item.get("IsDir", False),
                "mod_time": item.get("ModTime", ""),
                "mime_type": item.get("MimeType", ""),
            })
        return results

    def read_bytes(self, path: str) -> bytes:
        target = self._qualify(path)
        res = self._run(["cat", target])
        return res.stdout

    def read_text(self, path: str) -> str:
        data = self.read_bytes(path)
        return data.decode("utf-8", errors="replace")

    def write_bytes(self, path: str, data: bytes) -> dict[str, Any]:
        target = self._qualify(path)
        self._run(["rcat", target], input_bytes=data)
        return {
            "provider": self.name,
            "path": path,
            "bytes_written": len(data),
            "status": "SUCCESS",
        }

    def write_text(self, path: str, content: str) -> dict[str, Any]:
        return self.write_bytes(path, content.encode("utf-8"))

    def delete(self, path: str) -> bool:
        target = self._qualify(path)
        self._run(["deletefile", target])
        return True

    def stat(self, path: str) -> dict[str, Any]:
        parent = "/".join(path.strip("/").split("/")[:-1])
        filename = path.strip("/").split("/")[-1]
        items = self.list_files(parent, recursive=False)
        for item in items:
            if item["name"] == filename or item["path"] == path.strip("/"):
                return item
        return {
            "provider": self.name,
            "path": path,
            "exists": False,
        }

    def mkdir(self, path: str) -> bool:
        target = self._qualify(path)
        self._run(["mkdir", target])
        return True

    def exists(self, path: str) -> bool:
        target = self._qualify(path)
        proc = subprocess.run(
            [self._rclone_bin, "stat", target],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return proc.returncode == 0

    def hash_file(self, path: str, algo: str = "sha256") -> str:
        target = self._qualify(path)
        if algo.lower() == "sha256":
            proc = subprocess.run(
                [self._rclone_bin, "hashsum", "sha256", target],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if proc.returncode == 0:
                parts = proc.stdout.decode("utf-8", errors="replace").strip().split()
                if parts:
                    return parts[0]
        data = self.read_bytes(path)
        if algo.lower() == "sha512":
            return hashlib.sha512(data).hexdigest()
        return hashlib.sha256(data).hexdigest()

class GoogleDriveProvider(RcloneProvider):
    def __init__(self, remote_name: str = "gdrive", rclone_bin: str | None = None) -> None:
        # The `name` property returns `remote_name` below so that multiple
        # Google Drive remotes (gdrive, gdrive2, gdrive3) each register as a
        # distinct provider in the federation instead of colliding on the
        # shared display name.
        super().__init__(remote_name=remote_name, display_name="Google Drive", rclone_bin=rclone_bin)

    @property
    def name(self) -> str:
        return self._remote_name

    @property
    def display_name(self) -> str:
        return "Google Drive"


class OneDriveProvider(RcloneProvider):
    def __init__(self, remote_name: str = "onedrive", rclone_bin: str | None = None) -> None:
        super().__init__(remote_name=remote_name, display_name="Microsoft OneDrive", rclone_bin=rclone_bin)

    @property
    def name(self) -> str:
        return self._remote_name

    @property
    def display_name(self) -> str:
        return "Microsoft OneDrive"


class DropboxProvider(RcloneProvider):
    def __init__(self, remote_name: str = "dropbox", rclone_bin: str | None = None) -> None:
        super().__init__(remote_name=remote_name, display_name="Dropbox", rclone_bin=rclone_bin)

    @property
    def name(self) -> str:
        return self._remote_name

    @property
    def display_name(self) -> str:
        return "Dropbox"


class BoxProvider(RcloneProvider):
    """Box cloud provider backed by the rclone box backend."""

    def __init__(self, remote_name: str = "box", rclone_bin: str | None = None) -> None:
        super().__init__(remote_name=remote_name, display_name="Box", rclone_bin=rclone_bin)

    @property
    def name(self) -> str:
        return self._remote_name

    @property
    def display_name(self) -> str:
        return "Box"


def load_all_providers(config_path: str = "~/.config/rclone/rclone.conf") -> list[BaseCloudProvider]:
    """Load every configured cloud remote from the rclone config file.

    Parses the rclone config INI and materializes a provider instance for each
    remote section so the mesh can federate *all* of the operator's Google
    Drives, OneDrive, Dropbox, and Box accounts at once.

    Returns:
        A list of :class:`BaseCloudProvider` instances keyed by rclone remote name.
    """
    import os
    config_path = os.path.expanduser(config_path)
    parser = configparser.ConfigParser()
    parser.read(config_path)

    providers: list[BaseCloudProvider] = []
    for section in parser.sections():
        remote_name = section.strip()
        if not remote_name or remote_name.startswith(("[", " ")):
            continue

        provider_type = parser[section].get("type", "").strip().lower()
        remote_name_clean = remote_name.rstrip(":")

        if provider_type in ("drive", "google drive", "gdrive"):
            providers.append(GoogleDriveProvider(remote_name=remote_name_clean))
        elif provider_type in ("onedrive", "one drive", "ms-graph", "ms{graph"):
            providers.append(OneDriveProvider(remote_name=remote_name_clean))
        elif provider_type in ("dropbox",):
            providers.append(DropboxProvider(remote_name=remote_name_clean))
        elif provider_type in ("box", "box business", "boxbp"):
            providers.append(BoxProvider(remote_name=remote_name_clean))
        else:
            # Unknown backend: fall back to a generic rclone provider so the mesh
            # does not silently drop a configured remote.
            providers.append(RcloneProvider(remote_name=remote_name_clean))

    return providers


