# Dify Plugin Management

> Discover, install, configure, and manage plugins that extend the Dify LLM application platform.

## Overview

### What is this?

A Python CLI and library for managing the complete plugin lifecycle on a [Dify](https://github.com/langgenius/dify) instance. It lets you search the plugin marketplace, install plugins from multiple sources, configure authentication credentials, verify tool integration, and handle updates and permissions — all from the command line or as importable Python modules.

### Why use this?

Dify's plugin ecosystem adds powerful capabilities like external search engines, model providers, and agent strategies. Managing plugins through the web UI works for one-off actions, but becomes tedious when automating deployments, scripting workspace setup, or integrating plugin management into CI/CD pipelines. This project provides a programmatic interface to every step of the plugin workflow.

### When to use this?

- Automating Dify workspace setup across environments (dev, staging, production)
- Scripting bulk plugin installations from a manifest
- Managing plugin credentials in a repeatable, auditable way
- Integrating plugin lifecycle management into deployment pipelines
- Exploring the marketplace and checking for plugin updates from the terminal

**Example use cases:**
- Install a set of plugins on a fresh Dify instance during provisioning
- Rotate API keys for all plugin-provided tool providers
- Audit which plugins are installed and which need updates
- Connect an MCP server for external tool access

---

## Quick Start

### Prerequisites

- Python 3.10+
- A running Dify instance with console API access
- A valid Dify API key (from Settings > API Keys in the Dify console)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-langgenius-dify-plugin-management.git
cd workflow-langgenius-dify-plugin-management
pip install -r requirements.txt
```

### Configuration

Set your Dify API credentials via environment variables:

```bash
export DIFY_API_KEY="your-api-key-here"
export DIFY_API_URL="http://localhost/console/api"  # optional, defaults to localhost
```

Or edit `config/default.yaml` directly.

### Basic Usage

```bash
# Search the marketplace for plugins
python scripts/manage_plugins.py discover --query "google search"

# Install a plugin from the marketplace
python scripts/manage_plugins.py install --source marketplace --identifier "langgenius/google@1.0.0"

# List all installed plugins
python scripts/manage_plugins.py list

# Configure credentials for a plugin
python scripts/manage_plugins.py configure \
  --plugin-id "plugin-install-id" \
  --credentials '{"api_key": "your-key"}' \
  --auth-type api_key_header

# List available tool providers
python scripts/manage_plugins.py tools

# Run the full 5-step workflow end-to-end
python scripts/run_workflow.py --query "google search" --credentials '{"api_key": "..."}'
```

---

## Project Structure

```
workflow-langgenius-dify-plugin-management/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default configuration (API URLs, timeouts, etc.)
├── src/
│   ├── __init__.py
│   ├── client/                    # HTTP clients for Dify and Marketplace APIs
│   │   ├── __init__.py
│   │   ├── dify_client.py         # Authenticated Dify console API client
│   │   └── marketplace_client.py  # Public marketplace API client
│   ├── discovery/                 # Step 1: Plugin discovery
│   │   ├── __init__.py
│   │   ├── marketplace.py         # Marketplace browsing and search
│   │   └── github_source.py       # GitHub repository plugin fetching
│   ├── installation/              # Step 2: Plugin installation
│   │   ├── __init__.py
│   │   ├── installer.py           # Install from marketplace, GitHub, or local
│   │   └── task_tracker.py        # Async installation task polling
│   ├── credentials/               # Step 3: Credential configuration
│   │   ├── __init__.py
│   │   └── manager.py             # CRUD for plugin credentials and OAuth
│   ├── tools/                     # Step 4: Tool integration
│   │   ├── __init__.py
│   │   └── provider_manager.py    # Tool provider listing and configuration
│   └── lifecycle/                 # Step 5: Updates and lifecycle
│       ├── __init__.py
│       └── manager.py             # Uninstall, permissions, auto-upgrade prefs
├── scripts/
│   ├── manage_plugins.py          # CLI with subcommands for each workflow step
│   └── run_workflow.py            # End-to-end workflow runner
└── tests/
    ├── __init__.py
    ├── test_clients.py            # Client unit tests
    ├── test_installer.py          # Installer unit tests
    ├── test_task_tracker.py       # Task tracker unit tests
    └── test_lifecycle.py          # Lifecycle manager unit tests
```

**Why this structure?**

The repository mirrors the five-step plugin management workflow. Each `src/` subdirectory maps to one workflow step, making it easy to find relevant code. The `client/` package is shared infrastructure used by all steps. This separation of concerns allows each step to evolve independently and makes the codebase navigable for newcomers.

---

## Configuration

Configuration is loaded from `config/default.yaml` with environment variable overrides.

### Key Parameters

| Parameter | Environment Variable | Default | Description |
|-----------|---------------------|---------|-------------|
| `api.base_url` | `DIFY_API_URL` | `http://localhost/console/api` | Dify console API endpoint |
| `api.api_key` | `DIFY_API_KEY` | (none) | API authentication token |
| `api.timeout` | — | `30` | Request timeout in seconds |
| `api.max_retries` | — | `3` | Retry count for transient failures |
| `marketplace.base_url` | `DIFY_MARKETPLACE_URL` | `https://marketplace.dify.ai/api/v1` | Marketplace API endpoint |
| `installation.task_poll_interval` | — | `5` | Seconds between task status polls |
| `installation.task_timeout` | — | `300` | Max wait for installation tasks |

---

## Detailed Usage

### Step-by-Step Guide

#### Step 1: Plugin Discovery

Browse marketplace collections or search by keyword:

```bash
# Browse all collections
python scripts/manage_plugins.py discover

# Search for plugins by keyword
python scripts/manage_plugins.py discover --query "search engine" --category tool

# Search with pagination
python scripts/manage_plugins.py discover --query "model" --page 2 --page-size 10
```

#### Step 2: Plugin Installation

Install from three sources — marketplace, GitHub, or local file:

```bash
# From marketplace
python scripts/manage_plugins.py install --source marketplace --identifier "org/plugin@1.0.0"

# From GitHub
python scripts/manage_plugins.py install --source github \
  --repo "https://github.com/org/dify-plugin" \
  --version "v1.0.0" \
  --package "plugin-name"

# From local .difypkg file
python scripts/manage_plugins.py install --source local --file ./my-plugin.difypkg
```

The installer tracks async tasks automatically, polling until completion.

#### Step 3: Credential Configuration

Plugins may require API keys or OAuth tokens:

```bash
# View required credential fields
python scripts/manage_plugins.py configure --plugin-id <id> --show-schema

# Set API key credentials
python scripts/manage_plugins.py configure \
  --plugin-id <id> \
  --credentials '{"api_key": "sk-..."}' \
  --auth-type api_key_header \
  --name "Production Key"
```

#### Step 4: Tool Integration

Verify that installed plugins provide the expected tools:

```bash
# List all tool providers
python scripts/manage_plugins.py tools

# List tools from a specific provider
python scripts/manage_plugins.py tools --provider google_search
```

#### Step 5: Updates and Lifecycle

Manage permissions and uninstall plugins:

```bash
# View current permissions
python scripts/manage_plugins.py permissions

# Restrict installation to admins only
python scripts/manage_plugins.py permissions --install admin --debug admin

# Uninstall a plugin
python scripts/manage_plugins.py uninstall --plugin-id <installation-id>
```

### Advanced Options

All commands support `--verbose` / `-v` for debug logging and `--config` to specify an alternate config file:

```bash
python scripts/manage_plugins.py --verbose --config config/production.yaml list
```

---

## Development

### Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

### Code Style

- Type hints on all function signatures
- Docstrings with Args/Returns sections
- Logging at INFO (progress) and DEBUG (details) levels

---

## Workflow Diagram

```
┌──────────────────┐
│ Plugin Discovery  │  Browse marketplace, search by keyword, or specify GitHub URL
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Installation    │  Install from marketplace / GitHub / local file; track async task
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Credentials     │  Configure API keys, OAuth tokens, or custom auth
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Tool Integration │  Verify tools are available in workflow editor / agent config
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│   Lifecycle      │  Updates, permissions, auto-upgrade, uninstall
└──────────────────┘
```

---

## References

- [Dify Platform](https://github.com/langgenius/dify) — Open-source LLM application development platform
- [Dify Documentation](https://docs.dify.ai) — Official platform documentation
- [Dify Plugin Marketplace](https://marketplace.dify.ai) — Browse and install plugins

---

## License

MIT
