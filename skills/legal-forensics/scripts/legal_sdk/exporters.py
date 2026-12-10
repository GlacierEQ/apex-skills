"""Legal Document Exporters: HTML, Markdown, and 28-Line Numbered Legal Paper.

Produces court-admissible formatting with exact legal margins,
line numbering (1-28), formal typography, and print-ready CSS styling.
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import List, Optional, Union

_FOOTER_RE = re.compile(r"^Page \d+( of \d+)?$")


class LegalDocumentExporter:
    """Exports structured pleadings into court-compliant formats."""

    CSS_PLEADING_STYLE = """
    <style>
      @page {
        size: letter portrait;
        margin: 1in;
      }
      body {
        font-family: "Courier New", Courier, monospace;
        font-size: 10pt;
        line-height: 2.0;
        margin: 0;
        padding: 0;
        color: #000;
      }
      .page-container {
        page-break-after: always;
        position: relative;
        min-height: 9.5in;
        box-sizing: border-box;
      }
      .running-header {
        text-align: center;
        border-bottom: 1px solid #333;
        margin-bottom: 12pt;
        font-weight: bold;
        line-height: 1.2;
      }
      .pleading-table {
        width: 100%;
        border-collapse: collapse;
      }
      .line-num {
        width: 30pt;
        text-align: right;
        padding-right: 15pt;
        user-select: none;
        color: #555;
        border-right: 1px solid #000;
        vertical-align: top;
      }
      .line-content {
        padding-left: 15pt;
        white-space: pre-wrap;
        word-wrap: break-word;
        vertical-align: top;
      }
      .running-footer {
        position: absolute;
        bottom: 0;
        width: 100%;
        text-align: center;
        border-top: 1px solid #ccc;
        padding-top: 6pt;
        font-size: 9pt;
      }
    </style>
    """

    @classmethod
    def export_html(
        cls,
        document_text_28_lines: str,
        title: str = "Court Pleading",
        output_path: Optional[Union[str, Path]] = None,
    ) -> str:
        """Renders 28-line numbered legal paper document into clean printable HTML."""
        pages = document_text_28_lines.split("\f")
        html_pages: List[str] = []

        for p_idx, page in enumerate(pages, start=1):
            lines = [ln for ln in page.strip().splitlines() if ln.strip()]
            header_text = ""
            rows: List[str] = []
            footer_text = f"Page {p_idx} of {len(pages)}"

            for ln in lines:
                if ln.startswith("    ") and "=" in ln:
                    continue
                if ln.startswith("    ") and _FOOTER_RE.match(ln.strip()):
                    footer_text = ln.strip()
                    continue
                if ln.startswith("    "):
                    header_text = ln.strip()
                    continue

                # Parse line number and text
                parts = ln.split("  ", 1)
                num = parts[0].strip() if len(parts) > 0 else ""
                content = parts[1] if len(parts) > 1 else ""
                rows.append(
                    f"<tr><td class='line-num'>{num}</td><td class='line-content'>{html.escape(content)}</td></tr>"
                )

            page_html = f"""
            <div class="page-container">
              <div class="running-header">{html.escape(header_text)}</div>
              <table class="pleading-table">
                <tbody>
                  {''.join(rows)}
                </tbody>
              </table>
              <div class="running-footer">{html.escape(footer_text)}</div>
            </div>
            """
            html_pages.append(page_html)

        full_doc = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>{html.escape(title)}</title>
  {cls.CSS_PLEADING_STYLE}
</head>
<body>
  {''.join(html_pages)}
</body>
</html>
"""
        if output_path:
            out = Path(output_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(full_doc, encoding="utf-8")
        return full_doc
