#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _attach_sibling_legal() -> bool:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[2] / "legal-forensics" / "scripts",
        here.parents[1] / "legal-forensics" / "scripts",
    ]
    for cand in candidates:
        if (cand / "legal_sdk").is_dir() and str(cand) not in sys.path:
            sys.path.insert(0, str(cand))
    try:
        __import__("legal_sdk")
        return True
    except ImportError:
        return False


def _dual_hash(fpath: Path) -> dict[str, Any]:
    h256 = hashlib.sha256()
    h512 = hashlib.sha512()
    size = 0
    with fpath.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            size += len(chunk)
            h256.update(chunk)
            h512.update(chunk)
    return {
        "file": str(fpath.resolve()),
        "name": fpath.name,
        "bytes": size,
        "sha256": h256.hexdigest(),
        "sha512": h512.hexdigest(),
        "certified_at_utc": datetime.now(timezone.utc).isoformat(),
        "standard": "FRE 902(13)/(14) + 28 U.S.C. 1746",
    }


def cmd_fre902(args: argparse.Namespace) -> int:
    if _attach_sibling_legal():
        from legal_sdk.cli import main as legal_main
        return int(legal_main(["fre902", *args.files, "--case", args.case, "--json"]))
    entries = [_dual_hash(Path(p)) for p in args.files]
    manifest = {"case_id": args.case, "count": len(entries), "entries": entries}
    print(json.dumps(manifest, indent=2))
    return 0


def cmd_delegate(subcmd: str, extra: list[str]) -> int:
    if not _attach_sibling_legal():
        print(json.dumps({"error": f"legal_sdk not found for subcommand '{subcmd}'"}))
        return 1
    from legal_sdk.cli import main as legal_main
    return int(legal_main([subcmd, *extra]))


DELEGATED_COMMANDS = {
    "assertion-audit": "Audit filings against Legal Assertion Doctrine",
    "citations": "Extract and verify legal citations and dockets",
    "damages": "Calculate economic, statutory treble, and interest damages",
    "docket-audit": "Audit court docket JSON for gaps and timing inversions",
    "bates": "Allocate sequential Bates ranges",
    "pleading": "Generate 28-line legal pleading layout",
    "info": "Show full legal_sdk capability summary",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex-legal-suite", description="Portable FRE 902 forensics, assertion audit, citations, damages, and docket audit")
    sub = parser.add_subparsers(dest="command", required=True)

    p_fre = sub.add_parser("fre902", help="Generate FRE 902(13)/(14) dual-hash manifest")
    p_fre.add_argument("files", nargs="+")
    p_fre.add_argument("--case", default="FEDERAL-CIVIL-ACTION")
    p_fre.set_defaults(func=cmd_fre902)

    for name, help_text in DELEGATED_COMMANDS.items():
        sub.add_parser(name, add_help=False, help=help_text)
    return parser


def main(argv: list[str] | None = None) -> int:
    raw_args = sys.argv[1:] if argv is None else list(argv)
    if raw_args and raw_args[0] in DELEGATED_COMMANDS:
        return cmd_delegate(raw_args[0], raw_args[1:])
    parser = build_parser()
    args = parser.parse_args(raw_args)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
