"""Command-Line Interface for the APEX Legal SDK (apex-legal)."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

from legal_sdk import (
    BatesEngine,
    CloudEvidenceIngester,
    CloudStorageManager,
    CourtRecordAuditor,
    DamagesCalculator,
    FidelityInvariantChecker,
    FRE902Engine,
    JudicialDisqualificationClaim,
    JudicialImmunityPiercingClaim,
    LegalAssertionEngine,
    LegalCitationExtractor,
    PleadingAssembler,
    RedactionAuditor,
    VoidOrderClaim,
    WritOfMandamusPetition,
    __version__,
)


def cmd_fre902(args: argparse.Namespace) -> int:
    """Generates an FRE 902 self-authenticating digital records manifest for given files."""
    files = [Path(f) for f in args.files]
    missing = [f for f in files if not f.is_file()]
    if missing:
        print(f"Error: Files not found: {missing}", file=sys.stderr)
        return 1

    items = []
    for idx, f in enumerate(files, start=1):
        item = FRE902Engine.create_evidence_item(
            item_id=f"EX-{idx:03d}",
            description=f"Electronic artifact: {f.name}",
            file_path=f,
            declarant_actor=args.declarant,
        )
        items.append(item)

    manifest = FRE902Engine.generate_manifest(
        case_identifier=args.case,
        declarant_name=args.declarant,
        declarant_title=args.title,
        exhibits=items,
    )

    if args.json:
        out = {
            "manifest_id": manifest.manifest_id,
            "case_identifier": manifest.case_identifier,
            "composite_sha256": manifest.overall_sha256,
            "generated_at": manifest.generated_at,
            "exhibits": [e.to_dict() for e in manifest.exhibits],
            "is_valid": manifest.is_valid,
        }
        print(json.dumps(out, indent=2))
    else:
        print(manifest.certification_text)
        print("EXHIBITS INCLUDED:")
        for ex in manifest.exhibits:
            print(f"  [{ex.item_id}] {ex.description} | SHA256: {ex.sha256} | Bytes: {ex.byte_size:,}")

    return 0


def cmd_fidelity(args: argparse.Namespace) -> int:
    """Validates legal operator fidelity contract and invariants."""
    p = Path(args.config)
    if not p.is_file():
        print(f"Error: Config file not found: {args.config}", file=sys.stderr)
        return 1

    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Error: Invalid JSON in {args.config}: {exc}", file=sys.stderr)
        return 1
    passed, errors, warnings = FidelityInvariantChecker.evaluate_invariants(data)

    res = {
        "ok": passed,
        "invariants_checked": len(FidelityInvariantChecker.get_required_invariant_keys()),
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(res, indent=2))
    return 0 if passed else 1


def cmd_bates(args: argparse.Namespace) -> int:
    """Allocates and formats Bates numbering ranges."""
    if args.pages < 1:
        print("Error: --pages must be >= 1", file=sys.stderr)
        return 2
    if args.padding < 1:
        print("Error: --padding must be >= 1", file=sys.stderr)
        return 2
    engine = BatesEngine(default_prefix=args.prefix, padding=args.padding)
    allocated = engine.allocate_range(page_count=args.pages, description=args.description)
    print(f"Allocated Bates Range: {allocated.format_range(args.padding)} ({allocated.total_pages} pages)")
    return 0


def cmd_damages(args: argparse.Namespace) -> int:
    """Calculates treble damages, prejudgment interest, and adverse exposure."""
    if args.economic < 0 or args.noneconomic < 0:
        print("Error: --economic and --noneconomic must be >= 0", file=sys.stderr)
        return 2
    if args.rate < 0:
        print("Error: --rate must be >= 0", file=sys.stderr)
        return 2
    calc = DamagesCalculator(matter_name=args.matter)
    calc.add_item(
        item_id="DMG-001",
        category="ECONOMIC",
        description="Direct Economic and Out-of-Pocket Losses",
        base_amount=args.economic,
        is_treble_eligible=args.treble,
        prejudgment_interest_eligible=args.interest,
        annual_interest_rate=args.rate,
        interest_start_date=args.start_date,
    )
    if args.noneconomic > 0:
        calc.add_item(
            item_id="DMG-002",
            category="NON_ECONOMIC",
            description="Constitutional Harm and General Damages",
            base_amount=args.noneconomic,
            is_treble_eligible=False,
        )

    summary = calc.compute_summary()
    if args.json:
        print(json.dumps({
            "matter": args.matter,
            "base_economic": summary.total_base_economic,
            "base_non_economic": summary.total_base_non_economic,
            "treble_addition": summary.total_trebled_additional,
            "prejudgment_interest": summary.total_prejudgment_interest,
            "grand_total_exposure": summary.grand_total_exposure,
        }, indent=2))
    else:
        print(calc.export_summary_table())

    return 0


def cmd_pleading(args: argparse.Namespace) -> int:
    """Generates official 28-line numbered pleading layout."""
    assembler = PleadingAssembler(
        court_name=args.court,
        case_no=args.case,
        document_title=args.title,
        plaintiffs=[args.plaintiff],
        defendants=[args.defendant],
    )
    assembler.add_section("Introduction", [
        f"COMES NOW Plaintiff {args.plaintiff}, proceeding pro se, and files this {args.title} against Defendant {args.defendant}.",
        "Plaintiff respectfully requests that this Honorable Court enter judgment and grant the relief demanded herein."
    ])
    assembler.add_relief("Award actual and compensatory damages in an amount to be proven at trial.")
    assembler.add_relief("Award statutory treble damages pursuant to applicable federal law.")
    assembler.add_relief("Award reasonable attorney fees and costs.")

    if args.raw_markdown:
        print(assembler.render_markdown())
    else:
        print(assembler.render_28_line_pleading())

    return 0


def cmd_cloud(args: argparse.Namespace) -> int:
    mgr = CloudStorageManager()
    action = args.cloud_action

    if action == "status":
        health = mgr.check_health()
        if args.json:
            print(json.dumps(health, indent=2))
        else:
            print("APEX Cloud Storage Status:")
            print(f"  rclone installed: {health['rclone_installed']} ({health['rclone_version']})")
            print(f"  Config path:      {health['config_path']} (exists: {health['config_exists']})")
            print(f"  Remotes count:    {health['configured_remotes_count']}")
            print(f"  Google Drive:     {'YES' if health['supports_google_drive'] else 'Not configured'}")
            print(f"  OneDrive:         {'YES' if health['supports_onedrive'] else 'Not configured'}")
            print(f"  Dropbox:          {'YES' if health['supports_dropbox'] else 'Not configured'}")
        return 0

    if action == "remotes":
        remotes = mgr.list_remotes()
        if args.json:
            print(json.dumps([{"name": r.name, "provider": r.provider.value} for r in remotes], indent=2))
        else:
            print(f"Configured Remotes ({len(remotes)}):")
            for r in remotes:
                print(f"  - {r.name}: [{r.provider.value}]")
        return 0

    if action == "list":
        if not args.remote_path:
            print("Error: remote_path required for list (e.g. gdrive:folder)", file=sys.stderr)
            return 1
        files = mgr.list_files(args.remote_path, recursive=args.recursive)
        if args.json:
            print(json.dumps(files, indent=2))
        else:
            print(f"Files in {args.remote_path} ({len(files)} items):")
            for f in files:
                kind = "DIR " if f.get("IsDir") else "FILE"
                print(f"  [{kind}] {f.get('Path', f.get('Name'))} ({f.get('Size', 0):,} bytes)")
        return 0

    if action == "ingest":
        if not args.remote_path:
            print("Error: remote_path required for ingest", file=sys.stderr)
            return 1
        ingester = CloudEvidenceIngester(cloud_manager=mgr, target_evidence_dir=args.target_dir)
        try:
            item = ingester.ingest_file(args.remote_path, case_id=args.case_id)
            if args.json:
                print(json.dumps({
                    "evidence_id": item.evidence_id,
                    "sha256": item.sha256_hash,
                    "sha512": item.sha512_hash,
                    "local_path": item.local_path,
                    "size": item.file_size_bytes,
                }, indent=2))
            else:
                print(f"Ingested {item.original_remote_path} -> {item.local_path}")
                print(f"  FRE 902 ID: {item.evidence_id}")
                print(f"  SHA-256:    {item.sha256_hash}")
                print(f"  SHA-512:    {item.sha512_hash}")
                print(f"  Size:       {item.file_size_bytes:,} bytes")
            return 0
        except Exception as e:
            print(f"Error ingesting {args.remote_path}: {e}", file=sys.stderr)
            return 1

    print(f"Error: Unknown cloud action: {action!r}", file=sys.stderr)
    return 1


def cmd_judicial(args: argparse.Namespace) -> int:
    action = args.judicial_action
    judge = args.judge
    grounds = args.grounds or []

    if action == "recusal":
        claim = JudicialDisqualificationClaim()
        affidavit = claim.generate_recusal_affidavit(
            affiant_name=args.affiant,
            case_caption=args.case,
            challenged_judge=judge,
            specific_grounds=grounds,
            exhibits=args.exhibits or [],
        )
        if args.json:
            print(json.dumps({
                "action": action,
                "judge": judge,
                "grounds": grounds,
                "affidavit_text": affidavit,
            }, indent=2))
        else:
            print(affidavit)
        return 0

    if action == "void-order":
        claim = VoidOrderClaim()
        motion = claim.generate_vacatur_motion(
            order_docket_no=args.docket_no or "Dkt-UNKNOWN",
            order_date=args.order_date or "2026-01-01",
            issuing_judge=judge,
            defect_grounds=grounds,
            exhibits=args.exhibits or [],
        )
        if args.json:
            print(json.dumps({
                "action": action,
                "judge": judge,
                "motion_text": motion,
            }, indent=2))
        else:
            print(motion)
        return 0

    if action == "immunity":
        claim = JudicialImmunityPiercingClaim()
        res = claim.analyze_immunity_exceptions(
            act_description="; ".join(grounds),
            has_subject_matter_jurisdiction=args.jurisdiction_present,
            is_judicial_act=args.is_judicial_act,
            relief_sought=args.relief,
            co_conspirators=args.co_conspirators or [],
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print("Judicial Immunity Exception Analysis:")
            print(f"  Immunity Defeated/Inapplicable: {res['immunity_defeated_or_inapplicable']}")
            print(f"  Complete Absence of Jurisdiction: {res['complete_absence_of_jurisdiction']}")
            print(f"  Non-Judicial / Administrative Act: {res['non_judicial_act']}")
            print(f"  Declaratory Relief Viable:        {res['declaratory_relief_available']}")
            print(f"  Co-Conspirators Liable:           {res['private_co_conspirators_liable']}")
            for r in res["reasons"]:
                print(f"  - {r}")
        return 0

    if action == "mandamus":
        claim = WritOfMandamusPetition()
        facts = {
            "NO_OTHER_ADEQUATE_MEANS": grounds[0] if len(grounds) > 0 else "No other adequate remedy available.",
            "IRREPARABLE_PREJUDICE": grounds[1] if len(grounds) > 1 else "Irreparable harm not correctable on appeal.",
            "CLEAR_ERROR_OF_LAW": grounds[2] if len(grounds) > 2 else "Clear legal error and usurpation of power.",
        }
        pet = claim.generate_mandamus_petition_summary(
            appellate_court=args.court or "United States Court of Appeals for the Ninth Circuit",
            lower_court=args.lower_court or "District Court",
            respondent_judge=judge,
            real_parties_in_interest=args.co_conspirators or [],
            requested_order=args.relief or "vacate void order",
            bauman_facts=facts,
        )
        if args.json:
            print(json.dumps({"action": action, "petition_text": pet}, indent=2))
        else:
            print(pet)
        return 0

    print(f"Error: Unknown judicial action {action!r}", file=sys.stderr)
    return 1


def cmd_assertion_audit(args: argparse.Namespace) -> int:
    engine = LegalAssertionEngine()
    if args.file:
        p = Path(args.file)
        if not p.is_file():
            print(f"Error: File not found: {args.file}", file=sys.stderr)
            return 1
        content = p.read_text(encoding="utf-8")
    elif args.text:
        content = args.text
    else:
        print("Error: Either --file or --text required", file=sys.stderr)
        return 2

    report = engine.audit_text(content)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    elif args.purged:
        print(report.purged_text)
    else:
        print("Legal Assertion Doctrine Audit:")
        print(f"  Assertion Index: {report.assertion_index:.3f} / 1.000")
        print(f"  Compliant:        {'YES' if report.is_compliant else 'NO'}")
        print(f"  Findings:         {len(report.findings)}")
        for f in report.findings:
            print(f"    Line {f.line_number}: [{f.category}] '{f.hedged_phrase}' -> Suggestion: '{f.suggested_assertion}'")
    return 0 if report.is_compliant else 1


def cmd_docket_audit(args: argparse.Namespace) -> int:
    p = Path(args.file)
    if not p.is_file():
        print(f"Error: File not found: {args.file}", file=sys.stderr)
        return 1
    try:
        entries = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Error: Invalid JSON: {exc}", file=sys.stderr)
        return 1

    auditor = CourtRecordAuditor()
    anomalies = auditor.audit_docket_entries(entries)
    if args.json:
        print(json.dumps([a.to_dict() for a in anomalies], indent=2))
    else:
        print(f"Court Docket Forensic Audit ({len(anomalies)} anomalies found):")
        for a in anomalies:
            print(f"  [{a.severity}] {a.anomaly_type.value} on {a.docket_no}: {a.description}")
    return 0 if len(anomalies) == 0 else 1


def cmd_info(args: argparse.Namespace) -> int:
    """Displays APEX Legal SDK system capabilities."""
    info = {
        "package": "apex-legal-sdk",
        "version": __version__,
        "subpackages": [
            "legal_sdk.fidelity",
            "legal_sdk.evidence",
            "legal_sdk.crosswalk",
            "legal_sdk.forensics",
            "legal_sdk.claims",
            "legal_sdk.crucible",
            "legal_sdk.pleadings",
            "legal_sdk.damages",
            "legal_sdk.cloud",
        ],
        "invariants_enforced": len(FidelityInvariantChecker.get_required_invariant_keys()),
        "capabilities": [
            "12-stage non-inverting accusation-to-proof pipeline",
            "FRE 902(13)/(14) cryptographic evidence certification",
            "Chain of custody ledger and FRCP 37(e) spoliation audit",
            "Bidirectional evidence-to-allegation crosswalk matrix",
            "Forensic second-by-second timeline and contradiction pincer",
            "Temporal impossibility detector (e.g. 39-second trap)",
            "Civil RICO (18 U.S.C. § 1962) statutory modeler with trebling",
            "Civil Rights (42 U.S.C. § 1983 & Monell) with qualified immunity defeat",
            "Computer Fraud and Abuse Act (18 U.S.C. § 1030) modeler",
            "Fraud Upon the Court & Void Order (FRCP 60(d)(3)) modeler",
            "FTCA / SF-95 administrative claim deadline tracker",
            "Deposition crucible sequence and perjury pincer dialectics",
            "Official 28-line numbered legal pleading paper generator",
            "Statutory treble damages and exposure calculator",
            "Multi-cloud storage integration (Google Drive, OneDrive, Dropbox)",
            "Direct cloud ESI evidence ingestion with dual-hash certification",
            "Forensic defective PDF redaction auditing (x-ray integration + stream inspection)",
            "Deterministic legal citation extraction and authority coverage audit (eyecite integration)",
            "Mandatory judicial disqualification and recusal modeler (28 U.S.C. §§ 144, 455)",
            "Void order mandatory vacatur modeler (FRCP 60(b)(4))",
            "Judicial immunity piercing engine (Stump, Mireles, Forrester, FCIA 1996, Dennis v. Sparks)",
            "Writ of Mandamus Bauman 5-factor analyzer (28 U.S.C. § 1651)",
            "Court record and docket tampering forensic auditor",
            "Legal Assertion Doctrine compliance and hedge-purging engine",
        ],
    }
    print(json.dumps(info, indent=2))
    return 0


def cmd_citations(args: argparse.Namespace) -> int:
    """Extracts and audits legal citations from files or inline text."""
    extractor = LegalCitationExtractor()
    reports = []
    for target in args.targets:
        p = Path(target)
        if p.is_file():
            reports.append(extractor.audit_file(p, required_citations=args.require))
        else:
            reports.append(
                extractor.audit_text(
                    target,
                    source_name="<inline>",
                    required_citations=args.require,
                )
            )

    if args.json:
        payload = reports[0].to_dict() if len(reports) == 1 else [r.to_dict() for r in reports]
        print(json.dumps(payload, indent=2))
    else:
        for r in reports:
            print(extractor.export_markdown_report(r))
            print()

    has_missing = any(bool(r.missing_required) for r in reports)
    return 1 if has_missing else 0


def cmd_redactions(args: argparse.Namespace) -> int:
    """Audits PDF or document files for defective redactions."""
    auditor = RedactionAuditor()
    reports = []
    for target in args.files:
        p = Path(target)
        if not p.is_file():
            print(f"Error: File not found: {target}", file=sys.stderr)
            return 1
        reports.append(auditor.audit_file(p))

    if args.json:
        payload = reports[0].to_dict() if len(reports) == 1 else [r.to_dict() for r in reports]
        print(json.dumps(payload, indent=2))
    else:
        for r in reports:
            print(auditor.export_markdown_report(r))
            print()

    return 0 if all(r.is_clean for r in reports) else 2


def cmd_calendar(args: argparse.Namespace) -> int:
    """Builds and exports the estate legal deadlines calendar."""
    from legal_sdk.calendar import _default_cases_root, _default_data_root, build_calendar
    data_root = _default_data_root()
    build_calendar(
        cases_root=getattr(args, "cases_root", None) or _default_cases_root(),
        out_dir=getattr(args, "out_dir", None) or os.path.join(data_root, "data"),
        reports_dir=getattr(args, "reports_dir", None) or os.path.join(data_root, "reports"),
        today_str=getattr(args, "today", "") or "",
    )
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="apex-legal",
        description="APEX Sovereign Legal Capability SDK CLI",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # fre902
    p_fre = subparsers.add_parser("fre902", help="Generate FRE 902(13)/(14) digital certification manifest")
    p_fre.add_argument("files", nargs="+", help="Files to hash and certify")
    p_fre.add_argument("--case", default="FEDERAL-CIVIL-ACTION", help="Case identifier")
    p_fre.add_argument("--declarant", default=os.environ.get("APEX_LEGAL_DECLARANT", "Forensic Custodian"), help="Declarant name")
    p_fre.add_argument("--title", default="Forensic Custodian / Operator", help="Declarant title")
    p_fre.add_argument("--json", action="store_true", help="Output JSON manifest")
    p_fre.set_defaults(func=cmd_fre902)

    # fidelity
    p_fid = subparsers.add_parser("fidelity", help="Validate legal operator fidelity contract")
    p_fid.add_argument("config", help="Path to fidelity contract JSON")
    p_fid.set_defaults(func=cmd_fidelity)

    # bates
    p_bat = subparsers.add_parser("bates", help="Allocate Bates stamp numbers")
    p_bat.add_argument("--pages", type=int, default=1, help="Number of pages")
    p_bat.add_argument("--prefix", default="PLTF", help="Bates prefix")
    p_bat.add_argument("--padding", type=int, default=6, help="Digit padding")
    p_bat.add_argument("--description", default="", help="Description of exhibit")
    p_bat.set_defaults(func=cmd_bates)

    # damages
    p_dmg = subparsers.add_parser("damages", help="Calculate damages and statutory trebling")
    p_dmg.add_argument("--economic", type=float, default=100000.0, help="Economic damages")
    p_dmg.add_argument("--noneconomic", type=float, default=0.0, help="Non-economic damages")
    p_dmg.add_argument("--treble", action="store_true", help="Apply 3x statutory trebling")
    p_dmg.add_argument("--interest", action="store_true", help="Calculate statutory prejudgment interest")
    p_dmg.add_argument("--rate", type=float, default=0.10, help="Annual interest rate")
    p_dmg.add_argument("--start-date", default=None, help="Interest start date (YYYY-MM-DD)")
    p_dmg.add_argument("--matter", default="Civil RICO & 1983 Action", help="Matter title")
    p_dmg.add_argument("--json", action="store_true", help="Output JSON summary")
    p_dmg.set_defaults(func=cmd_damages)

    # pleading
    p_pld = subparsers.add_parser("pleading", help="Generate 28-line legal pleading paper")
    p_pld.add_argument("--court", default="United States District Court for the District of Hawaii", help="Court name")
    p_pld.add_argument("--case", default="1:26-cv-00100", help="Case number")
    p_pld.add_argument("--title", default="Complaint for Civil RICO and Constitutional Violations", help="Title")
    p_pld.add_argument("--plaintiff", default=os.environ.get("APEX_LEGAL_PLAINTIFF", "Plaintiff"), help="Plaintiff name")
    p_pld.add_argument("--defendant", default=os.environ.get("APEX_LEGAL_DEFENDANT", "Defendant, et al."), help="Defendant name")
    p_pld.add_argument("--raw-markdown", action="store_true", help="Output raw markdown instead of 28-line format")
    p_pld.set_defaults(func=cmd_pleading)

    # cloud
    p_cld = subparsers.add_parser("cloud", help="Multi-cloud storage operations (Google Drive, OneDrive, Dropbox)")
    p_cld.add_argument("cloud_action", choices=["status", "remotes", "list", "ingest"], help="Cloud action")
    p_cld.add_argument("remote_path", nargs="?", default="", help="Remote path (e.g. gdrive:folder or onedrive:file.pdf)")
    p_cld.add_argument("--recursive", action="store_true", help="List files recursively")
    p_cld.add_argument("--target-dir", default=None, help="Local target directory for ingested evidence")
    p_cld.add_argument("--case-id", default=os.environ.get("APEX_DEFAULT_CASE_ID", "CASE-DEFAULT-0000000"), help="Case identifier")
    p_cld.add_argument("--json", action="store_true", help="Output JSON formatted response")
    p_cld.set_defaults(func=cmd_cloud)

    # judicial
    p_jud = subparsers.add_parser("judicial", help="Evaluate judicial misconduct, void orders, recusal, and mandamus")
    p_jud.add_argument("judicial_action", choices=["recusal", "void-order", "immunity", "mandamus"], help="Judicial action")
    p_jud.add_argument("--judge", default="Challenged Judicial Officer", help="Target judge or judicial officer name")
    p_jud.add_argument("--grounds", nargs="*", default=[], help="Specific factual grounds or elements")
    p_jud.add_argument("--case", default="CASE-REDACTED-0000000", help="Case caption or number")
    p_jud.add_argument("--affiant", default=os.environ.get("APEX_LEGAL_AFFIANT", "Affiant"), help="Affiant name for affidavit")
    p_jud.add_argument("--docket-no", default="Dkt-UNKNOWN", help="Contested docket number")
    p_jud.add_argument("--order-date", default="2026-01-01", help="Date of challenged order")
    p_jud.add_argument("--jurisdiction-present", action="store_true", help="Flag if subject-matter jurisdiction was present")
    p_jud.add_argument("--is-judicial-act", action="store_true", help="Flag if action was a judicial act rather than administrative")
    p_jud.add_argument("--relief", default="declaratory relief and fee recovery", help="Relief sought")
    p_jud.add_argument("--co-conspirators", nargs="*", default=[], help="Private co-conspirators")
    p_jud.add_argument("--court", default="United States Court of Appeals for the Ninth Circuit", help="Appellate court")
    p_jud.add_argument("--lower-court", default="Family Court of the First Circuit, State of Hawaii", help="Lower court")
    p_jud.add_argument("--exhibits", nargs="*", default=[], help="Exhibit identifiers")
    p_jud.add_argument("--json", action="store_true", help="Output JSON format")
    p_jud.set_defaults(func=cmd_judicial)

    # assertion-audit
    p_ass = subparsers.add_parser("assertion-audit", help="Audit text against the Legal Assertion Doctrine")
    p_ass.add_argument("--file", default="", help="Path to text file to audit")
    p_ass.add_argument("--text", default="", help="Raw text to audit")
    p_ass.add_argument("--purged", action="store_true", help="Output unhedged purged text")
    p_ass.add_argument("--json", action="store_true", help="Output JSON report")
    p_ass.set_defaults(func=cmd_assertion_audit)

    # docket-audit
    p_dok = subparsers.add_parser("docket-audit", help="Forensic audit of court docket entries")
    p_dok.add_argument("file", help="Path to JSON file containing docket entries")
    p_dok.add_argument("--json", action="store_true", help="Output JSON anomalies")
    p_dok.set_defaults(func=cmd_docket_audit)

    # info
    p_inf = subparsers.add_parser("info", help="Show SDK capability report")
    p_inf.set_defaults(func=cmd_info)

    # citations
    p_cit = subparsers.add_parser("citations", help="Extract and verify legal citations from files or text")
    p_cit.add_argument("targets", nargs="+", help="File path(s) or inline text string(s)")
    p_cit.add_argument("--require", action="append", default=None, help="Required authority citation to verify")
    p_cit.add_argument("--json", action="store_true", help="Output JSON report")
    p_cit.set_defaults(func=cmd_citations)

    # redactions
    p_red = subparsers.add_parser("redactions", help="Audit PDF/document files for defective redactions")
    p_red.add_argument("files", nargs="+", help="File path(s) to audit")
    p_red.add_argument("--json", action="store_true", help="Output JSON report")
    p_red.set_defaults(func=cmd_redactions)

    # calendar
    p_cal = subparsers.add_parser("calendar", help="Build and export estate legal deadlines calendar (.ics and HTML)")
    p_cal.add_argument("--cases-root", default=None, help="Path to legal cases (default: $APEX_LEGAL_CASES_ROOT or ~/workspace/projects/monolith/legal/cases)")
    p_cal.add_argument("--out-dir", default=None, help="Data output directory (default: $APEX_LEGAL_DATA_ROOT/data)")
    p_cal.add_argument("--reports-dir", default=None, help="Reports output directory (default: $APEX_LEGAL_DATA_ROOT/reports)")
    p_cal.add_argument("--today", default="", help="Override reference date (YYYY-MM-DD)")
    p_cal.set_defaults(func=cmd_calendar)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
