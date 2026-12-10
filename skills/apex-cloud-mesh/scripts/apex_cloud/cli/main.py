from __future__ import annotations

import argparse
import json

from apex_cloud.mcp.server import CloudMCPServer
from apex_cloud.mesh.federation import CloudMeshFederation
from apex_cloud.providers.rclone import (
    BoxProvider,
    DropboxProvider,
    GoogleDriveProvider,
    OneDriveProvider,
    load_all_providers,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apex-cloud",
        description="APEX Sovereign Multi-Cloud Storage Mesh CLI",
    )
    sub = parser.add_subparsers(dest="subcommand", help="Available subcommands")

    ls_p = sub.add_parser("ls", help="List files in a cloud provider")
    ls_p.add_argument("provider", choices=["gdrive", "gdrive2", "gdrive3", "onedrive", "dropbox", "box"])
    ls_p.add_argument("path", nargs="?", default="")
    ls_p.add_argument("-r", "--recursive", action="store_true")

    cat_p = sub.add_parser("cat", help="Read text content of a file")
    cat_p.add_argument("provider", choices=["gdrive", "gdrive2", "gdrive3", "onedrive", "dropbox", "box"])
    cat_p.add_argument("path")

    write_p = sub.add_parser("write", help="Write text content to a file")
    write_p.add_argument("provider", choices=["gdrive", "gdrive2", "gdrive3", "onedrive", "dropbox", "box"])
    write_p.add_argument("path")
    write_p.add_argument("content")

    copy_p = sub.add_parser("copy", help="Copy file across clouds")
    copy_p.add_argument("src_provider", choices=["gdrive", "gdrive2", "gdrive3", "onedrive", "dropbox", "box"])
    copy_p.add_argument("src_path")
    copy_p.add_argument("dst_provider", choices=["gdrive", "gdrive2", "gdrive3", "onedrive", "dropbox", "box"])
    copy_p.add_argument("dst_path")

    search_p = sub.add_parser("search", help="Federated multi-cloud search")
    search_p.add_argument("pattern")
    search_p.add_argument("--base", default="")

    parity_p = sub.add_parser("parity", help="Check parity across all providers")
    parity_p.add_argument("path")

    mirror_p = sub.add_parser("mirror", help="Mirror file from one provider to all others")
    mirror_p.add_argument("provider", choices=["gdrive", "gdrive2", "gdrive3", "onedrive", "dropbox", "box"])
    mirror_p.add_argument("path")
    mirror_p.add_argument("--dest", default=None)

    sub.add_parser("mcp", help="Run MCP JSON-RPC 2.0 stdio server")
    sub.add_parser("info", help="Display connected cloud providers")
    sub.add_parser("status", help="Show cloud storage status and configured remotes")

    return parser

def _build_provider_mapping(providers) -> dict[str, str]:
    """Build CLI arg -> provider name mapping from loaded providers.

    Each provider's `name` property now returns its rclone remote name, so the
    mapping is trivial and supports multiple remotes of the same kind
    (gdrive, gdrive2, gdrive3, ...).
    """
    return {p._remote_name: p.name for p in providers}


def _format_provider_list(providers) -> list[str]:
    """Format a list of providers as 'DisplayName (remote:)' strings for display."""
    formatted = []
    for p in providers:
        formatted.append(f"{p.display_name} ({p._remote_name}:)")
    return formatted


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if not args.subcommand or args.subcommand in ("info", "status"):
        print("APEX MULTI-CLOUD Storage Mesh SDK v1.0.0")
        providers = load_all_providers()
        display = _format_provider_list(providers)
        print("Connected Remotes: " + ", ".join(display))
        return

    if args.subcommand == "mcp":
        server = CloudMCPServer()
        server.run_stdio()
        return

    providers = load_all_providers()
    mesh = CloudMeshFederation(list(providers))
    mapping = _build_provider_mapping(providers)

    if args.subcommand == "ls":
        p = mesh.get_provider(mapping[args.provider])
        items = p.list_files(args.path, recursive=args.recursive)
        print(json.dumps(items, indent=2))
    elif args.subcommand == "cat":
        p = mesh.get_provider(mapping[args.provider])
        print(p.read_text(args.path))
    elif args.subcommand == "write":
        p = mesh.get_provider(mapping[args.provider])
        res = p.write_text(args.path, args.content)
        print(json.dumps(res, indent=2))
    elif args.subcommand == "copy":
        res = mesh.copy_inter_cloud(
            source_provider=mapping[args.src_provider],
            source_path=args.src_path,
            target_provider=mapping[args.dst_provider],
            target_path=args.dst_path,
        )
        print(json.dumps(res, indent=2))
    elif args.subcommand == "search":
        res = mesh.search(args.pattern, base_path=args.base)
        print(json.dumps(res, indent=2))
    elif args.subcommand == "parity":
        res = mesh.check_parity(args.path)
        print(json.dumps(res.to_dict(), indent=2))
    elif args.subcommand == "mirror":
        res = mesh.mirror(
            source_provider=mapping[args.provider],
            source_path=args.path,
            target_path=args.dest,
        )
        print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
