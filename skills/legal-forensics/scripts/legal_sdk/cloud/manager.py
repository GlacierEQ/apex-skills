from __future__ import annotations

import configparser
import hashlib
import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


class CloudProvider(str, Enum):
    GOOGLE_DRIVE = "drive"
    ONEDRIVE = "onedrive"
    DROPBOX = "dropbox"
    GENERIC = "generic"


@dataclass
class CloudRemote:
    name: str
    provider: CloudProvider
    description: str = ""
    configured: bool = False
    details: Dict[str, Any] = field(default_factory=dict)


class CloudStorageManager:
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = Path(config_path or os.environ.get("RCLONE_CONFIG", Path.home() / ".config" / "rclone" / "rclone.conf"))
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.rclone_bin = shutil.which("rclone")

    def _run_rclone(
        self,
        args: List[str],
        timeout_sec: int = 60,
        input_data: Optional[Union[str, bytes]] = None,
    ) -> subprocess.CompletedProcess:
        if not self.rclone_bin:
            raise FileNotFoundError("rclone binary not found in PATH")
        cmd = [self.rclone_bin, "--config", str(self.config_path)] + args
        stdin_bytes = input_data.encode("utf-8") if isinstance(input_data, str) else input_data
        return subprocess.run(
            cmd,
            input=stdin_bytes,
            capture_output=True,
            timeout=timeout_sec,
            check=False,
        )

    def list_remotes(self) -> List[CloudRemote]:
        if not self.rclone_bin or not self.config_path.exists():
            return []

        res = self._run_rclone(["listremotes", "--long"])
        if res.returncode != 0:
            return []

        remotes: List[CloudRemote] = []
        stdout_str = res.stdout.decode("utf-8", errors="replace")
        for line in stdout_str.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.split(":", 1)
            name = parts[0].strip()
            ptype = parts[1].strip() if len(parts) > 1 else "generic"

            provider = CloudProvider.GENERIC
            for p in CloudProvider:
                if p.value == ptype.lower():
                    provider = p
                    break

            remotes.append(
                CloudRemote(
                    name=name,
                    provider=provider,
                    description=f"{provider.name} remote storage",
                    configured=True,
                    details={"type": ptype},
                )
            )
        return remotes

    def get_remote(self, name: str) -> Optional[CloudRemote]:
        target = name.rstrip(":")
        for r in self.list_remotes():
            if r.name == target:
                return r
        return None

    @staticmethod
    def _validate_extra_params(extra_params: Optional[Dict[str, str]]) -> None:
        """Reject rclone config keys that could inject flags/argv."""
        for k in (extra_params or {}):
            if not isinstance(k, str) or not k or k.startswith("-") or any(c.isspace() for c in k):
                raise ValueError(f"invalid rclone extra_params key: {k!r}")

    def configure_remote(
        self,
        name: str,
        provider: CloudProvider,
        token_json: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        service_account_file: Optional[str] = None,
        extra_params: Optional[Dict[str, str]] = None,
    ) -> bool:
        if not self.rclone_bin:
            return False

        self._validate_extra_params(extra_params)

        args = ["config", "create", name.rstrip(":"), provider.value]
        if client_id:
            args.extend(["client_id", client_id])
        if client_secret:
            args.extend(["client_secret", client_secret])
        if token_json:
            args.extend(["token", token_json])
        if service_account_file:
            args.extend(["service_account_file", str(service_account_file)])

        if extra_params:
            for k, v in extra_params.items():
                args.extend([k, str(v)])

        res = self._run_rclone(args)
        if res.returncode == 0 and self.config_path.exists():
            try:
                os.chmod(self.config_path, 0o600)
            except OSError:
                pass
        return res.returncode == 0

    def list_files(
        self,
        remote_path: str,
        recursive: bool = False,
        max_depth: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        args = ["lsjson", remote_path]
        if recursive:
            args.append("-R")
        if max_depth is not None:
            args.extend(["--max-depth", str(max_depth)])

        res = self._run_rclone(args)
        if res.returncode != 0:
            return []

        try:
            return json.loads(res.stdout.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return []

    def read_file(self, remote_file_path: str, max_bytes: Optional[int] = None) -> str:
        args = ["cat", remote_file_path]
        if max_bytes is not None and max_bytes > 0:
            args.extend(["--head", str(max_bytes)])

        res = self._run_rclone(args, timeout_sec=120)
        if res.returncode != 0:
            err_msg = res.stderr.decode("utf-8", errors="replace").strip()
            raise OSError(f"Failed to read {remote_file_path}: {err_msg}")

        return res.stdout.decode("utf-8", errors="replace")

    def read_file_bytes(self, remote_file_path: str, max_bytes: Optional[int] = None) -> bytes:
        """Lossless byte read for binary ESI (read_file corrupts binary)."""
        args = ["cat", remote_file_path]
        if max_bytes is not None and max_bytes > 0:
            args.extend(["--head", str(max_bytes)])
        res = self._run_rclone(args, timeout_sec=120)
        if res.returncode != 0:
            err_msg = res.stderr.decode("utf-8", errors="replace").strip()
            raise OSError(f"Failed to read {remote_file_path}: {err_msg}")
        return res.stdout

    def write_file(self, remote_file_path: str, content: Union[str, bytes]) -> bool:
        args = ["rcat", remote_file_path]
        res = self._run_rclone(args, timeout_sec=300, input_data=content)
        return res.returncode == 0

    def stat_file(self, remote_path: str) -> Dict[str, Any]:
        args = ["stat", remote_path, "--json"]
        res = self._run_rclone(args)
        if res.returncode == 0:
            try:
                return json.loads(res.stdout.decode("utf-8", errors="replace"))
            except json.JSONDecodeError:
                pass

        files = self.list_files(remote_path, recursive=False, max_depth=1)
        if files:
            return files[0]
        return {"error": "Item not found", "exists": False}

    def search_files(self, remote_path: str, query: str) -> List[Dict[str, Any]]:
        all_items = self.list_files(remote_path, recursive=True)
        q = query.lower()
        return [
            item for item in all_items
            if q in item.get("Path", "").lower() or q in item.get("Name", "").lower()
        ]

    def mkdir(self, remote_dir_path: str) -> bool:
        args = ["mkdir", remote_dir_path]
        res = self._run_rclone(args)
        return res.returncode == 0

    def delete_file(self, remote_file_path: str) -> bool:
        args = ["deletefile", remote_file_path]
        res = self._run_rclone(args)
        return res.returncode == 0

    def delete_dir(self, remote_dir_path: str, confirm: bool = False) -> bool:
        """Destructive purge. Requires confirm=True (evidence safeguard)."""
        if not confirm:
            raise ValueError("delete_dir (rclone purge) requires confirm=True")
        args = ["purge", remote_dir_path]
        res = self._run_rclone(args)
        return res.returncode == 0

    def _is_file_to_file(self, source_path: str, destination_path: str) -> bool:
        if destination_path.endswith(("/", ":")):
            return False
        if ":" not in destination_path and Path(destination_path).is_dir():
            return False
        if ":" not in source_path:
            return Path(source_path).is_file()
        st = self.stat_file(source_path)
        if st.get("exists") is not False and "IsDir" in st:
            return not bool(st["IsDir"])
        return bool(Path(source_path.split(":", 1)[1]).suffix and Path(destination_path.split(":", 1)[-1]).suffix)

    def copy(self, source_path: str, destination_path: str) -> bool:
        verb = "copyto" if self._is_file_to_file(source_path, destination_path) else "copy"
        res = self._run_rclone([verb, source_path, destination_path], timeout_sec=1800)
        if res.returncode != 0 and verb == "copy":
            res = self._run_rclone(["copyto", source_path, destination_path], timeout_sec=1800)
        return res.returncode == 0

    def move(self, source_path: str, destination_path: str) -> bool:
        verb = "moveto" if self._is_file_to_file(source_path, destination_path) else "move"
        res = self._run_rclone([verb, source_path, destination_path], timeout_sec=1800)
        if res.returncode != 0 and verb == "move":
            res = self._run_rclone(["moveto", source_path, destination_path], timeout_sec=1800)
        return res.returncode == 0

    def sync(
        self,
        source_path: str,
        destination_path: str,
        dry_run: bool = False,
        bandwidth_limit: Optional[str] = None,
    ) -> Dict[str, Any]:
        args = ["sync", source_path, destination_path, "--stats-one-line"]
        if dry_run:
            args.append("--dry-run")
        if bandwidth_limit:
            args.extend(["--bwlimit", bandwidth_limit])

        res = self._run_rclone(args, timeout_sec=1800)
        stdout_str = res.stdout.decode("utf-8", errors="replace").strip()
        stderr_str = res.stderr.decode("utf-8", errors="replace").strip()
        return {
            "success": res.returncode == 0,
            "stdout": stdout_str,
            "stderr": stderr_str,
            "returncode": res.returncode,
        }

    def _file_sha256(self, path_str: str) -> Optional[str]:
        if ":" not in path_str:
            p = Path(path_str)
            if p.is_file():
                return hashlib.sha256(p.read_bytes()).hexdigest()
            return None
        info = self.get_checksum(path_str, "sha256")
        h = info.get("hash", "")
        return h or None

    def compare(self, source_path: str, destination_path: str) -> Dict[str, Any]:
        if self._is_file_to_file(source_path, destination_path):
            h1 = self._file_sha256(source_path)
            h2 = self._file_sha256(destination_path)
            if h1 and h2:
                same = h1 == h2
                return {
                    "is_identical": same,
                    "matching_count": 1 if same else 0,
                    "differing_count": 0 if same else 1,
                    "missing_in_source_count": 0,
                    "missing_in_dest_count": 0,
                    "matching": [source_path] if same else [],
                    "differing": [] if same else [source_path],
                    "missing_in_source": [],
                    "missing_in_dest": [],
                }
            return {
                "is_identical": False,
                "matching_count": 0,
                "differing_count": 0,
                "missing_in_source_count": 0 if h1 else 1,
                "missing_in_dest_count": 0 if h2 else 1,
                "matching": [],
                "differing": [],
                "missing_in_source": [] if h1 else [source_path],
                "missing_in_dest": [] if h2 else [destination_path],
            }

        args = ["check", source_path, destination_path, "--combined", "-"]
        res = self._run_rclone(args, timeout_sec=600)
        lines = res.stdout.decode("utf-8", errors="replace").strip().splitlines()
        matching = []
        differing = []
        missing_src = []
        missing_dst = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            symbol = line[0]
            path = line[1:].strip()
            if symbol == "=":
                matching.append(path)
            elif symbol == "*":
                differing.append(path)
            elif symbol == "+":
                missing_src.append(path)
            elif symbol == "-":
                missing_dst.append(path)

        return {
            "is_identical": res.returncode == 0 and len(differing) == 0 and len(missing_src) == 0 and len(missing_dst) == 0,
            "returncode": res.returncode,
            "matching_count": len(matching),
            "differing_count": len(differing),
            "missing_in_source_count": len(missing_src),
            "missing_in_dest_count": len(missing_dst),
            "matching": matching,
            "differing": differing,
            "missing_in_source": missing_src,
            "missing_in_dest": missing_dst,
        }

    def get_quota(self, remote_name: str) -> Dict[str, Any]:
        target = remote_name if remote_name.endswith(":") else f"{remote_name}:"
        res = self._run_rclone(["about", target, "--json"])
        if res.returncode != 0:
            err = res.stderr.decode("utf-8", errors="replace").strip()
            return {"error": err or "Failed to query quota"}
        try:
            return json.loads(res.stdout.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return {"raw": res.stdout.decode("utf-8", errors="replace").strip()}

    def get_checksum(self, remote_file_path: str, hash_type: str = "sha256") -> Dict[str, Any]:
        args = ["hashsum", hash_type, remote_file_path]
        res = self._run_rclone(args)
        if res.returncode != 0:
            err = res.stderr.decode("utf-8", errors="replace").strip()
            return {"error": err, "hash": ""}
        out = res.stdout.decode("utf-8", errors="replace").strip()
        parts = out.split(None, 1)
        h = parts[0] if parts else ""
        return {"hash_type": hash_type, "hash": h, "file": remote_file_path}

    def download_file(self, remote_file_path: str, local_destination_dir: str) -> Optional[Path]:
        dest_dir = Path(local_destination_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)

        res = self._run_rclone(["copyto", remote_file_path, str(dest_dir / Path(remote_file_path).name)])
        if res.returncode != 0:
            return None

        dest_file = dest_dir / Path(remote_file_path).name
        return dest_file if dest_file.exists() else None

    def upload_file(self, local_path: str, remote_file_path: str) -> bool:
        src = Path(local_path)
        if not src.exists():
            return False

        res = self._run_rclone(["copyto", str(src), remote_file_path])
        return res.returncode == 0

    def _has_remote_auth(self, cp: configparser.ConfigParser, remote_name: str) -> bool:
        if not cp.has_section(remote_name):
            return False
        token = cp.get(remote_name, "token", fallback="").strip()
        if token and token != "{}":
            return True
        sa_file = cp.get(remote_name, "service_account_file", fallback="").strip()
        if sa_file and Path(sa_file).expanduser().is_file():
            return True
        return False

    def check_health(self, probe_live: bool = False) -> Dict[str, Any]:
        has_bin = bool(self.rclone_bin)
        version_str = ""
        if has_bin:
            res = self._run_rclone(["version"])
            out = res.stdout.decode("utf-8", errors="replace")
            version_str = out.splitlines()[0] if out else "unknown"

        remotes = self.list_remotes()
        providers = {r.provider.value for r in remotes}

        cp = configparser.ConfigParser()
        if self.config_path.exists():
            cp.read(str(self.config_path), encoding="utf-8")

        authenticated_remotes: List[str] = []
        unauthenticated_remotes: List[str] = []
        for r in remotes:
            auth_ok = self._has_remote_auth(cp, r.name)
            if auth_ok and probe_live:
                probe = self._run_rclone(["lsd", f"{r.name}:", "--max-depth", "1"], timeout=10)
                auth_ok = probe.returncode == 0
            if auth_ok:
                authenticated_remotes.append(r.name)
            else:
                unauthenticated_remotes.append(r.name)

        return {
            "rclone_installed": has_bin,
            "rclone_version": version_str,
            "config_exists": self.config_path.exists(),
            "config_path": str(self.config_path),
            "configured_remotes_count": len(remotes),
            "remotes": [r.name for r in remotes],
            "authenticated_remotes": authenticated_remotes,
            "unauthenticated_remotes": unauthenticated_remotes,
            "supports_google_drive": "drive" in providers,
            "supports_onedrive": "onedrive" in providers,
            "supports_dropbox": "dropbox" in providers,
            "inter_cloud_movement_ready": len(authenticated_remotes) >= 1,
        }
