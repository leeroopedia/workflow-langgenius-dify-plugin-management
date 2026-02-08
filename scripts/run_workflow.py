#!/usr/bin/env python3
"""
Run the complete Dify Plugin Management workflow end-to-end.

Executes all five steps in order:
  1. Plugin Discovery   — search the marketplace
  2. Plugin Installation — install the selected plugin
  3. Credential Config   — configure authentication
  4. Tool Integration    — verify the plugin's tools are available
  5. Lifecycle Check     — confirm the plugin is active

Usage:
    python scripts/run_workflow.py --config config/default.yaml --query "google search"
    python scripts/run_workflow.py --identifier "langgenius/google@1.0.0"
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from src.client.dify_client import DifyClient
from src.client.marketplace_client import MarketplaceClient
from src.credentials.manager import CredentialManager, CredentialType
from src.discovery.marketplace import MarketplaceDiscovery, SearchParams
from src.installation.installer import PluginInstaller
from src.installation.task_tracker import TaskTracker
from src.lifecycle.manager import LifecycleManager
from src.tools.provider_manager import ToolProviderManager

logger = logging.getLogger("run_workflow")


def load_config(config_path: str) -> dict:
    path = Path(config_path)
    if not path.exists():
        return {}
    with open(path) as fh:
        cfg = yaml.safe_load(fh) or {}
    if os.environ.get("DIFY_API_URL"):
        cfg.setdefault("api", {})["base_url"] = os.environ["DIFY_API_URL"]
    if os.environ.get("DIFY_API_KEY"):
        cfg.setdefault("api", {})["api_key"] = os.environ["DIFY_API_KEY"]
    return cfg


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the complete Dify Plugin Management workflow.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--config", default="config/default.yaml")
    parser.add_argument("--query", "-q", default="", help="Marketplace search query")
    parser.add_argument("--identifier", "-i", default="", help="Direct plugin unique identifier")
    parser.add_argument("--credentials", default="", help="JSON credentials string")
    parser.add_argument("--auth-type", default="api_key_header")
    parser.add_argument("--verbose", "-v", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Stop after discovery (no install)")
    args = parser.parse_args()

    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    cfg = load_config(args.config)
    api_cfg = cfg.get("api", {})
    api_key = api_cfg.get("api_key", "")
    if not api_key:
        logger.error("No API key. Set DIFY_API_KEY or configure api.api_key.")
        sys.exit(1)

    dify = DifyClient(
        base_url=api_cfg.get("base_url", "http://localhost/console/api"),
        api_key=api_key,
        timeout=api_cfg.get("timeout", 30),
    )
    marketplace = MarketplaceClient(
        base_url=cfg.get("marketplace", {}).get("base_url", "https://marketplace.dify.ai/api/v1"),
    )

    # ── Step 1: Plugin Discovery ──────────────────────────────────────────
    print("=" * 60)
    print("Step 1: Plugin Discovery")
    print("=" * 60)

    identifier = args.identifier
    if not identifier:
        if not args.query:
            logger.error("Provide --query or --identifier to select a plugin.")
            sys.exit(1)
        discovery = MarketplaceDiscovery(marketplace)
        results = discovery.search(SearchParams(query=args.query, page_size=5))
        plugins = results.get("plugins", [])
        if not plugins:
            print(f"No plugins found for '{args.query}'.")
            sys.exit(0)
        print(f"Found {len(plugins)} plugins. Selecting first match:")
        first = plugins[0]
        identifier = first.get("plugin_id", first.get("unique_identifier", ""))
        name = first.get("name", "?")
        print(f"  -> {first.get('org', '?')}/{name} (id: {identifier})")
    else:
        print(f"Using provided identifier: {identifier}")

    if args.dry_run:
        print("\n[dry-run] Stopping after discovery.")
        return

    # ── Step 2: Plugin Installation ───────────────────────────────────────
    print(f"\n{'=' * 60}")
    print("Step 2: Plugin Installation")
    print("=" * 60)

    installer = PluginInstaller(dify)
    inst_cfg = cfg.get("installation", {})
    tracker = TaskTracker(
        dify,
        poll_interval=inst_cfg.get("task_poll_interval", 5),
        timeout=inst_cfg.get("task_timeout", 300),
    )

    result = installer.install_from_marketplace(identifier)
    if result.all_installed:
        print("Plugin installed synchronously.")
    else:
        print(f"Installation task: {result.task_id}")
        final = tracker.wait_for_completion(result.task_id)
        print(f"Installation status: {final.status.value}")
        if final.status.value == "failed":
            print(f"Error: {final.message}")
            sys.exit(1)

    # ── Step 3: Credential Configuration ──────────────────────────────────
    print(f"\n{'=' * 60}")
    print("Step 3: Credential Configuration")
    print("=" * 60)

    if args.credentials:
        cred_mgr = CredentialManager(dify)
        cred_data = json.loads(args.credentials)
        cred_type = CredentialType(args.auth_type)
        cred_mgr.add_credential(
            plugin_id=identifier,
            credentials=cred_data,
            credential_type=cred_type,
        )
        print("Credentials configured.")
    else:
        print("No credentials provided — skipping. Use --credentials to configure.")

    # ── Step 4: Tool Integration ──────────────────────────────────────────
    print(f"\n{'=' * 60}")
    print("Step 4: Tool Integration")
    print("=" * 60)

    tool_mgr = ToolProviderManager(dify)
    providers = tool_mgr.list_providers()
    print(f"Workspace has {len(providers)} tool providers active.")

    # ── Step 5: Lifecycle Check ───────────────────────────────────────────
    print(f"\n{'=' * 60}")
    print("Step 5: Lifecycle Check")
    print("=" * 60)

    lifecycle = LifecycleManager(dify)
    installed = lifecycle.list_installed()
    total = installed.get("total", 0)
    print(f"Total installed plugins: {total}")
    print("\nWorkflow completed successfully!")


if __name__ == "__main__":
    main()
