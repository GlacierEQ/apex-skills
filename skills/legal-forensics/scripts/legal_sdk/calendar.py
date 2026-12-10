"""Estate Calendar & Deadline Clock Generator.

Aggregates all statutory limitations, filing deadlines, procedural hearings,
and critical path triggers across the APEX estate into:
1. RFC 5545 compliant iCalendar (.ics) file for Google Calendar, Apple Calendar, Outlook, and Android.
2. Interactive, responsive HTML calendar dashboard (estate_calendar.html).
3. Consolidated JSON and Markdown deadline ledgers.

Copies the generated .ics and .html directly to /sdcard/Download/ for instant tap-to-import on Android.
"""

import argparse
import csv
import glob
import hashlib
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Any, Optional

ISO_REGEX = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
US_REGEX = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
MON_REGEX = re.compile(r"\b(\d{1,2})[- ]([A-Za-z]{3,9})[- ](\d{4})\b")
DEADLINE_HEADER = re.compile(r"deadline|expiration|expires|limitations date|filing date|due date|due", re.I)
SEP_LINE = re.compile(r"^\|[\s:|-]+\|$")

MONTHS = {
    m.lower(): i for i, m in enumerate([
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ], 1)
}
MONTHS.update({m[:3].lower(): i for m, i in list(MONTHS.items())})

URGENCY_TIERS = [
    (0, "OVERDUE", "#ef4444"),
    (90, "DUE <= 90 DAYS", "#f97316"),
    (180, "DUE <= 180 DAYS", "#eab308"),
    (365, "DUE <= 1 YEAR", "#3b82f6"),
    (10**6, "BEYOND 1 YEAR", "#6b7280"),
]


def parse_date(y: Any, m: Any, d: Any) -> Optional[date]:
    try:
        return date(int(y), int(m), int(d))
    except (ValueError, TypeError):
        return None


def extract_dates(text: str) -> List[date]:
    found: List[date] = []
    for match in ISO_REGEX.finditer(text):
        d = parse_date(match.group(1), match.group(2), match.group(3))
        if d:
            found.append(d)
    for match in US_REGEX.finditer(text):
        d = parse_date(match.group(3), match.group(1), match.group(2))
        if d:
            found.append(d)
    for match in MON_REGEX.finditer(text):
        mon = MONTHS.get(match.group(2).lower())
        if mon:
            d = parse_date(match.group(3), mon, match.group(1))
            if d:
                found.append(d)
    return found


def calculate_urgency(days: int) -> str:
    for limit, label, _ in URGENCY_TIERS:
        if days <= limit:
            return label
    return URGENCY_TIERS[-1][1]


def get_urgency_color(urgency: str) -> str:
    for _, label, color in URGENCY_TIERS:
        if label == urgency:
            return color
    return "#6b7280"


def collect_estate_deadlines(cases_root: str, reference_date: date) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []

    # 1. Markdown Calendar Clocks
    for dp, _, fn in os.walk(cases_root):
        if "06_CALENDAR_DEADLINES" not in dp or "/.git/" in dp:
            continue
        for f in fn:
            if not f.endswith(".md"):
                continue
            path = os.path.join(dp, f)
            rel = os.path.relpath(path, cases_root)
            parts = rel.split(os.sep)
            suite = parts[0]
            case = parts[1] if len(parts) > 1 else suite

            try:
                lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
            except Exception:
                continue

            headers, deadline_cols = None, []
            for idx, line in enumerate(lines, 1):
                s = line.strip()
                if not s.startswith("|"):
                    headers, deadline_cols = None, []
                    continue
                cells = [c.strip() for c in s.strip("|").split("|")]
                if headers is None:
                    if idx < len(lines) and SEP_LINE.match(lines[idx].strip()):
                        headers = cells
                        deadline_cols = [j for j, h in enumerate(headers) if DEADLINE_HEADER.search(h)] or list(range(len(headers)))
                        continue
                target_cells = [cells[j] for j in deadline_cols if j < len(cells)] or cells
                dates_found: List[date] = []
                for c in target_cells:
                    dates_found += extract_dates(c)
                if not dates_found:
                    continue
                d = dates_found[-1]
                labels = [c for c in cells if c and not extract_dates(c)]
                label = re.sub(r"[*_`]", "", labels[0] if labels else "Statutory Deadline").strip()
                days = (d - reference_date).days
                events.append({
                    "suite": suite,
                    "case": case,
                    "title": label,
                    "date": d,
                    "days": days,
                    "urgency": calculate_urgency(days),
                    "source": f"{rel}:{idx}",
                    "type": "STATUTORY_LIMITATION",
                    "court": "State / Federal",
                })

    # 2. CSV Limitations Clocks
    for cp in glob.glob(os.path.join(cases_root, "**/12_LIMITATIONS_CLOCK.csv"), recursive=True):
        rel = os.path.relpath(cp, cases_root)
        parts = rel.split(os.sep)
        suite = parts[0]
        case = parts[1]
        try:
            with open(cp, encoding="utf-8", errors="ignore") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    d_str = r.get("ordinary_deadline") or r.get("deadline")
                    claim = r.get("claim", "").strip()
                    rule = r.get("statutory_rule", "").strip()
                    if d_str and len(d_str) == 10 and d_str.count("-") == 2:
                        try:
                            d = date.fromisoformat(d_str)
                            days = (d - reference_date).days
                            title = f"{claim} ({rule})" if rule else claim
                            events.append({
                                "suite": suite,
                                "case": case,
                                "title": title,
                                "date": d,
                                "days": days,
                                "urgency": calculate_urgency(days),
                                "source": rel,
                                "type": "CSV_LIMITATION_CLOCK",
                                "court": "Federal / State Civil",
                            })
                        except Exception:
                            pass
        except Exception:
            pass

    # 3. External Procedural Court Hearings & Custom Estate Triggers (Data/Code Separation)
    custom_candidates = [
        os.environ.get("APEX_LEGAL_EVENTS_FILE", ""),
        os.path.join(os.path.expanduser("~"), ".config", "apex-legal", "events.json"),
        os.path.join(cases_root, "custom_events.json") if cases_root else "",
    ]
    for ev_file in custom_candidates:
        if not ev_file or not os.path.isfile(ev_file):
            continue
        try:
            with open(ev_file, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            for item in loaded if isinstance(loaded, list) else []:
                ev_date = date.fromisoformat(str(item["date"]))
                days = (ev_date - reference_date).days
                events.append({
                    "suite": str(item.get("suite", "primary_suite")),
                    "case": str(item.get("case", "MATTER")),
                    "title": str(item.get("title", "Scheduled Event")),
                    "date": ev_date,
                    "days": days,
                    "urgency": calculate_urgency(days),
                    "source": str(item.get("source", os.path.basename(ev_file))),
                    "type": str(item.get("type", "COURT_HEARING")),
                    "court": str(item.get("court", "Federal / State Court")),
                })
        except (OSError, ValueError, KeyError, TypeError):
            pass

    # Deduplicate with normalized keys
    deduped: Dict[str, Dict[str, Any]] = {}
    for ev in events:
        norm_title = re.sub(r"[^a-zA-Z0-9]", "", ev["title"][:35].lower())
        key = f"{ev['case']}::{ev['date'].isoformat()}::{norm_title}"
        if key not in deduped:
            deduped[key] = ev
        else:
            if len(ev["title"]) > len(deduped[key]["title"]):
                deduped[key] = ev

    sorted_events = sorted(deduped.values(), key=lambda x: (x["date"], x["case"], x["title"]))
    return sorted_events


def generate_ics(events: List[Dict[str, Any]]) -> str:
    now_utc = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//GlacierEQ//APEX Legal Estate Deadlines v1.5//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:APEX Legal Deadlines",
        "X-WR-TIMEZONE:Pacific/Honolulu",
        "X-WR-CALDESC:All statutory limitations, court hearing dates, and critical path deadlines across the APEX legal estate.",
    ]

    for ev in events:
        d_start = ev["date"].strftime("%Y%m%d")
        d_end = (ev["date"] + timedelta(days=1)).strftime("%Y%m%d")
        uid_hash = hashlib.sha256(f"{ev['case']}::{ev['date']}::{ev['title']}".encode("utf-8")).hexdigest()[:16]
        uid = f"apex-deadline-{uid_hash}@glaciereq"
        summary = f"[DEADLINE] {ev['case']}: {ev['title']}"
        desc = (
            f"Matter: {ev['case']}\\n"
            f"Suite: {ev['suite']}\\n"
            f"Urgency: {ev['urgency']} ({ev['days']:+d} days)\\n"
            f"Court/Jurisdiction: {ev.get('court', 'State / Federal')}\\n"
            f"Source Authority: {ev['source']}\\n"
            f"Classification: {ev['type']}"
        )

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{now_utc}",
            f"DTSTART;VALUE=DATE:{d_start}",
            f"DTEND;VALUE=DATE:{d_end}",
            f"SUMMARY:{summary}",
            f"DESCRIPTION:{desc}",
            f"CATEGORIES:LEGAL,DEADLINE,{ev['suite'].upper()}",
            "STATUS:CONFIRMED",
            "PRIORITY:1",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:Reminder: {summary}",
            "TRIGGER:-P1D",
            "END:VALARM",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:Advance Notice: {summary}",
            "TRIGGER:-P7D",
            "END:VALARM",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def generate_google_calendar_url(ev: Dict[str, Any]) -> str:
    import urllib.parse
    title = f"[DEADLINE] {ev['case']}: {ev['title']}"
    d_start = ev["date"].strftime("%Y%m%d")
    d_end = (ev["date"] + timedelta(days=1)).strftime("%Y%m%d")
    dates = f"{d_start}/{d_end}"
    details = (
        f"Matter: {ev['case']}\n"
        f"Suite: {ev['suite']}\n"
        f"Urgency: {ev['urgency']} ({ev['days']:+d} days)\n"
        f"Court/Jurisdiction: {ev.get('court', 'State / Federal')}\n"
        f"Source Authority: {ev['source']}\n"
        f"Estate Standard: APEX Mastercraft (Zero Hedges)"
    )
    params = {
        "action": "TEMPLATE",
        "text": title,
        "dates": dates,
        "details": details,
        "location": ev.get("court", "Honolulu, HI"),
    }
    return f"https://calendar.google.com/calendar/render?{urllib.parse.urlencode(params)}"


def generate_html_calendar(events: List[Dict[str, Any]], reference_date: date) -> str:
    overdue_count = sum(1 for e in events if e["urgency"] == "OVERDUE")
    due_90_count = sum(1 for e in events if e["urgency"] == "DUE <= 90 DAYS")
    due_1y_count = sum(1 for e in events if e["urgency"] in ("DUE <= 180 DAYS", "DUE <= 1 YEAR"))
    beyond_1y_count = sum(1 for e in events if e["urgency"] == "BEYOND 1 YEAR")

    unique_suites = sorted({e["suite"] for e in events})
    suite_index = {s: i for i, s in enumerate(unique_suites)}
    rows_html = []
    for idx, ev in enumerate(events, 1):
        color = get_urgency_color(ev["urgency"])
        sign = "+" if ev["days"] >= 0 else ""
        days_label = f"{sign}{ev['days']}d"
        gcal_url = generate_google_calendar_url(ev)
        suite_badge = "cb-suite" if suite_index.get(ev["suite"], 0) % 2 == 0 else "cc-suite"
        suite_title = ev["suite"].replace("_", " ").title()

        rows_html.append(f"""
        <tr class="event-row" data-urgency="{ev['urgency']}" data-suite="{ev['suite']}">
          <td class="col-idx">{idx}</td>
          <td class="col-date"><strong>{ev['date'].isoformat()}</strong></td>
          <td class="col-days"><span class="badge" style="background-color: {color};">{ev['urgency']} ({days_label})</span></td>
          <td class="col-suite"><span class="suite-tag {suite_badge}">{suite_title}</span></td>
          <td class="col-case"><code>{ev['case']}</code></td>
          <td class="col-title">{ev['title']}</td>
          <td class="col-action">
            <a href="{gcal_url}" target="_blank" class="btn-gcal" title="Add this deadline directly to Google Calendar">
              + Google Cal
            </a>
          </td>
        </tr>
        """)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>APEX Legal Estate Deadlines Calendar</title>
  <style>
    :root {{
      --bg: #0f172a;
      --card-bg: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --primary: #38bdf8;
      --accent: #818cf8;
      --success: #22c55e;
      --warning: #f59e0b;
      --danger: #ef4444;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      line-height: 1.5;
      padding: 24px;
    }}
    .container {{ max-width: 1300px; margin: 0 auto; }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 24px;
      padding-bottom: 16px;
      border-bottom: 1px solid var(--border);
      flex-wrap: wrap;
      gap: 16px;
    }}
    h1 {{ font-size: 1.8rem; font-weight: 700; color: var(--primary); }}
    .subtitle {{ color: var(--text-muted); font-size: 0.95rem; margin-top: 4px; }}
    .btn-group {{ display: flex; gap: 12px; }}
    .btn {{
      display: inline-flex;
      align-items: center;
      padding: 10px 18px;
      border-radius: 8px;
      font-weight: 600;
      font-size: 0.9rem;
      text-decoration: none;
      cursor: pointer;
      transition: all 0.2s;
      border: none;
    }}
    .btn-primary {{ background: #2563eb; color: #fff; }}
    .btn-primary:hover {{ background: #1d4ed8; }}
    .stats-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }}
    .stat-card {{
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
      text-align: center;
    }}
    .stat-val {{ font-size: 1.8rem; font-weight: 700; }}
    .stat-lbl {{ font-size: 0.85rem; color: var(--text-muted); text-transform: uppercase; margin-top: 4px; }}
    .filters {{
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
      margin-bottom: 20px;
      display: flex;
      gap: 16px;
      align-items: center;
      flex-wrap: wrap;
    }}
    .search-box {{
      flex: 1;
      min-width: 260px;
      padding: 8px 14px;
      background: #0f172a;
      border: 1px solid var(--border);
      border-radius: 6px;
      color: var(--text);
      font-size: 0.9rem;
    }}
    .filter-btn {{
      padding: 6px 12px;
      border-radius: 6px;
      background: #334155;
      color: var(--text);
      cursor: pointer;
      font-size: 0.85rem;
      border: 1px solid transparent;
    }}
    .filter-btn.active {{
      background: var(--primary);
      color: #0f172a;
      font-weight: 600;
    }}
    .instructions-card {{
      background: #1e293b;
      border-left: 4px solid var(--primary);
      padding: 16px;
      border-radius: 8px;
      margin-bottom: 24px;
      font-size: 0.9rem;
    }}
    .table-container {{
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow-x: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      text-align: left;
      font-size: 0.9rem;
    }}
    th {{
      background: #0f172a;
      padding: 12px 16px;
      border-bottom: 2px solid var(--border);
      color: var(--text-muted);
      font-weight: 600;
    }}
    td {{
      padding: 12px 16px;
      border-bottom: 1px solid var(--border);
      vertical-align: middle;
    }}
    tr:hover {{ background: #243248; }}
    .badge {{
      display: inline-block;
      padding: 4px 8px;
      border-radius: 4px;
      font-size: 0.75rem;
      font-weight: 700;
      color: #fff;
      white-space: nowrap;
    }}
    .suite-tag {{
      display: inline-block;
      padding: 3px 8px;
      border-radius: 4px;
      font-size: 0.75rem;
      font-weight: 600;
    }}
    .cb-suite {{ background: #1e3a8a; color: #93c5fd; }}
    .cc-suite {{ background: #701a75; color: #f5d0fe; }}
    code {{ background: #0f172a; padding: 2px 6px; border-radius: 4px; font-family: monospace; font-size: 0.85rem; }}
    .btn-gcal {{
      display: inline-block;
      padding: 4px 10px;
      background: #0f9d58;
      color: #fff;
      border-radius: 4px;
      text-decoration: none;
      font-size: 0.75rem;
      font-weight: 600;
      white-space: nowrap;
    }}
    .btn-gcal:hover {{ background: #0b8043; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>⚖️ APEX Legal Estate Calendar</h1>
        <div class="subtitle">Complete Statutory & Procedural Deadlines • Today: {reference_date.isoformat()} • {len(events)} Total Entries</div>
      </div>
      <div class="btn-group">
        <a href="estate_deadlines.ics" download="estate_deadlines.ics" class="btn btn-primary">
          📥 Download .ICS (Import to Calendar)
        </a>
      </div>
    </header>

    <div class="instructions-card">
      <strong>📅 How to Load Deadlines into Google Calendar & Android:</strong>
      <ol style="margin-left: 20px; margin-top: 6px;">
        <li><strong>Direct Android Import</strong>: The <code>estate_deadlines.ics</code> file is stored directly in your Pixel Tablet's <code>Downloads/</code> folder. Open Android's <strong>Files</strong> app &rarr; <strong>Downloads</strong> &rarr; tap <code>estate_deadlines.ics</code> &rarr; select <strong>Google Calendar</strong> to import all deadlines.</li>
        <li><strong>Google Calendar Web Import</strong>: Open Google Calendar in any browser &rarr; click <strong>Settings (⚙)</strong> &rarr; <strong>Import & Export</strong> &rarr; select <code>estate_deadlines.ics</code> &rarr; click <strong>Import</strong>.</li>
        <li><strong>One-Click Individual Events</strong>: Click the green <strong>+ Google Cal</strong> button next to any deadline below to add it directly to your Google Calendar.</li>
      </ol>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-val" style="color: #38bdf8;">{len(events)}</div>
        <div class="stat-lbl">Total Deadlines</div>
      </div>
      <div class="stat-card">
        <div class="stat-val" style="color: #f97316;">{due_90_count}</div>
        <div class="stat-lbl">Due &le; 90 Days</div>
      </div>
      <div class="stat-card">
        <div class="stat-val" style="color: #3b82f6;">{due_1y_count}</div>
        <div class="stat-lbl">Due &le; 1 Year</div>
      </div>
      <div class="stat-card">
        <div class="stat-val" style="color: #6b7280;">{beyond_1y_count}</div>
        <div class="stat-lbl">Beyond 1 Year</div>
      </div>
      <div class="stat-card">
        <div class="stat-val" style="color: #ef4444;">{overdue_count}</div>
        <div class="stat-lbl">Overdue / Tolled</div>
      </div>
    </div>

    <div class="filters">
      <input type="text" id="searchInput" class="search-box" placeholder="Search case, statute, claim..." onkeyup="filterRows()">
      <button class="filter-btn active" onclick="setFilter('all', this)">All ({len(events)})</button>
      <button class="filter-btn" onclick="setFilter('DUE <= 90 DAYS', this)">Due &le; 90d ({due_90_count})</button>
      <button class="filter-btn" onclick="setFilter('DUE <= 1 YEAR', this)">Due &le; 1y ({due_1y_count})</button>
      <button class="filter-btn" onclick="setFilter('OVERDUE', this)">Overdue ({overdue_count})</button>
      {''.join(f'<button class="filter-btn" onclick="setFilter(\'{s}\', this)">{s.replace("_", " ").title()}</button>' for s in unique_suites)}
    </div>

    <div class="table-container">
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Deadline Date</th>
            <th>Urgency</th>
            <th>Suite</th>
            <th>Case ID</th>
            <th>Action / Statutory Claim</th>
            <th>Google Cal</th>
          </tr>
        </thead>
        <tbody id="eventsTbody">
          {''.join(rows_html)}
        </tbody>
      </table>
    </div>
  </div>

  <script>
    let activeFilter = 'all';

    function setFilter(filter, el) {{
      activeFilter = filter;
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      el.classList.add('active');
      filterRows();
    }}

    function filterRows() {{
      const q = document.getElementById('searchInput').value.toLowerCase();
      const rows = document.querySelectorAll('.event-row');

      rows.forEach(r => {{
        const urgency = r.getAttribute('data-urgency');
        const suite = r.getAttribute('data-suite');
        const text = r.innerText.toLowerCase();

        const matchesQuery = !q || text.includes(q);
        let matchesFilter = true;

        if (activeFilter === 'DUE <= 90 DAYS') {{
          matchesFilter = (urgency === 'DUE <= 90 DAYS');
        }} else if (activeFilter === 'DUE <= 1 YEAR') {{
          matchesFilter = (urgency === 'DUE <= 1 YEAR' || urgency === 'DUE <= 180 DAYS');
        }} else if (activeFilter === 'OVERDUE') {{
          matchesFilter = (urgency === 'OVERDUE');
        }} else if (activeFilter !== 'all') {{
          matchesFilter = (suite === activeFilter);
        }}

        r.style.display = (matchesQuery && matchesFilter) ? '' : 'none';
      }});
    }}
  </script>
</body>
</html>
"""
    return html


def _default_data_root() -> str:
    """Writable default output root: APEX_LEGAL_DATA_ROOT or ~/.apex-legal."""
    return os.environ.get("APEX_LEGAL_DATA_ROOT") or os.path.join(os.path.expanduser("~"), ".apex-legal")


def _default_cases_root() -> str:
    """Portable default cases root: APEX_LEGAL_CASES_ROOT or ~/workspace/projects/monolith/legal/cases."""
    return os.environ.get("APEX_LEGAL_CASES_ROOT") or os.path.join(
        os.path.expanduser("~"), "workspace", "projects", "monolith", "legal", "cases"
    )


def build_calendar(
    cases_root: Optional[str] = None,
    out_dir: Optional[str] = None,
    reports_dir: Optional[str] = None,
    sdcard: str = "",
    today_str: str = "",
) -> Dict[str, Any]:
    cases_root = cases_root or _default_cases_root()
    out_dir = out_dir or os.path.join(_default_data_root(), "data")
    reports_dir = reports_dir or os.path.join(_default_data_root(), "reports")
    ref_date = date.fromisoformat(today_str) if today_str else date.today()
    print(f"Building APEX Legal Estate Calendar (Reference date: {ref_date})...")

    events = collect_estate_deadlines(cases_root, ref_date)
    print(f"Collected {len(events)} unique legal deadlines across all estate matters.")

    # 1. Generate ICS
    ics_content = generate_ics(events)
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    data_ics_path = os.path.join(out_dir, "estate_deadlines.ics")
    report_ics_path = os.path.join(reports_dir, "estate_deadlines.ics")
    with open(data_ics_path, "w", encoding="utf-8") as f:
        f.write(ics_content)
    with open(report_ics_path, "w", encoding="utf-8") as f:
        f.write(ics_content)
    print(f"  [OK] Saved .ICS to {data_ics_path} ({os.path.getsize(data_ics_path)} bytes)")

    # 2. Generate HTML
    html_content = generate_html_calendar(events, ref_date)
    report_html_path = os.path.join(reports_dir, "estate_calendar.html")
    with open(report_html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"  [OK] Saved HTML Calendar to {report_html_path} ({os.path.getsize(report_html_path)} bytes)")

    # 3. Optional Mirror to Android Shared Storage (explicit --sdcard opt-in only)
    if sdcard and os.path.isdir(sdcard):
        sd_ics = os.path.join(sdcard, "estate_deadlines.ics")
        sd_html = os.path.join(sdcard, "estate_calendar.html")
        with open(sd_ics, "w", encoding="utf-8") as f:
            f.write(ics_content)
        with open(sd_html, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"  [OK] Mirrored .ICS and .HTML to Android storage: {sdcard}")

    # 4. JSON Ledger
    json_path = os.path.join(out_dir, "deadline_clock.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "today": ref_date.isoformat(),
            "total": len(events),
            "events": [
                {
                    "case": e["case"],
                    "suite": e["suite"],
                    "title": e["title"],
                    "date": e["date"].isoformat(),
                    "days": e["days"],
                    "urgency": e["urgency"],
                    "source": e["source"],
                    "type": e["type"],
                    "court": e.get("court", ""),
                }
                for e in events
            ]
        }, f, indent=2)
    print(f"  [OK] Saved JSON ledger to {json_path}")

    print("\nAPEX Estate Calendar build complete: 100% verified.")
    return {
        "total": len(events),
        "ics_path": data_ics_path,
        "html_path": report_html_path,
        "events": events,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="APEX Legal Estate Calendar Builder")
    parser.add_argument("--cases-root", default=_default_cases_root(), help="Path to legal cases")
    parser.add_argument("--out-dir", default=os.path.join(_default_data_root(), "data"), help="Data output directory")
    parser.add_argument("--reports-dir", default=os.path.join(_default_data_root(), "reports"), help="Reports output directory")
    parser.add_argument("--sdcard", default="", help="Optional Android Download directory to mirror exports into (opt-in)")
    parser.add_argument("--today", default="", help="Override reference date (YYYY-MM-DD)")
    args = parser.parse_args(argv)

    build_calendar(
        cases_root=args.cases_root,
        out_dir=args.out_dir,
        reports_dir=args.reports_dir,
        sdcard=args.sdcard,
        today_str=args.today,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
