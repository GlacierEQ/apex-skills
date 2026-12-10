from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from legal_sdk.cloud.manager import CloudProvider, CloudRemote, CloudStorageManager


@dataclass
class MeshSearchResult:
    remote_name: str
    provider: CloudProvider
    path: str
    name: str
    size: int
    is_dir: bool
    mod_time: str
    mime_type: str = ""


@dataclass
class MeshMirrorResult:
    source: str
    total_targets: int
    successful_targets: int
    target_results: Dict[str, bool] = field(default_factory=dict)
    errors: Dict[str, str] = field(default_factory=dict)
    all_replicated: bool = False


@dataclass
class MeshParityReport:
    source: str
    targets: List[str]
    is_mesh_in_parity: bool
    parity_by_target: Dict[str, bool] = field(default_factory=dict)
    details: Dict[str, Any] = field(default_factory=dict)


class CloudMeshFederation:
    def __init__(self, cloud_manager: Optional[CloudStorageManager] = None):
        self.mgr = cloud_manager or CloudStorageManager()

    def get_mesh_overview(self) -> Dict[str, Any]:
        remotes = self.mgr.list_remotes()
        remote_names = [r.name for r in remotes]
        providers_present = {r.provider.value for r in remotes}

        quotas: Dict[str, Any] = {}
        for r in remotes:
            quotas[r.name] = self.mgr.get_quota(r.name)

        interconnect_routes = []
        for i, src in enumerate(remote_names):
            for dst in remote_names[i + 1:]:
                interconnect_routes.append(f"{src} <--> {dst}")

        return {
            "mesh_active": len(remotes) >= 1,
            "total_remotes": len(remotes),
            "remote_names": remote_names,
            "supported_clouds": {
                "google_drive": "drive" in providers_present,
                "onedrive": "onedrive" in providers_present,
                "dropbox": "dropbox" in providers_present,
            },
            "quotas": quotas,
            "direct_interconnect_routes": interconnect_routes,
            "features": [
                "Federated global multi-cloud search",
                "Tri-cloud fanout replication / mirroring",
                "Cryptographic cross-cloud parity verification",
                "Direct cloud-to-cloud zero-disk transfer",
                "Unified estate ESI evidence intake",
            ],
        }

    def global_search(
        self,
        query: str,
        remotes: Optional[List[str]] = None,
        max_workers: int = 4,
    ) -> List[MeshSearchResult]:
        active_remotes = self.mgr.list_remotes()
        if remotes:
            target_remotes = [r for r in active_remotes if r.name in remotes]
        else:
            target_remotes = active_remotes

        if not target_remotes:
            return []

        results: List[MeshSearchResult] = []

        def _search_remote(remote: CloudRemote) -> List[MeshSearchResult]:
            remote_prefix = f"{remote.name}:"
            found = self.mgr.search_files(remote_prefix, query)
            out = []
            for item in found:
                out.append(
                    MeshSearchResult(
                        remote_name=remote.name,
                        provider=remote.provider,
                        path=item.get("Path", item.get("Name", "")),
                        name=item.get("Name", Path(item.get("Path", "")).name),
                        size=item.get("Size", 0),
                        is_dir=bool(item.get("IsDir", False)),
                        mod_time=item.get("ModTime", ""),
                        mime_type=item.get("MimeType", ""),
                    )
                )
            return out

        with ThreadPoolExecutor(max_workers=min(max_workers, len(target_remotes))) as executor:
            futures = [executor.submit(_search_remote, r) for r in target_remotes]
            for fut in as_completed(futures):
                try:
                    results.extend(fut.result())
                except Exception:
                    pass

        return sorted(results, key=lambda x: (x.name.lower(), x.remote_name))

    def mirror(
        self,
        source_path: str,
        target_remotes: List[str],
        dry_run: bool = False,
        bandwidth_limit: Optional[str] = None,
    ) -> MeshMirrorResult:
        res = MeshMirrorResult(
            source=source_path,
            total_targets=len(target_remotes),
            successful_targets=0,
            target_results={},
            errors={},
            all_replicated=False,
        )

        for target in target_remotes:
            try:
                ok = self.mgr.copy(source_path, target)
                res.target_results[target] = ok
                if ok:
                    res.successful_targets += 1
                else:
                    res.errors[target] = "Copy operation returned non-zero exit code"
            except Exception as e:
                res.target_results[target] = False
                res.errors[target] = str(e)

        res.all_replicated = (res.successful_targets == res.total_targets and res.total_targets > 0)
        return res

    def verify_mesh_parity(
        self,
        source_path: str,
        target_paths: List[str],
    ) -> MeshParityReport:
        report = MeshParityReport(
            source=source_path,
            targets=target_paths,
            is_mesh_in_parity=bool(target_paths),
            parity_by_target={},
            details={},
        )

        for target in target_paths:
            comp = self.mgr.compare(source_path, target)
            is_match = comp.get("is_identical", False)
            report.parity_by_target[target] = is_match
            report.details[target] = comp
            if not is_match:
                report.is_mesh_in_parity = False

        return report

    def replicate_folder(
        self,
        source_folder: str,
        target_folders: List[str],
        dry_run: bool = False,
        bandwidth_limit: Optional[str] = None,
    ) -> Dict[str, Any]:
        results: Dict[str, Any] = {}
        all_ok = True

        for target in target_folders:
            sync_res = self.mgr.sync(
                source_path=source_folder,
                destination_path=target,
                dry_run=dry_run,
                bandwidth_limit=bandwidth_limit,
            )
            results[target] = sync_res
            if not sync_res.get("success", False):
                all_ok = False

        return {
            "source": source_folder,
            "target_count": len(target_folders),
            "all_synchronized": all_ok,
            "targets": results,
        }
