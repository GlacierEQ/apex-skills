"""Sources Integration Layer.

Connects Data, Knowledge, and Research sources into the Case Intelligence
Engine. Supports CSV, JSON, markdown, and cloud-native case spine records.

Source types:
  - DAT (data): CSV, JSON, structured case spine records, actor/event/claim indexes
  - KNOWLEDGE: Legal statutes, case law, precedents, evidence matrices, witness lists
  - RESEARCH: FOIA appeals, OIG complaints, agency records, public records, raw evidence
"""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

# apex_cloud is an OPTIONAL dependency (see tests/test_cloud.py skip rule).
# Import it lazily inside CloudDataSource.collect() so the SDK imports cleanly
# without apex-cloud installed.


@dataclass
class SourceRecord:
    """A single normalized source record."""
    source_id: str
    source_type: str  # DAT | KNOWLEDGE | RESEARCH
    source_system: str  # csv | json | md | cloud | box | gdrive | dropbox | github
    source_path: str
    title: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    sha256: str = ""
    byte_size: int = 0
    collected_at: str = ""
    tags: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.collected_at:
            self.collected_at = datetime.now(timezone.utc).isoformat()
        if not self.sha256 and self.content:
            self.sha256 = hashlib.sha256(self.content.encode("utf-8")).hexdigest()
        self.byte_size = len(self.content.encode("utf-8"))


class DataSource:
    """DAT source: structured data (CSV, JSON, case spine, actor/event indexes)."""

    def __init__(self, source_id: str, path: str | Path, source_type: str = "csv"):
        self.source_id = source_id
        self.path = Path(path)
        self.source_type = source_type.lower()

    def collect(self) -> List[SourceRecord]:
        records: List[SourceRecord] = []
        if self.source_type == "csv":
            records = self._collect_csv()
        elif self.source_type == "json":
            records = self._collect_json()
        else:
            raise ValueError(f"Unsupported DAT source type: {self.source_type}")
        return records

    def _collect_csv(self) -> List[SourceRecord]:
        records: List[SourceRecord] = []
        with self.path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f, restkey="_extra_fields", restval="")
            for row in reader:
                clean = {str(k): v for k, v in row.items() if k is not None}
                content = json.dumps(clean, sort_keys=True)
                # Build a meaningful ID from first available key
                sid = (
                    clean.get("crosswalk_id")
                    or clean.get("record_id")
                    or clean.get("source_id")
                    or clean.get("exhibit")
                    or f"{self.source_id}-{len(records)}"
                )
                metadata = {
                    "row_keys": [k for k in clean if k != "_extra_fields"],
                    "source_file": self.path.name,
                }
                if clean.get("_extra_fields"):
                    metadata["extra_fields"] = clean["_extra_fields"]
                records.append(
                    SourceRecord(
                        source_id=sid,
                        source_type="DAT",
                        source_system="csv",
                        source_path=str(self.path),
                        title=self.path.name,
                        content=content,
                        metadata=metadata,
                        tags=["dat", "csv", "structured", self.path.stem],
                    )
                )
        return records

    def _collect_json(self) -> List[SourceRecord]:
        records: List[SourceRecord] = []
        with self.path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        # Recursively extract meaningful records
        self._extract_json_records(data, "", records)
        return records

    def _extract_json_records(
        self, data: Any, prefix: str, records: List[SourceRecord]
    ) -> None:
        if isinstance(data, dict):
            # If it looks like a leaf record (has string values), emit it
            if all(isinstance(v, (str, int, float, bool, type(None))) for v in data.values()):
                content = json.dumps(data, sort_keys=True)
                sid = data.get("case_id") or data.get("control_id") or f"{prefix}-json"
                records.append(
                    SourceRecord(
                        source_id=str(sid),
                        source_type="DAT",
                        source_system="json",
                        source_path=str(self.path),
                        title=self.path.name,
                        content=content,
                        metadata={
                            "json_keys": list(data.keys()),
                            "source_file": self.path.name,
                        },
                        tags=["dat", "json", "structured"],
                    )
                )
            else:
                for k, v in data.items():
                    self._extract_json_records(v, f"{prefix}.{k}", records)
        elif isinstance(data, list):
            for idx, item in enumerate(data):
                self._extract_json_records(item, f"{prefix}[{idx}]", records)


class KnowledgeSource:
    """KNOWLEDGE source: legal statutes, case law, precedents, evidence matrices."""

    def __init__(self, source_id: str, path: str | Path):
        self.source_id = source_id
        self.path = Path(path)

    def collect(self) -> List[SourceRecord]:
        content = self.path.read_text(encoding="utf-8", errors="replace")
        return [
            SourceRecord(
                source_id=self.source_id,
                source_type="KNOWLEDGE",
                source_system="md",
                source_path=str(self.path),
                title=self.path.name,
                content=content,
                metadata={
                    "file_extension": self.path.suffix,
                    "source_file": self.path.name,
                    "parent_dir": self.path.parent.name,
                },
                tags=["knowledge", "legal", "markdown", self.path.stem],
            )
        ]


class ResearchSource:
    """RESEARCH source: FOIA appeals, OIG complaints, agency records, public records."""

    def __init__(self, source_id: str, path: str | Path, source_type: str = "md"):
        self.source_id = source_id
        self.path = Path(path)
        self.source_type = source_type.lower()

    def collect(self) -> List[SourceRecord]:
        content = self.path.read_text(encoding="utf-8", errors="replace")
        # Extract case identifiers from content for metadata
        case_ids = self._extract_case_ids(content)
        return [
            SourceRecord(
                source_id=self.source_id,
                source_type="RESEARCH",
                source_system=self.source_type,
                source_path=str(self.path),
                title=self.path.name,
                content=content,
                metadata={
                    "file_extension": self.path.suffix,
                    "source_file": self.path.name,
                    "case_ids": case_ids,
                },
                tags=["research", "agency", "public-record", self.path.stem],
            )
        ]

    def _extract_case_ids(self, content: str) -> List[str]:
        import re
        ids: List[str] = []
        patterns = [
            r"E\d{6,}",          # CVB citation pattern (e.g. E0000001)
            r"OIG Case #\d+",     # OIG cases
            r"FOIA\.gov #\d+",    # FOIA tracking
            r"HPD Report #\S+",   # HPD reports
            r"\d{1,2}-cv-\d+",   # Federal case numbers
            r"\d{2,4}[A-Z]{2,4}-\d{2,4}-\d+",  # General case IDs
        ]
        for pat in patterns:
            ids.extend(re.findall(pat, content))
        return list(set(ids))


class CloudDataSource(DataSource):
    """DAT source from cloud mesh remotes (gdrive, dropbox, box, etc.)."""

    def __init__(self, source_id: str, remote_spec: str, source_type: str = "json"):
        # remote_spec like "gdrive:folder-id" or "dropbox:/path/to/file.json"
        self.source_id = source_id
        self.remote_spec = remote_spec
        self.source_type = source_type.lower()
        self.path = Path(remote_spec)  # placeholder for interface compatibility

    def collect(self) -> List[SourceRecord]:
        from apex_cloud.mesh.federation import CloudMeshFederation
        from apex_cloud.providers.rclone import load_all_providers

        providers = load_all_providers()
        mesh = CloudMeshFederation(providers)

        records: List[SourceRecord] = []
        try:
            remote_name = self.remote_spec.split(":", 1)[0]
            path = self.remote_spec.split(":", 1)[1] if ":" in self.remote_spec else ""
            provider = mesh.get_provider(remote_name)
            data = provider.read_text(path)
            if self.source_type == "json":
                obj = json.loads(data)
                content = json.dumps(obj, sort_keys=True)
                records.append(
                    SourceRecord(
                        source_id=self.source_id,
                        source_type="DAT",
                        source_system="cloud",
                        source_path=self.remote_spec,
                        title=Path(path).name or remote_name,
                        content=content,
                        metadata={"cloud_remote": remote_name, "cloud_path": path},
                        tags=["dat", "cloud", "json", remote_name],
                    )
                )
            elif self.source_type == "csv":
                import io
                reader = csv.DictReader(io.StringIO(data), restkey="_extra_fields", restval="")
                for i, row in enumerate(reader):
                    clean = {str(k): v for k, v in row.items() if k is not None}
                    content = json.dumps(clean, sort_keys=True)
                    metadata = {"cloud_remote": remote_name, "cloud_path": path, "row": i}
                    if clean.get("_extra_fields"):
                        metadata["extra_fields"] = clean["_extra_fields"]
                    records.append(
                        SourceRecord(
                            source_id=f"{self.source_id}-{i}",
                            source_type="DAT",
                            source_system="cloud-csv",
                            source_path=self.remote_spec,
                            title=f"{Path(path).name} row {i}",
                            content=content,
                            metadata=metadata,
                            tags=["dat", "cloud-csv", "structured", remote_name],
                        )
                    )
            else:
                records.append(
                    SourceRecord(
                        source_id=self.source_id,
                        source_type="DAT",
                        source_system="cloud",
                        source_path=self.remote_spec,
                        title=Path(path).name or remote_name,
                        content=data,
                        metadata={"cloud_remote": remote_name, "cloud_path": path},
                        tags=["dat", "cloud", remote_name],
                    )
                )
        except Exception as e:
            records.append(
                SourceRecord(
                    source_id=self.source_id,
                    source_type="DAT",
                    source_system="cloud",
                    source_path=self.remote_spec,
                    title=self.remote_spec,
                    content=f"ERROR: {e}",
                    metadata={"error": str(e), "cloud_remote": self.remote_spec},
                    tags=["dat", "cloud", "error"],
                )
            )
        return records


class SourceRegistry:
    """Registry of all sources for a case matter."""

    def __init__(self) -> None:
        self.sources: List[DataSource | KnowledgeSource | ResearchSource | CloudDataSource] = []

    def add(self, source: DataSource | KnowledgeSource | ResearchSource | CloudDataSource) -> None:
        self.sources.append(source)

    def collect_all(self) -> List[SourceRecord]:
        records: List[SourceRecord] = []
        for source in self.sources:
            try:
                records.extend(source.collect())
            except Exception as e:
                records.append(
                    SourceRecord(
                        source_id=getattr(source, "source_id", "unknown"),
                        source_type="ERROR",
                        source_system="collection",
                        source_path=str(getattr(source, "path", getattr(source, "remote_spec", "unknown"))),
                        title="collection-error",
                        content=str(e),
                        tags=["error"],
                    )
                )
        return records

    def summary(self) -> Dict[str, Any]:
        dat = sum(1 for s in self.sources if isinstance(s, (DataSource, CloudDataSource)))
        knowledge = sum(1 for s in self.sources if isinstance(s, KnowledgeSource))
        research = sum(1 for s in self.sources if isinstance(s, ResearchSource))
        return {
            "total_sources": len(self.sources),
            "dat_sources": dat,
            "knowledge_sources": knowledge,
            "research_sources": research,
            "source_ids": [getattr(s, "source_id", "unknown") for s in self.sources],
        }
