"""28-Line Numbered Legal Pleading Paper Formatter.

Numbered-line rendering helper (28 lines/page practice). Confirm page size,
font, margins, and line-number practice with the assigned court's local
rules before filing — 28 lines is a common local format, not a universal
federal requirement.
Handles 28-line page budgeting, line number prefixes (1-28), running headers,
and page break pagination.
"""
from __future__ import annotations

import textwrap
from typing import List, Optional


class Pleading28LineFormatter:
    """Formats arbitrary legal text into paginated 28-line numbered pleading paper."""

    LINES_PER_PAGE = 28
    LINE_WIDTH = 68  # Text width excluding line number prefix

    @classmethod
    def format_page(
        cls,
        lines_on_page: List[str],
        page_number: int,
        total_pages: Optional[int] = None,
        running_header: str = "",
    ) -> str:
        """Renders a single 28-line page with running header and footer."""
        out_lines: List[str] = []

        if running_header:
            out_lines.append(f"    {running_header[:70]}")
            out_lines.append(f"    {'='*70}")

        for line_no in range(1, cls.LINES_PER_PAGE + 1):
            idx = line_no - 1
            content = lines_on_page[idx] if idx < len(lines_on_page) else ""
            out_lines.append(f"{line_no:2d}  {content}")

        # Page footer
        page_str = f"Page {page_number} of {total_pages}" if total_pages else f"Page {page_number}"
        out_lines.append(f"    {'-'*70}")
        out_lines.append(f"    {page_str.center(70)}")
        out_lines.append("")

        return "\n".join(out_lines)

    @classmethod
    def paginate_document(
        cls,
        paragraphs: List[str],
        running_header: str = "",
    ) -> str:
        """
        Takes raw paragraphs, wraps them to LINE_WIDTH, chunks them into 28-line pages,
        and renders the full paginated legal pleading paper document.
        """
        all_wrapped_lines: List[str] = []

        for p in paragraphs:
            p_clean = p.strip()
            if not p_clean:
                all_wrapped_lines.append("")
                continue

            # Support explicit line breaks within paragraph
            sub_lines = p_clean.split("\n")
            for sl in sub_lines:
                if not sl.strip():
                    all_wrapped_lines.append("")
                else:
                    wrapped = textwrap.wrap(sl, width=cls.LINE_WIDTH)
                    all_wrapped_lines.extend(wrapped)

        # Chunk into 28-line pages
        pages: List[List[str]] = []
        for i in range(0, len(all_wrapped_lines), cls.LINES_PER_PAGE):
            pages.append(all_wrapped_lines[i : i + cls.LINES_PER_PAGE])

        if not pages:
            pages = [[""]]

        total_pages = len(pages)
        rendered_pages: List[str] = []

        for p_idx, p_lines in enumerate(pages, start=1):
            rendered_pages.append(
                cls.format_page(
                    lines_on_page=p_lines,
                    page_number=p_idx,
                    total_pages=total_pages,
                    running_header=running_header,
                )
            )

        return "\n\f\n".join(rendered_pages)  # Form feed separated pages
