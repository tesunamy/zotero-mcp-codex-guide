---
name: zotero-mcp-codex-guide
description: Configure, migrate, diagnose, and verify 54yyyu/zotero-mcp for local Codex Desktop, CLI, or IDE clients. Use when Codex needs to install Zotero MCP, convert WorkBuddy or Claude-style mcpServers JSON into Codex global STDIO configuration in ~/.codex/config.toml, connect to a local Zotero library, fix Windows command or database-path issues, or test Zotero MCP tools end to end.
---

# Zotero MCP for Codex

Configure Zotero MCP as a global Codex STDIO server without overwriting unrelated MCP servers. Prefer local mode when Zotero Desktop is available; it needs no Zotero API key and supports local full text and attachments.

## Workflow

1. Inspect the environment before changing it:
   - Confirm Zotero Desktop is installed or running.
   - Find Python 3.10 or newer. If `python` is unavailable in Codex Desktop, call `codex_app__load_workspace_dependencies` and use its bundled Python path.
   - Locate `codex`. On Windows, prefer `CODEX_CLI_PATH` or the Codex Desktop binary under `%LOCALAPPDATA%\OpenAI\Codex\bin\*\codex.exe` over the WindowsApps alias.
   - Preserve all existing entries in `~/.codex/config.toml`.

2. Use local mode by default. Run:

   ```text
   <python> scripts/setup_local.py
   ```

   Pass explicit paths when discovery is ambiguous:

   ```text
   <python> scripts/setup_local.py --codex <codex-executable> --db-path <zotero.sqlite> --venv <venv-directory>
   ```

   The script checks Zotero's local API, creates an isolated virtual environment, installs `zotero-mcp-server`, and calls `codex mcp add zotero`. It sets an explicit executable and database path so the configuration does not depend on shell `PATH` or Zotero profile discovery.

3. Validate with the Python inside the created environment:

   - Windows: `<venv>\Scripts\python.exe scripts\verify_local.py`
   - macOS/Linux: `<venv>/bin/python scripts/verify_local.py`

   Require all of these before reporting success:
   - `config.toml` parses and contains `mcp_servers.zotero`.
   - The configured command and `zotero.sqlite` exist.
   - `http://127.0.0.1:23119/connector/ping` returns HTTP 200.
   - MCP initializes, exposes tools, and `zotero_get_collections` returns a non-error result.

4. Tell the user to restart Codex Desktop or the IDE extension. A running task does not dynamically load a newly added local MCP server.

## Configuration variants

Read [references/config-mapping.md](references/config-mapping.md) when converting an existing WorkBuddy/Claude JSON file or configuring cloud/hybrid mode. Do not place API keys in a repository, command output, or skill file. Prefer Codex `env_vars` forwarding for secrets.

## Troubleshooting

Read [references/troubleshooting.md](references/troubleshooting.md) when setup or validation fails. Apply the narrowest fix, rerun verification, and report any remaining optional limitation separately. Missing ChromaDB affects semantic search only; it does not invalidate basic Zotero MCP connectivity.

## Safety

- Treat local mode as read-first. Do not call create, update, delete, or collection-mutating tools during verification.
- Use the official `codex mcp add` command instead of rewriting the whole TOML file.
- Set `CODEX_HOME` explicitly when invoking Codex CLI from a managed desktop shell so it reads the same global config as the app.
- Keep the Zotero API key out of `mcp_servers.<name>.env` when environment forwarding is practical.
