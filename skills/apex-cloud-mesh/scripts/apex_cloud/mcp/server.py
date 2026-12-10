from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from apex_cloud.evidence.store import CloudEvidenceStore
from apex_cloud.mesh.federation import CloudMeshFederation
from apex_cloud.providers.base import BaseCloudProvider
from apex_cloud.providers.local import LocalProvider
from apex_cloud.providers.rclone import DropboxProvider, GoogleDriveProvider, OneDriveProvider, RcloneProvider


class CloudMCPServer:
    def __init__(self) -> None:
        self.gdrive = GoogleDriveProvider()
        self.onedrive = OneDriveProvider()
        self.dropbox = DropboxProvider()
        self.mesh = CloudMeshFederation([self.gdrive, self.onedrive, self.dropbox])

    def get_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "cloud_status",
                "description": "Check health of multi-cloud storage mesh and list configured remotes (Google Drive, OneDrive, Dropbox).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "cloud_list",
                "description": "List files and directories on any cloud drive (e.g. 'gdrive:Folder' or 'onedrive:Documents').",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "remote_path": {"type": "string", "description": "Remote path (e.g. 'gdrive:', 'onedrive:Docs', 'dropbox:Data')."},
                        "recursive": {"type": "boolean", "description": "Whether to list recursively."},
                    },
                    "required": ["remote_path"],
                },
            },
            {
                "name": "cloud_read",
                "description": "Read text content of a file directly from Google Drive, OneDrive, or Dropbox without saving locally.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "remote_file_path": {"type": "string", "description": "Path to file on remote (e.g. 'gdrive:notes.txt')."},
                        "max_bytes": {"type": "integer", "description": "Optional max bytes to read."},
                    },
                    "required": ["remote_file_path"],
                },
            },
            {
                "name": "cloud_write",
                "description": "Write text content directly to a file on Google Drive, OneDrive, or Dropbox.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "remote_file_path": {"type": "string", "description": "Path to write on remote (e.g. 'onedrive:report.md')."},
                        "content": {"type": "string", "description": "Text content to write."},
                    },
                    "required": ["remote_file_path", "content"],
                },
            },
            {
                "name": "cloud_stat",
                "description": "Get metadata (size, mod time, MIME type) for a file or directory on any cloud drive.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "remote_path": {"type": "string", "description": "Remote path to inspect."},
                    },
                    "required": ["remote_path"],
                },
            },
            {
                "name": "cloud_search",
                "description": "Search for files and directories on any cloud drive matching a query string.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "remote_path": {"type": "string", "description": "Remote path to search within."},
                        "query": {"type": "string", "description": "Substring to search for in file/folder names."},
                    },
                    "required": ["remote_path", "query"],
                },
            },
            {
                "name": "cloud_mkdir",
                "description": "Create a new directory on Google Drive, OneDrive, or Dropbox.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "remote_dir_path": {"type": "string", "description": "Remote directory to create."},
                    },
                    "required": ["remote_dir_path"],
                },
            },
            {
                "name": "cloud_delete",
                "description": "Delete a file or directory on Google Drive, OneDrive, or Dropbox.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "remote_path": {"type": "string", "description": "Remote file or directory to delete."},
                        "is_dir": {"type": "boolean", "description": "True if deleting a directory."},
                    },
                    "required": ["remote_path"],
                },
            },
            {
                "name": "cloud_copy",
                "description": "Inter-cloud copy: copy files or directories between Google Drive, OneDrive, Dropbox, or local paths.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "description": "Source path (e.g. 'gdrive:report.pdf')."},
                        "destination": {"type": "string", "description": "Destination path (e.g. 'onedrive:backup.pdf')."},
                    },
                    "required": ["source", "destination"],
                },
            },
            {
                "name": "cloud_move",
                "description": "Inter-cloud move: move/rename files or directories across different cloud remotes or within a remote.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "description": "Source path."},
                        "destination": {"type": "string", "description": "Destination path."},
                    },
                    "required": ["source", "destination"],
                },
            },
            {
                "name": "cloud_sync",
                "description": "Inter-cloud synchronization: synchronize folders between Google Drive, OneDrive, Dropbox, or local paths.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "description": "Source directory path."},
                        "destination": {"type": "string", "description": "Destination directory path."},
                        "dry_run": {"type": "boolean", "description": "Whether to perform a dry run."},
                    },
                    "required": ["source", "destination"],
                },
            },
            {
                "name": "cloud_compare",
                "description": "Inter-cloud check: compare files between two cloud drives to verify identical matching.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "description": "First remote path to compare."},
                        "destination": {"type": "string", "description": "Second remote path to compare."},
                    },
                    "required": ["source", "destination"],
                },
            },
            {
                "name": "cloud_ingest_evidence",
                "description": "Forensic ESI intake: ingest a cloud file into FRE 902 certified evidence custody with SHA-256 + SHA-512 hashes.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "remote_file_path": {"type": "string", "description": "Cloud file path (e.g. 'gdrive:video.mp4')."},
                        "case_id": {"type": "string", "description": "Case identifier (default: $APEX_DEFAULT_CASE_ID or CASE-DEFAULT-0000000)."},
                        "expected_sha256": {"type": "string", "description": "Optional expected hash to detect spoliation."},
                    },
                    "required": ["remote_file_path"],
                },
            },
            {
                "name": "cloud_mesh_overview",
                "description": "True interconnected mesh overview: query connectivity matrix, quotas, and active routes across all cloud providers.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "cloud_mesh_search",
                "description": "Federated global search across Google Drive, OneDrive, and Dropbox simultaneously in a single query.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Filename or path substring to search for across all clouds."},
                        "remotes": {"type": "array", "items": {"type": "string"}, "description": "Optional list of remotes to search."},
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "cloud_mesh_mirror",
                "description": "Tri-cloud fanout replication: mirror a file or folder from one source to multiple destination cloud drives simultaneously.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "description": "Source path (e.g. 'gdrive:file.pdf' or local path)."},
                        "targets": {"type": "array", "items": {"type": "string"}, "description": "List of destination paths across clouds."},
                    },
                    "required": ["source", "targets"],
                },
            },
            {
                "name": "cloud_mesh_parity",
                "description": "Cryptographic multi-cloud parity check: verify that a file or folder is 100% identical across all cloud providers.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "description": "Baseline source path."},
                        "targets": {"type": "array", "items": {"type": "string"}, "description": "List of target paths to verify parity against."},
                    },
                    "required": ["source", "targets"],
                },
            },
        ]

    def _resolve_endpoint(self, target: str) -> tuple[BaseCloudProvider, str]:
        if ":" in target and not target.startswith("/"):
            prefix, path = target.split(":", 1)
            lower = prefix.lower()
            if lower in ("gdrive", "google"):
                return self.gdrive, path
            if lower in ("onedrive", "one"):
                return self.onedrive, path
            if lower in ("dropbox", "drop"):
                return self.dropbox, path
            return RcloneProvider(remote_name=prefix), path
        p = Path(target)
        return LocalProvider(base_dir=p.parent if p.parent != Path("") else Path(".")), p.name

    def _run_rclone_cmd(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        rclone_bin = shutil.which("rclone") or "/usr/bin/rclone"
        return subprocess.run([rclone_bin] + args, capture_output=True, text=True)

    def dispatch_tool(self, name: str, args: dict[str, Any]) -> str:
        try:
            from legal_sdk.cloud.ingester import CloudEvidenceIngester
            from legal_sdk.cloud.manager import CloudStorageManager
            from legal_sdk.cloud.mesh import CloudMeshFederation as LegalMesh
            mgr = CloudStorageManager()
            ingester = CloudEvidenceIngester()
            fed = LegalMesh(cloud_manager=mgr)
        except Exception:
            mgr = None
            ingester = None
            fed = None

        if name == "cloud_status":
            if mgr:
                return json.dumps(mgr.check_health(), indent=2)
            res = self._run_rclone_cmd(["listremotes"])
            remotes = [line.rstrip(":").strip() for line in res.stdout.splitlines() if line.strip()]
            return json.dumps({
                "rclone_available": res.returncode == 0,
                "configured_remotes": remotes,
                "inter_cloud_movement_ready": len(remotes) >= 1,
            }, indent=2)

        if name == "cloud_list":
            if mgr:
                items = mgr.list_files(args.get("remote_path"), recursive=args.get("recursive", False))
                return json.dumps(items, indent=2)
            p, path = self._resolve_endpoint(args.get("remote_path", ""))
            return json.dumps(p.list_files(path, recursive=args.get("recursive", False)), indent=2)

        if name == "cloud_read":
            if mgr:
                return mgr.read_file(args.get("remote_file_path"), max_bytes=args.get("max_bytes"))
            p, path = self._resolve_endpoint(args.get("remote_file_path", ""))
            content = p.read_text(path)
            max_b = args.get("max_bytes")
            return content[:max_b] if max_b else content

        if name == "cloud_write":
            if mgr:
                ok = mgr.write_file(args.get("remote_file_path"), args.get("content", ""))
                return f"Written to {args.get('remote_file_path')}: success={ok}"
            p, path = self._resolve_endpoint(args.get("remote_file_path", ""))
            res = p.write_text(path, args.get("content", ""))
            return json.dumps(res, indent=2)

        if name == "cloud_stat":
            if mgr:
                return json.dumps(mgr.stat_file(args.get("remote_path")), indent=2)
            p, path = self._resolve_endpoint(args.get("remote_path", ""))
            return json.dumps(p.stat(path), indent=2)

        if name == "cloud_search":
            if mgr:
                return json.dumps(mgr.search_files(args.get("remote_path"), args.get("query", "")), indent=2)
            p, path = self._resolve_endpoint(args.get("remote_path", ""))
            q = (args.get("query") or "").lower()
            items = p.list_files(path, recursive=True)
            return json.dumps([it for it in items if q in it.get("name", "").lower()], indent=2)

        if name == "cloud_mkdir":
            if mgr:
                ok = mgr.mkdir(args.get("remote_dir_path"))
                return f"Created directory {args.get('remote_dir_path')}: success={ok}"
            p, path = self._resolve_endpoint(args.get("remote_dir_path", ""))
            return json.dumps({"created": p.mkdir(path), "path": args.get("remote_dir_path")}, indent=2)

        if name == "cloud_delete":
            if mgr:
                ok = mgr.delete_dir(args.get("remote_path")) if args.get("is_dir") else mgr.delete_file(args.get("remote_path"))
                return f"Deleted {args.get('remote_path')}: success={ok}"
            p, path = self._resolve_endpoint(args.get("remote_path", ""))
            return json.dumps({"deleted": p.delete(path), "path": args.get("remote_path")}, indent=2)

        if name == "cloud_copy":
            src_str, dst_str = args["source"], args["destination"]
            if mgr:
                ok = mgr.copy(src_str, dst_str)
                return f"Copied {src_str} -> {dst_str}: success={ok}"
            src_p, src_path = self._resolve_endpoint(src_str)
            dst_p, dst_path = self._resolve_endpoint(dst_str)
            data = src_p.read_bytes(src_path)
            res = dst_p.write_bytes(dst_path, data)
            return json.dumps(res, indent=2)

        if name == "cloud_move":
            src_str, dst_str = args["source"], args["destination"]
            if mgr:
                ok = mgr.move(src_str, dst_str)
                return f"Moved {src_str} -> {dst_str}: success={ok}"
            src_p, src_path = self._resolve_endpoint(src_str)
            dst_p, dst_path = self._resolve_endpoint(dst_str)
            data = src_p.read_bytes(src_path)
            res = dst_p.write_bytes(dst_path, data)
            src_p.delete(src_path)
            res["source_deleted"] = True
            return json.dumps(res, indent=2)

        if name == "cloud_sync":
            src_str, dst_str = args["source"], args["destination"]
            dry_run = bool(args.get("dry_run", False))
            if mgr:
                res = mgr.sync(src_str, dst_str, dry_run=dry_run)
                return json.dumps(res, indent=2)
            cmd = ["sync", src_str, dst_str]
            if dry_run:
                cmd.append("--dry-run")
            proc = self._run_rclone_cmd(cmd)
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())
            return json.dumps({"synced": True, "source": src_str, "destination": dst_str, "dry_run": dry_run}, indent=2)

        if name == "cloud_compare":
            src_str, dst_str = args["source"], args["destination"]
            if mgr:
                return json.dumps(mgr.compare(src_str, dst_str), indent=2)
            src_p, src_path = self._resolve_endpoint(src_str)
            dst_p, dst_path = self._resolve_endpoint(dst_str)
            src_sha = src_p.hash_file(src_path, "sha256")
            dst_sha = dst_p.hash_file(dst_path, "sha256")
            return json.dumps({
                "source": src_str,
                "destination": dst_str,
                "source_sha256": src_sha,
                "destination_sha256": dst_sha,
                "match": src_sha == dst_sha,
            }, indent=2)

        if name == "cloud_ingest_evidence":
            target = args["remote_file_path"]
            if ingester:
                item = ingester.ingest_file(
                    target,
                    case_id=args.get("case_id") or os.environ.get("APEX_DEFAULT_CASE_ID", "CASE-DEFAULT-0000000"),
                    expected_sha256=args.get("expected_sha256"),
                )
                return json.dumps({
                    "evidence_id": item.evidence_id,
                    "sha256": item.sha256_hash,
                    "sha512": item.sha512_hash,
                    "local_path": item.local_path,
                    "size": item.file_size_bytes,
                    "is_tampered": item.is_tampered_or_spoliated,
                }, indent=2)
            p, path = self._resolve_endpoint(target)
            raw = p.read_bytes(path)
            sha256 = hashlib.sha256(raw).hexdigest()
            expected = args.get("expected_sha256")
            store = CloudEvidenceStore(p)
            res = store.ingest(
                item_id=args.get("case_id") or os.environ.get("APEX_DEFAULT_CASE_ID", "CASE-DEFAULT-0000000"),
                data=raw,
                filename=Path(path).name,
                title=Path(path).name,
                custodian="cloud_ingest_evidence",
                source_uri=target,
            )
            res["is_tampered"] = bool(expected and expected.lower() != sha256)
            return json.dumps(res, indent=2)

        if name == "cloud_mesh_overview":
            if fed:
                return json.dumps(fed.get_mesh_overview(), indent=2)
            return json.dumps({
                "providers": list(self.mesh.providers.keys()),
                "rclone_status": self.dispatch_tool("cloud_status", {}),
            }, indent=2)

        if name == "cloud_mesh_search":
            if fed:
                matches = fed.global_search(args.get("query"), remotes=args.get("remotes"))
                return json.dumps([
                    {
                        "remote": m.remote_name,
                        "provider": m.provider.value,
                        "path": m.path,
                        "name": m.name,
                        "size": m.size,
                        "is_dir": m.is_dir,
                        "modified": m.mod_time,
                    }
                    for m in matches
                ], indent=2)
            matches = self.mesh.search(f"*{args.get('query', '')}*")
            return json.dumps(matches, indent=2)

        if name == "cloud_mesh_mirror":
            if fed:
                mres = fed.mirror(args.get("source"), args.get("targets", []))
                return json.dumps({
                    "source": mres.source,
                    "all_replicated": mres.all_replicated,
                    "successful_targets": mres.successful_targets,
                    "total_targets": mres.total_targets,
                    "target_results": mres.target_results,
                    "errors": mres.errors,
                }, indent=2)
            src_str = args["source"]
            targets = args.get("targets", [])
            if not targets:
                raise ValueError("targets must be non-empty")
            src_p, src_path = self._resolve_endpoint(src_str)
            raw = src_p.read_bytes(src_path)
            results: dict[str, Any] = {}
            errors: list[str] = []
            for t in targets:
                try:
                    tp, tpath = self._resolve_endpoint(t)
                    results[t] = tp.write_bytes(tpath, raw)
                except Exception as exc:
                    errors.append(f"{t}: {exc}")
            return json.dumps({
                "source": src_str,
                "all_replicated": len(errors) == 0,
                "successful_targets": len(results),
                "total_targets": len(targets),
                "target_results": results,
                "errors": errors,
            }, indent=2)

        if name == "cloud_mesh_parity":
            if fed:
                prep = fed.verify_mesh_parity(args.get("source"), args.get("targets", []))
                return json.dumps({
                    "source": prep.source,
                    "is_mesh_in_parity": prep.is_mesh_in_parity,
                    "parity_by_target": prep.parity_by_target,
                }, indent=2)
            src_str = args["source"]
            targets = args.get("targets", [])
            if not targets:
                raise ValueError("targets must be non-empty")
            src_p, src_path = self._resolve_endpoint(src_str)
            base_hash = src_p.hash_file(src_path, "sha256")
            parity_by_target: dict[str, Any] = {}
            all_match = True
            for t in targets:
                tp, tpath = self._resolve_endpoint(t)
                th = tp.hash_file(tpath, "sha256")
                matched = th == base_hash
                if not matched:
                    all_match = False
                parity_by_target[t] = {"matched": matched, "sha256": th}
            return json.dumps({
                "source": src_str,
                "source_sha256": base_hash,
                "is_mesh_in_parity": all_match,
                "parity_by_target": parity_by_target,
            }, indent=2)

        raise ValueError(f"Unknown tool: {name}")

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        msg_id = req.get("id")
        method = req.get("method")
        params = req.get("params", {})

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "apex-cloud-mesh", "version": "2.0.0"},
                    "capabilities": {"tools": {}},
                },
            }

        if method == "notifications/initialized":
            return None

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"tools": self.get_tools()},
            }

        if method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})
            try:
                res_text = self.dispatch_tool(tool_name, tool_args)
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [{"type": "text", "text": res_text}],
                        "isError": False,
                    },
                }
            except Exception as e:
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [{"type": "text", "text": f"Error in {tool_name}: {str(e)}"}],
                        "isError": True,
                    },
                }

        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def run_stdio(self) -> None:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
                resp = self.handle_request(req)
                if resp is not None:
                    sys.stdout.write(json.dumps(resp) + "\n")
                    sys.stdout.flush()
            except Exception as e:
                err = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {str(e)}"},
                }
                sys.stdout.write(json.dumps(err) + "\n")
                sys.stdout.flush()
