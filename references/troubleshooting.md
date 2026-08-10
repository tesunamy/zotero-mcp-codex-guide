# Troubleshooting

## Contents

- Python is not on PATH
- Codex CLI reports no MCP servers
- Zotero local API is unavailable
- Zotero profile access is denied
- Windows text encoding errors
- MCP starts but semantic search warns
- Server command exits immediately

## Python is not on PATH

Require Python 3.10 or newer. In Codex Desktop, call `codex_app__load_workspace_dependencies` and pass the returned Python executable to `scripts/setup_local.py`. Do not install packages into the bundled runtime itself; let the setup script create an isolated environment.

## Codex CLI reports no MCP servers

The desktop app and terminal process may resolve different homes. Set the same global home explicitly:

```powershell
$env:CODEX_HOME = "$env:USERPROFILE\.codex"
codex mcp list
```

On macOS/Linux:

```bash
CODEX_HOME="$HOME/.codex" codex mcp list
```

## Zotero local API is unavailable

Start Zotero Desktop and enable **Allow other applications to communicate with Zotero** in Zotero's advanced settings. Test without a proxy:

```text
curl --noproxy '*' http://127.0.0.1:23119/connector/ping
```

Expect HTTP 200 and a response indicating that Zotero is running.

## Zotero profile access is denied

Automatic profile discovery can fail in a managed Windows sandbox. Find the database, commonly `C:\Users\<user>\Zotero\zotero.sqlite`, and set `ZOTERO_DB_PATH` explicitly. This also improves full-text and attachment-path reliability.

## Windows text encoding errors

If the CLI raises `UnicodeEncodeError` under a GBK or other legacy code page, add `PYTHONUTF8=1` to the MCP server environment. This protects diagnostic output; MCP transport remains UTF-8.

## MCP starts but semantic search warns

`chromadb is required for semantic search` is optional. Keyword search, metadata, collections, local full text, and annotations can still work. Install `zotero-mcp-server[semantic]` only when the user asks for vector search, then build the index separately.

## Server command exits immediately

Current `zotero-mcp` versions default to STDIO `serve` when invoked without arguments. Verify with:

```text
/absolute/path/to/zotero-mcp version
/absolute/path/to/zotero-mcp serve --help
```

Use an absolute executable path in Codex config instead of relying on the user's interactive-shell `PATH`.
