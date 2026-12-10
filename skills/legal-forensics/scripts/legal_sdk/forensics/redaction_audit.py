"""Forensic PDF Redaction Auditor (adapted from FreeLawProject x-ray patterns).

Detects defective PDF redactions before reliance or public filing:
- Unapplied ``/Subtype /Redact`` annotations that have not been flattened.
- Black fill rectangles drawn over underlying ``BT ... ET`` text streams.
- Leaked inline pseudo-redaction markers (e.g., ``[REDACTED: ...]``).
- Unscrubbed PDF ``/Info`` and XMP metadata carrying ghost strings.

When ``xray`` (``freelawproject/x-ray``) is installed in the runtime
environment, ``RedactionAuditor.audit_file()`` also runs ``xray.inspect`` and
merges its findings with the deterministic zero-dependency analyzer.
"""
from __future__ import annotations

import hashlib
import importlib
import re
import zlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class RedactionDefectType(str, Enum):
    """Classification of defective redaction findings."""

    UNAPPLIED_REDACT_ANNOTATION = "UNAPPLIED_REDACT_ANNOTATION"
    TEXT_UNDER_BLACK_RECT = "TEXT_UNDER_BLACK_RECT"
    LEAKED_INLINE_REDACTION_MARKER = "LEAKED_INLINE_REDACTION_MARKER"
    METADATA_GHOST_TEXT = "METADATA_GHOST_TEXT"
    XRAY_BAD_REDACTION = "XRAY_BAD_REDACTION"


@dataclass
class RedactionFinding:
    """A single redaction defect detected in a document."""

    defect_type: RedactionDefectType
    severity: str  # CRITICAL | HIGH | MEDIUM | LOW
    page: Optional[int]
    evidence_snippet: str
    detail: str
    remediation: str

    def to_dict(self) -> Dict[str, Any]:
        """Serialize finding into JSON-compatible dictionary."""
        return {
            "defect_type": self.defect_type.value,
            "severity": self.severity,
            "page": self.page,
            "evidence_snippet": self.evidence_snippet,
            "detail": self.detail,
            "remediation": self.remediation,
        }


@dataclass
class RedactionAuditReport:
    """Complete redaction audit result for a single document."""

    source_name: str
    sha256: str
    byte_size: int
    is_clean: bool
    xray_backend_used: bool
    findings: List[RedactionFinding] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize audit report into JSON-compatible dictionary."""
        return {
            "source_name": self.source_name,
            "sha256": self.sha256,
            "byte_size": self.byte_size,
            "is_clean": self.is_clean,
            "xray_backend_used": self.xray_backend_used,
            "findings_count": len(self.findings),
            "findings": [f.to_dict() for f in self.findings],
            "summary": self.summary,
        }


_BLACK_FILL_RE = re.compile(
    r"(?:0(?:\.0+)?\s+0(?:\.0+)?\s+0(?:\.0+)?\s+rg|0(?:\.0+)?\s+g)\b"
)
_RECT_PAINT_RE = re.compile(
    r"[-+]?\d+(?:\.\d+)?\s+[-+]?\d+(?:\.\d+)?\s+[-+]?\d+(?:\.\d+)?\s+[-+]?\d+(?:\.\d+)?\s+re\s+[fFBb]\b"
)
_TEXT_BLOCK_RE = re.compile(r"\bBT\b(.*?)\bET\b", re.DOTALL)
_PDF_STRING_RE = re.compile(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)")
_INLINE_LEAK_RE = re.compile(
    r"(\[REDACTED\s*:\s*[^\]]+\]|<redacted>[^<]+</redacted>|\[CONFIDENTIAL\s*:\s*[^\]]+\])",
    re.IGNORECASE,
)
_METADATA_FIELD_RE = re.compile(
    rb"/(Author|Title|Subject|Keywords|Creator|Producer)\s*\(([^)]{1,512})\)"
)
_SENSITIVE_META_RE = re.compile(
    r"(\b\d{3}-\d{2}-\d{4}\b|\b[\w.+-]+@[\w-]+\.[\w.-]+\b|ssn|dob|confidential|sealed|redacted)",
    re.IGNORECASE,
)


_BINARY_STREAM_MARKERS = (
    b"/Image",
    b"/DCTDecode",
    b"/JPXDecode",
    b"/JBIG2Decode",
    b"/CCITTFaxDecode",
    b"/FontFile",
)
_MAX_TEXT_STREAM_BYTES = 2_000_000


def _extract_pdf_streams(raw: bytes) -> List[str]:
    """Extract plain and FlateDecode-decompressed PDF content streams as text."""
    streams: List[str] = []
    pos = 0
    while True:
        start_idx = raw.find(b"stream", pos)
        if start_idx == -1:
            break
        if start_idx >= 3 and raw[start_idx - 3 : start_idx] == b"end":
            pos = start_idx + 6
            continue
        after = raw[start_idx + 6 : start_idx + 8]
        if after.startswith(b"\r\n"):
            body_start = start_idx + 8
        elif after.startswith((b"\n", b"\r")):
            body_start = start_idx + 7
        else:
            pos = start_idx + 6
            continue
        end_idx = raw.find(b"endstream", body_start)
        if end_idx == -1:
            break
        pos = end_idx + 9
        header = raw[max(0, start_idx - 256) : start_idx]
        if any(marker in header for marker in _BINARY_STREAM_MARKERS):
            continue
        chunk = raw[body_start:end_idx]
        if len(chunk) > _MAX_TEXT_STREAM_BYTES:
            continue
        decoded_bytes: Optional[bytes] = None
        stripped = chunk.rstrip(b"\r\n")
        if b"/FlateDecode" in header or chunk.startswith(b"\x78"):
            for candidate in (chunk, stripped):
                try:
                    decoded_bytes = zlib.decompress(candidate)
                    break
                except zlib.error:
                    pass
        if decoded_bytes is None:
            decoded_bytes = stripped
        streams.append(decoded_bytes.decode("latin-1", errors="replace"))
    if not streams and not raw.lstrip().startswith(b"%PDF-"):
        streams.append(raw.decode("latin-1", errors="replace"))
    return streams


def _extract_text_literals(stream_text: str) -> str:
    """Pull visible string literals out of ``BT ... ET`` text blocks."""
    snippets: List[str] = []
    for block in _TEXT_BLOCK_RE.findall(stream_text):
        for match in _PDF_STRING_RE.findall(block):
            cleaned = match.replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\").strip()
            if cleaned:
                snippets.append(cleaned)
    return " ".join(snippets)


def _try_run_xray(path: Path) -> tuple[bool, List[RedactionFinding]]:
    """Invoke ``freelawproject/x-ray`` synchronously if installed; return (used, findings)."""
    try:
        xray_mod = importlib.import_module("xray")
    except ImportError:
        return False, []

    doc_cls = getattr(xray_mod, "Document", None)
    bad_fn = getattr(xray_mod, "get_bad_redactions", None)
    if not callable(doc_cls) or not callable(bad_fn):
        return False, []

    findings: List[RedactionFinding] = []
    try:
        with doc_cls(str(path)) as pdf:
            for page_num, page in enumerate(pdf, start=1):
                hits = bad_fn(page)
                for hit in hits:
                    snippet = hit.get("text") if isinstance(hit, dict) else str(hit)
                    findings.append(
                        RedactionFinding(
                            defect_type=RedactionDefectType.XRAY_BAD_REDACTION,
                            severity="CRITICAL",
                            page=page_num,
                            evidence_snippet=str(snippet or hit)[:240],
                            detail="freelawproject/x-ray detected selectable text beneath opaque rectangle.",
                            remediation="Rasterize page or permanently flatten/purge underlying text objects.",
                        )
                    )
    except Exception:
        return False, []

    return True, findings


class RedactionAuditor:
    """Audits PDFs and document buffers for defective or incomplete redactions."""

    def audit_bytes(self, data: bytes, source_name: str = "<memory>") -> RedactionAuditReport:
        """Inspect raw PDF or text bytes for redaction leakage."""
        sha256 = hashlib.sha256(data).hexdigest()
        findings: List[RedactionFinding] = []
        raw_latin = data.decode("latin-1", errors="replace")

        # 1. Unapplied PDF Redact annotations
        redact_hits = len(re.findall(r"/Subtype\s*/Redact\b", raw_latin))
        if redact_hits:
            findings.append(
                RedactionFinding(
                    defect_type=RedactionDefectType.UNAPPLIED_REDACT_ANNOTATION,
                    severity="CRITICAL",
                    page=None,
                    evidence_snippet=f"/Subtype /Redact ({redact_hits} annotation(s))",
                    detail=(
                        f"Found {redact_hits} unapplied /Subtype /Redact annotation(s). "
                        "Underlying content remains selectable and recoverable."
                    ),
                    remediation="Apply and flatten redactions via PDF sanitizer before export.",
                )
            )

        # 2. Black fill rectangles over underlying BT..ET text in streams
        streams = _extract_pdf_streams(data)
        extracted_texts: List[str] = []
        for idx, stream_text in enumerate(streams, start=1):
            text_payload = _extract_text_literals(stream_text)
            if text_payload:
                extracted_texts.append(text_payload)
            has_black_fill = bool(_BLACK_FILL_RE.search(stream_text))
            has_rect = bool(_RECT_PAINT_RE.search(stream_text))
            if has_black_fill and has_rect and text_payload:
                findings.append(
                    RedactionFinding(
                        defect_type=RedactionDefectType.TEXT_UNDER_BLACK_RECT,
                        severity="HIGH",
                        page=idx,
                        evidence_snippet=text_payload[:200],
                        detail=(
                            "Stream combines black-fill rectangle operator with unstripped BT/ET "
                            "text objects on the same page layer."
                        ),
                        remediation="Strip occluded text glyphs or re-distill page as flattened image+OCR.",
                    )
                )

        # 3. Leaked inline pseudo-redaction markers in extracted or plain text
        is_pdf = data.lstrip().startswith(b"%PDF-")
        if extracted_texts:
            combined_text = "\n".join(extracted_texts)
        elif not is_pdf:
            combined_text = raw_latin
        else:
            combined_text = ""
        for m in _INLINE_LEAK_RE.finditer(combined_text):
            findings.append(
                RedactionFinding(
                    defect_type=RedactionDefectType.LEAKED_INLINE_REDACTION_MARKER,
                    severity="HIGH",
                    page=None,
                    evidence_snippet=m.group(1)[:180],
                    detail="Inline redaction placeholder retained the underlying sensitive value.",
                    remediation="Replace placeholder and secret payload with uniform `[REDACTED]` token.",
                )
            )

        # 4. Unscrubbed /Info metadata ghost text
        for key_b, val_b in _METADATA_FIELD_RE.findall(data):
            key = key_b.decode("latin-1", errors="replace")
            val = val_b.decode("latin-1", errors="replace").strip()
            if _SENSITIVE_META_RE.search(val):
                findings.append(
                    RedactionFinding(
                        defect_type=RedactionDefectType.METADATA_GHOST_TEXT,
                        severity="MEDIUM",
                        page=None,
                        evidence_snippet=f"/{key}: {val[:160]}",
                        detail=f"PDF metadata field /{key} contains unredacted sensitive or PII markers.",
                        remediation="Scrub PDF /Info dictionary and XMP metadata streams prior to production.",
                    )
                )

        is_clean = len(findings) == 0
        summary = (
            "PASS: No defective redactions detected."
            if is_clean
            else f"FAIL: {len(findings)} redaction defect(s) detected."
        )
        return RedactionAuditReport(
            source_name=source_name,
            sha256=sha256,
            byte_size=len(data),
            is_clean=is_clean,
            xray_backend_used=False,
            findings=findings,
            summary=summary,
        )

    def audit_file(self, path: str | Path) -> RedactionAuditReport:
        """Audit a PDF or text file on disk, invoking ``xray`` when installed."""
        target = Path(path)
        if not target.is_file():
            raise FileNotFoundError(f"Audit target not found: {target}")
        data = target.read_bytes()
        report = self.audit_bytes(data, source_name=str(target))
        xray_used, xray_findings = _try_run_xray(target)
        if xray_used:
            report.xray_backend_used = True
            # When freelawproject/x-ray geometrically evaluates bounding-box overlap
            # on disk PDFs, prefer its exact geometry over heuristic stream co-occurrence.
            report.findings = [
                f
                for f in report.findings
                if f.defect_type != RedactionDefectType.TEXT_UNDER_BLACK_RECT
            ]
            if xray_findings:
                report.findings.extend(xray_findings)
            report.is_clean = len(report.findings) == 0
            report.summary = (
                "PASS: No defective redactions detected."
                if report.is_clean
                else f"FAIL: {len(report.findings)} redaction defect(s) detected."
            )
        return report

    def audit_directory(
        self, dir_path: str | Path, recursive: bool = True
    ) -> List[RedactionAuditReport]:
        """Audit all ``.pdf`` files in a directory."""
        root = Path(dir_path)
        if not root.is_dir():
            raise NotADirectoryError(f"Audit directory not found: {root}")
        pattern = "**/*.pdf" if recursive else "*.pdf"
        files = sorted(p for p in root.glob(pattern) if p.is_file())
        return [self.audit_file(p) for p in files]

    @staticmethod
    def export_markdown_report(report: RedactionAuditReport) -> str:
        """Render an audit report as a concise Markdown table."""
        lines = [
            f"# Redaction Audit: `{report.source_name}`",
            f"- **Status:** {'CLEAN' if report.is_clean else 'DEFECTIVE'}",
            f"- **SHA-256:** `{report.sha256}`",
            f"- **Bytes:** {report.byte_size:,}",
            f"- **x-ray backend:** {'active' if report.xray_backend_used else 'built-in analyzer'}",
            "",
        ]
        if not report.findings:
            lines.append("No defective redactions detected.")
            return "\n".join(lines)

        lines.extend([
            "| Defect | Severity | Page | Evidence | Remediation |",
            "|---|---|---:|---|---|",
        ])
        for f in report.findings:
            page_str = str(f.page) if f.page is not None else "-"
            ev = f.evidence_snippet.replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| `{f.defect_type.value}` | {f.severity} | {page_str} | `{ev}` | {f.remediation} |"
            )
        return "\n".join(lines)
