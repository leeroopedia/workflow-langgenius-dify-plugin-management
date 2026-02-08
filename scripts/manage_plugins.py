#!/usr/bin/env python3
"""
Dify Plugin Management CLI

End-to-end workflow for discovering, installing, configuring, and managing
plugins on a Dify platform instance.

Usage:
    python scripts/manage_plugins.py --help
    python scripts/manage_plugins.py discover --query "search engine"
    python scripts/manage_plugins.py install --source marketplace --identifier "org/plugin@1.0.0"
    python scripts/manage_plugins.py list
    python scripts/manage_plugins.py configure --plugin-id <id> --credentials '{"api_key": "..."}'
    python scripts/manage_plugins.py tools
    python scripts/manage_plugins.py uninstall --plugin-id <id>
    python scripts/manage_plugins.py permissions --install everyone --debug admin
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

# Allow running from the repo root without installing the package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from src.client.dify_client import DifyClient
from src.client.marketplace_client import MarketplaceClient
from src.credentials.manager import CredentialManager, CredentialType
from src.discovery.github_source import GitHubPluginRef, GitHubSource
from src.discovery.marketplace import MarketplaceDiscovery, SearchParams
from src.installation.installer import PluginInstaller
from src.installation.task_tracker import TaskTracker
from src.lifecycle.manager import LifecycleManager, PermissionLevel, PluginPermissions
from src.tools.provider_manager import ToolProviderManager

logger = logging.getLogger("manage_plugins")


def _load_config(config_path: str) -> dict:
    """Load YAML configuration and merge with environment variable overrides."""
    path = Path(config_path)
    if not path.exists():
        logger.warning("Config file %s not found, using defaults", config_path)
        return {}
    with open(path) as fh:
        cfg = yaml.safe_load(fh) or {}

    # Environment variable overrides
    if os.environ.get("DIFY_API_URL"):
        cfg.setdefault("api", {})["base_url"] = os.environ["DIFY_API_URL"]
    if os.environ.get("DIFY_API_KEY"):
        cfg.setdefault("api", {})["api_key"] = os.environ["DIFY_API_KEY"]
    if os.environ.get("DIFY_MARKETPLACE_URL"):
        cfg.setdefault("marketplace", {})["base_url"] = os.environ["DIFY_MARKETPLACE_URL"]
    return cfg


def _build_clients(cfg: dict) -> tuple[DifyClient, MarketplaceClient]:
    """Construct API clients from configuration."""
    api_cfg = cfg.get("api", {})
    base_url = api_cfg.get("base_url", "http://localhost/console/api")
    api_key = api_cfg.get("api_key", "")
    if not api_key:
        logger.error("No API key provided. Set DIFY_API_KEY or api.api_key in config.")
        sys.exit(1)

    dify = DifyClient(
        base_url=base_url,
        api_key=api_key,
        timeout=api_cfg.get("timeout", 30),
        max_retries=api_cfg.get("max_retries", 3),
    )

    mkt_cfg = cfg.get("marketplace", {})
    marketplace = MarketplaceClient(
        base_url=mkt_cfg.get("base_url", "https://marketplace.dify.ai/api/v1"),
        timeout=api_cfg.get("timeout", 30),
    )
    return dify, marketplace


# ── Subcommands ──────────────────────────────────────────────────────────


def cmd_discover(args: argparse.Namespace, cfg: dict) -> None:
    """Search or browse the plugin marketplace."""
    _, marketplace = _build_clients(cfg)
    discovery = MarketplaceDiscovery(marketplace)

    if args.query:
        params = SearchParams(
            query=args.query,
            category=args.category or "all",
            page=args.page,
            page_size=args.page_size,
        )
        results = discovery.search(params)
        plugins = results.get("plugins", [])
        print(f"Found {len(plugins)} plugins matching '{args.query}':\n")
        for p in plugins:
            label = p.get("label", {}).get("en_US", p.get("name", "unknown"))
            print(f"  - {p.get('org', '?')}/{p.get('name', '?')} v{p.get('version', '?')}")
            print(f"    {label}: {p.get('brief', {}).get('en_US', '')}")
            print()
    else:
        collections = discovery.list_collections()
        print(f"Marketplace collections ({len(collections)}):\n")
        for c in collections:
            print(f"  - {c.get('name', 'unnamed')}: {c.get('description', '')}")


def cmd_install(args: argparse.Namespace, cfg: dict) -> None:
    """Install a plugin from the specified source."""
    dify, _ = _build_clients(cfg)
    installer = PluginInstaller(dify)
    tracker = TaskTracker(
        dify,
        poll_interval=cfg.get("installation", {}).get("task_poll_interval", 5),
        timeout=cfg.get("installation", {}).get("task_timeout", 300),
    )

    if args.source == "marketplace":
        result = installer.install_from_marketplace(args.identifier)
    elif args.source == "github":
        ref = GitHubPluginRef(repo=args.repo, version=args.version, package=args.package)
        gh = GitHubSource(dify)
        upload_resp = gh.upload_from_github(ref)
        uid = upload_resp.get("unique_identifier", args.identifier or "")
        result = installer.install_from_github(ref, uid)
    elif args.source == "local":
        upload_resp = installer.upload_local_package(args.file, is_bundle=args.bundle)
        uid = upload_resp.get("unique_identifier", "")
        result = installer.install_from_local(uid)
    else:
        logger.error("Unknown source: %s", args.source)
        sys.exit(1)

    if result.all_installed:
        print("Plugin installed successfully (synchronous).")
    else:
        print(f"Installation task started: {result.task_id}")
        print("Waiting for installation to complete...")
        final = tracker.wait_for_completion(result.task_id)
        print(f"Installation finished — status: {final.status.value}")
        if final.message:
            print(f"  Message: {final.message}")


def cmd_list(args: argparse.Namespace, cfg: dict) -> None:
    """List installed plugins."""
    dify, _ = _build_clients(cfg)
    mgr = LifecycleManager(dify)
    resp = mgr.list_installed(page=args.page, page_size=args.page_size)

    plugins = resp.get("plugins", [])
    total = resp.get("total", len(plugins))
    print(f"Installed plugins ({total} total):\n")
    for p in plugins:
        decl = p.get("declaration", p.get("plugin_declaration", {}))
        name = decl.get("name", p.get("plugin_id", "unknown"))
        version = decl.get("version", "?")
        category = decl.get("category", "?")
        print(f"  [{category}] {name} v{version}")
        print(f"    ID: {p.get('plugin_id', p.get('id', '?'))}")
        print()


def cmd_configure(args: argparse.Namespace, cfg: dict) -> None:
    """Configure credentials for an installed plugin."""
    dify, _ = _build_clients(cfg)
    cred_mgr = CredentialManager(dify)

    if args.show_schema:
        schema = cred_mgr.get_credential_schema(args.plugin_id)
        print(json.dumps(schema, indent=2))
        return

    credentials = json.loads(args.credentials)
    cred_type = CredentialType(args.auth_type)
    resp = cred_mgr.add_credential(
        plugin_id=args.plugin_id,
        credentials=credentials,
        credential_type=cred_type,
        name=args.name or "",
    )
    print("Credential configured successfully.")
    print(json.dumps(resp, indent=2))


def cmd_tools(args: argparse.Namespace, cfg: dict) -> None:
    """List available tool providers and their tools."""
    dify, _ = _build_clients(cfg)
    tool_mgr = ToolProviderManager(dify)

    if args.provider:
        tools = tool_mgr.get_provider_tools(args.provider)
        print(f"Tools from provider '{args.provider}':\n")
        for t in tools:
            print(f"  - {t.get('name', '?')}: {t.get('description', {}).get('en_US', '')}")
    else:
        providers = tool_mgr.list_providers()
        print(f"Tool providers ({len(providers)}):\n")
        for p in providers:
            ptype = p.get("type", "?")
            name = p.get("name", "?")
            print(f"  [{ptype}] {name}")


def cmd_uninstall(args: argparse.Namespace, cfg: dict) -> None:
    """Uninstall a plugin."""
    dify, _ = _build_clients(cfg)
    mgr = LifecycleManager(dify)
    resp = mgr.uninstall(args.plugin_id)
    print(f"Plugin {args.plugin_id} uninstalled.")
    if resp:
        print(json.dumps(resp, indent=2))


def cmd_permissions(args: argparse.Namespace, cfg: dict) -> None:
    """View or update workspace plugin permissions."""
    dify, _ = _build_clients(cfg)
    mgr = LifecycleManager(dify)

    if args.install or args.debug:
        perms = PluginPermissions(
            install_permission=PermissionLevel(args.install) if args.install else PermissionLevel.EVERYONE,
            debug_permission=PermissionLevel(args.debug) if args.debug else PermissionLevel.ADMIN,
        )
        mgr.update_permissions(perms)
        print("Permissions updated.")
    else:
        current = mgr.get_permissions()
        print("Current permissions:")
        print(json.dumps(current, indent=2))


# ── Main ─────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Dify Plugin Management CLI — discover, install, configure, and manage plugins.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        default="config/default.yaml",
        help="Path to YAML configuration file (default: config/default.yaml)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug-level logging",
    )

    subparsers = parser.add_subparsers(dest="command", help="Workflow step to execute")

    # discover
    sp = subparsers.add_parser("discover", help="Search or browse the plugin marketplace")
    sp.add_argument("--query", "-q", default="", help="Search query string")
    sp.add_argument("--category", "-c", default="all", help="Filter by category")
    sp.add_argument("--page", type=int, default=1, help="Page number")
    sp.add_argument("--page-size", type=int, default=20, help="Results per page")

    # install
    sp = subparsers.add_parser("install", help="Install a plugin")
    sp.add_argument("--source", "-s", required=True, choices=["marketplace", "github", "local"])
    sp.add_argument("--identifier", "-i", default="", help="Plugin unique identifier (marketplace/local)")
    sp.add_argument("--repo", default="", help="GitHub repo URL (github source)")
    sp.add_argument("--version", default="", help="Release version (github source)")
    sp.add_argument("--package", default="", help="Package name (github source)")
    sp.add_argument("--file", default="", help="Local .difypkg file path (local source)")
    sp.add_argument("--bundle", action="store_true", help="File is a bundle")

    # list
    sp = subparsers.add_parser("list", help="List installed plugins")
    sp.add_argument("--page", type=int, default=1)
    sp.add_argument("--page-size", type=int, default=100)

    # configure
    sp = subparsers.add_parser("configure", help="Configure plugin credentials")
    sp.add_argument("--plugin-id", required=True, help="Installed plugin ID")
    sp.add_argument("--credentials", default="{}", help="JSON string of credentials")
    sp.add_argument("--auth-type", default="api_key_header", choices=["api_key_header", "api_key_query", "oauth", "none"])
    sp.add_argument("--name", default="", help="Credential display name")
    sp.add_argument("--show-schema", action="store_true", help="Show credential schema and exit")

    # tools
    sp = subparsers.add_parser("tools", help="List tool providers and tools")
    sp.add_argument("--provider", "-p", default="", help="Show tools for a specific provider")

    # uninstall
    sp = subparsers.add_parser("uninstall", help="Uninstall a plugin")
    sp.add_argument("--plugin-id", required=True, help="Plugin installation ID")

    # permissions
    sp = subparsers.add_parser("permissions", help="View or update plugin permissions")
    sp.add_argument("--install", choices=["everyone", "admin", "nobody"], help="Set install permission")
    sp.add_argument("--debug", choices=["everyone", "admin", "nobody"], help="Set debug permission")

    args = parser.parse_args()

    # Logging setup
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    if not args.command:
        parser.print_help()
        sys.exit(0)

    cfg = _load_config(args.config)

    commands = {
        "discover": cmd_discover,
        "install": cmd_install,
        "list": cmd_list,
        "configure": cmd_configure,
        "tools": cmd_tools,
        "uninstall": cmd_uninstall,
        "permissions": cmd_permissions,
    }

    handler = commands.get(args.command)
    if handler:
        handler(args, cfg)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
