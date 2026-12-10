"""Deterministic Legal Citation Extractor (adapted from FreeLawProject eyecite patterns).

Extracts, normalizes, and verifies legal citations across:
- Federal statutes (e.g., ``18 U.S.C. § 1962(c)``, ``42 U.S.C. § 1983``)
- Hawaii Revised Statutes (e.g., ``HRS § 92F-12``, ``Haw. Rev. Stat. § 663-1``)
- Federal regulations (e.g., ``6 C.F.R. § 5.3``)
- Federal & Hawaii court rules (``FRCP 60(d)(3)``, ``FRE 902(13)``, ``HFCR Rule 60``)
- Case law reporters (``U.S.``, ``S. Ct.``, ``F.2d``, ``F.3d``, ``F.4th``, ``F. Supp. 2d/3d``, ``Haw.``, ``P.2d``, ``P.3d``)
- Docket identifiers (``CASE-REDACTED-0000000``, ``1:26-cv-00100``, ``2027-TSFO-00002``)

When ``eyecite`` (``freelawproject/eyecite``) is installed, ``LegalCitationExtractor``
also runs ``eyecite.get_citations(text)`` and merges any additional reporter/short-form
citations discovered by its grammar engine.
"""
from __future__ import annotations

import importlib
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


class CitationCategory(str, Enum):
    """Normalized categories of legal authorities and dockets."""

    FEDERAL_STATUTE = "FEDERAL_STATUTE"
    STATE_STATUTE = "STATE_STATUTE"
    FEDERAL_REGULATION = "FEDERAL_REGULATION"
    FEDERAL_RULE = "FEDERAL_RULE"
    STATE_RULE = "STATE_RULE"
    CASE_REPORTER = "CASE_REPORTER"
    DOCKET_NUMBER = "DOCKET_NUMBER"


@dataclass
class ExtractedCitation:
    """A single extracted legal citation."""

    raw_text: str
    normalized: str
    category: CitationCategory
    has_pinpoint: bool
    start_offset: int
    end_offset: int
    source_backend: str = "builtin"

    def to_dict(self) -> Dict[str, Any]:
        """Serialize citation into a JSON-compatible dictionary."""
        return {
            "raw_text": self.raw_text,
            "normalized": self.normalized,
            "category": self.category.value,
            "has_pinpoint": self.has_pinpoint,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "source_backend": self.source_backend,
        }


@dataclass
class CitationAuditReport:
    """Aggregated citation extraction and authority coverage report."""

    source_name: str
    total_citations: int
    unique_citations: List[str]
    pinpoint_ratio: float
    counts_by_category: Dict[str, int]
    citations: List[ExtractedCitation] = field(default_factory=list)
    missing_required: List[str] = field(default_factory=list)
    eyecite_backend_used: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Serialize report into a JSON-compatible dictionary."""
        return {
            "source_name": self.source_name,
            "total_citations": self.total_citations,
            "unique_citations_count": len(self.unique_citations),
            "unique_citations": self.unique_citations,
            "pinpoint_ratio": round(self.pinpoint_ratio, 4),
            "counts_by_category": self.counts_by_category,
            "missing_required": self.missing_required,
            "eyecite_backend_used": self.eyecite_backend_used,
            "citations": [c.to_dict() for c in self.citations],
        }


_PATTERNS: Tuple[Tuple[CitationCategory, re.Pattern[str]], ...] = (
    (
        CitationCategory.FEDERAL_STATUTE,
        re.compile(
            r"\b\d{1,2}\s+U\.?\s*S\.?\s*C\.?(?:\s+App\.?)?\s*§§?\s*\d+[A-Za-z0-9\-]*(?:\([A-Za-z0-9]+\))*",
            re.IGNORECASE,
        ),
    ),
    (
        CitationCategory.STATE_STATUTE,
        re.compile(
            r"\b(?:HRS|Haw\.\s*Rev\.\s*Stat\.|NRS|Nev\.\s*Rev\.\s*Stat\.)\s*(?:§§?\s*)?\d+(?:\.\d+|[A-Za-z0-9\-])*(?:\([A-Za-z0-9]+\))*",
            re.IGNORECASE,
        ),
    ),
    (
        CitationCategory.FEDERAL_REGULATION,
        re.compile(
            r"\b\d{1,2}\s+C\.?\s*F\.?\s*R\.?\s*§§?\s*\d+(?:\.\d+)*(?:\([A-Za-z0-9]+\))*",
            re.IGNORECASE,
        ),
    ),
    (
        CitationCategory.FEDERAL_RULE,
        re.compile(
            r"\b(?:Fed\.\s*R\.\s*(?:Civ|Evid|Crim|App)\.\s*P\.?|FRCP|FRE|FRAP|FRCrP)\s*(?:Rule\s*)?\d+(?:\([A-Za-z0-9]+\))*",
            re.IGNORECASE,
        ),
    ),
    (
        CitationCategory.STATE_RULE,
        re.compile(
            r"\b(?:HRCP|HFCR|HRE|HRAP|Haw\.\s*Fam\.\s*Ct\.\s*R\.)\s*(?:Rule\s*)?\d+(?:\([A-Za-z0-9]+\))*",
            re.IGNORECASE,
        ),
    ),
    (
        CitationCategory.CASE_REPORTER,
        re.compile(
            r"\b\d{1,4}\s+(?:U\.S\.|S\.\s*Ct\.|L\.\s*Ed\.\s*2d|F\.\s*(?:2d|3d|4th)|F\.\s*Supp\.\s*(?:2d|3d)|Haw\.\s*(?:App\.)?|P\.\s*(?:2d|3d))\s+\d+(?:,\s*\d+(?:-\d+)?)?",
        ),
    ),
    (
        CitationCategory.DOCKET_NUMBER,
        re.compile(
            r"\b(?:CASE-REDACTED-\d{4,8}|\d{1,2}FDV-\d{2}-\d{4,8}|\d{1,2}:\d{2}-(?:cv|cr|mc)-\d{4,6}(?:-[A-Z]{2,6})?|\d{4}-TSFO-\d{4,6})\b"
        ),
    ),
)


def _normalize_citation(raw: str, category: CitationCategory) -> str:
    """Normalize whitespace and standard abbreviations for deduplication."""
    collapsed = re.sub(r"\s+", " ", raw.strip())
    if category == CitationCategory.FEDERAL_STATUTE:
        collapsed = re.sub(r"\bU\.?\s*S\.?\s*C\.?", "U.S.C.", collapsed, flags=re.IGNORECASE)
    elif category == CitationCategory.FEDERAL_REGULATION:
        collapsed = re.sub(r"\bC\.?\s*F\.?\s*R\.?", "C.F.R.", collapsed, flags=re.IGNORECASE)
    elif category == CitationCategory.STATE_STATUTE:
        collapsed = re.sub(r"^Haw\.\s*Rev\.\s*Stat\.", "HRS", collapsed, flags=re.IGNORECASE)
        collapsed = re.sub(r"^Nev\.\s*Rev\.\s*Stat\.", "NRS", collapsed, flags=re.IGNORECASE)
    collapsed = re.sub(r"\.\.+", ".", collapsed)
    return collapsed


def _has_pinpoint(raw: str, category: CitationCategory) -> bool:
    """Return True if the citation identifies a subsection or pinpoint page."""
    if category in (
        CitationCategory.FEDERAL_STATUTE,
        CitationCategory.STATE_STATUTE,
        CitationCategory.FEDERAL_REGULATION,
        CitationCategory.FEDERAL_RULE,
        CitationCategory.STATE_RULE,
    ):
        return bool(re.search(r"(?:\([A-Za-z0-9]+\)|-\d+|\.\d+)", raw))
    if category == CitationCategory.CASE_REPORTER:
        return bool(re.search(r",\s*\d+", raw))
    return True


def _try_eyecite_extract(text: str) -> Tuple[bool, List[ExtractedCitation]]:
    """Optionally run ``freelawproject/eyecite`` and map results into ExtractedCitation."""
    try:
        eyecite_mod = importlib.import_module("eyecite")
    except ImportError:
        return False, []

    get_citations = getattr(eyecite_mod, "get_citations", None)
    if not callable(get_citations):
        return False, []

    results: List[ExtractedCitation] = []
    try:
        hits = get_citations(text)
    except Exception:
        return False, []

    for cit in hits:
        cls_name = type(cit).__name__
        if cls_name == "UnknownCitation":
            continue
        matched = getattr(cit, "matched_text", None)
        raw = (matched() if callable(matched) else str(cit)).strip()
        if not raw or not raw.strip("§.,;: "):
            continue
        span_fn = getattr(cit, "span", None)
        start, end = span_fn() if callable(span_fn) else (0, 0)
        if "Law" in cls_name:
            cat = CitationCategory.FEDERAL_STATUTE
        else:
            cat = CitationCategory.CASE_REPORTER
        results.append(
            ExtractedCitation(
                raw_text=raw,
                normalized=_normalize_citation(raw, cat),
                category=cat,
                has_pinpoint=_has_pinpoint(raw, cat),
                start_offset=start,
                end_offset=end,
                source_backend="eyecite",
            )
        )
    return True, results


class LegalCitationExtractor:
    """Extracts and audits statutory, rule, case, and docket citations."""

    def extract(
        self, text: str, use_eyecite: bool = True
    ) -> Tuple[List[ExtractedCitation], bool]:
        """Extract sorted, non-overlapping citations from text."""
        found: List[ExtractedCitation] = []
        occupied: List[Tuple[int, int]] = []

        for category, pattern in _PATTERNS:
            for m in pattern.finditer(text):
                start, end = m.span()
                if any(not (end <= s or start >= e) for s, e in occupied):
                    continue
                raw = m.group(0)
                occupied.append((start, end))
                found.append(
                    ExtractedCitation(
                        raw_text=raw,
                        normalized=_normalize_citation(raw, category),
                        category=category,
                        has_pinpoint=_has_pinpoint(raw, category),
                        start_offset=start,
                        end_offset=end,
                        source_backend="builtin",
                    )
                )

        eyecite_used = False
        if use_eyecite:
            eyecite_used, eye_hits = _try_eyecite_extract(text)
            for hit in eye_hits:
                if hit.end_offset > hit.start_offset and any(
                    not (hit.end_offset <= s or hit.start_offset >= e) for s, e in occupied
                ):
                    continue
                occupied.append((hit.start_offset, hit.end_offset))
                found.append(hit)

        found.sort(key=lambda c: (c.start_offset, c.end_offset))
        return found, eyecite_used

    def verify_against_authorities(
        self, text: str, required_citations: Sequence[str]
    ) -> Tuple[bool, List[str]]:
        """Check whether all required citations appear in extracted authorities."""
        extracted, _ = self.extract(text)
        norm_set = {c.normalized.lower() for c in extracted}
        raw_lower = text.lower()
        missing: List[str] = []
        for req in required_citations:
            target = re.sub(r"\s+", " ", req.strip()).lower()
            if not target:
                continue
            if not any(target in cand for cand in norm_set) and target not in raw_lower:
                missing.append(req)
        return len(missing) == 0, missing

    def audit_text(
        self,
        text: str,
        source_name: str = "<text>",
        required_citations: Optional[Sequence[str]] = None,
    ) -> CitationAuditReport:
        """Extract citations and compute pinpoint coverage and missing authorities."""
        citations, eyecite_used = self.extract(text)
        unique: List[str] = []
        seen = set()
        counts: Dict[str, int] = {}
        pin_count = 0
        for cit in citations:
            counts[cit.category.value] = counts.get(cit.category.value, 0) + 1
            if cit.has_pinpoint:
                pin_count += 1
            if cit.normalized not in seen:
                seen.add(cit.normalized)
                unique.append(cit.normalized)

        missing: List[str] = []
        if required_citations:
            _, missing = self.verify_against_authorities(text, required_citations)

        ratio = (pin_count / len(citations)) if citations else 0.0
        return CitationAuditReport(
            source_name=source_name,
            total_citations=len(citations),
            unique_citations=unique,
            pinpoint_ratio=ratio,
            counts_by_category=counts,
            citations=citations,
            missing_required=missing,
            eyecite_backend_used=eyecite_used,
        )

    def audit_file(
        self,
        path: str | Path,
        required_citations: Optional[Sequence[str]] = None,
    ) -> CitationAuditReport:
        """Read a UTF-8 text/markdown pleading file and run citation audit."""
        target = Path(path)
        if not target.is_file():
            raise FileNotFoundError(f"Citation target not found: {target}")
        text = target.read_text(encoding="utf-8", errors="replace")
        return self.audit_text(
            text,
            source_name=str(target),
            required_citations=required_citations,
        )

    @staticmethod
    def export_markdown_report(report: CitationAuditReport) -> str:
        """Render extracted citations into a Markdown summary table."""
        lines = [
            f"# Legal Citation Audit: `{report.source_name}`",
            f"- **Total citations:** {report.total_citations} ({len(report.unique_citations)} unique)",
            f"- **Pinpoint ratio:** {report.pinpoint_ratio:.0%}",
            f"- **eyecite backend:** {'active' if report.eyecite_backend_used else 'built-in parser'}",
            "",
        ]
        if report.citations:
            lines.extend([
                "| Normalized Citation | Category | Pinpoint | Backend |",
                "|---|---|---|---|",
            ])
            for c in report.citations:
                lines.append(
                    f"| `{c.normalized}` | `{c.category.value}` | {'yes' if c.has_pinpoint else 'no'} | `{c.source_backend}` |"
                )
        if report.missing_required:
            lines.append("")
            lines.append("**Missing Required Authorities:** " + ", ".join(f"`{m}`" for m in report.missing_required))
        return "\n".join(lines)
