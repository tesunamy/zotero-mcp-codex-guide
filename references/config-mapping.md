# WorkBuddy/Claude JSON to Codex mapping

## Contents

- Local mode
- Field mapping
- Cloud mode
- Hybrid mode
- Verification

## Local mode

WorkBuddy/Claude-style JSON:

```json
{
  "mcpServers": {
    "zotero": {
      "command": "zotero-mcp",
      "args": [],
      "env": { "ZOTERO_LOCAL": "true" },
      "disabled": false
    }
  }
}
```

Equivalent global Codex TOML:

```toml
[mcp_servers.zotero]
command = "C:/absolute/path/to/zotero-mcp"
args = []
enabled = true

[mcp_servers.zotero.env]
ZOTERO_LOCAL = "true"
ZOTERO_NO_CLAUDE = "true"
ZOTERO_DB_PATH = "C:/absolute/path/to/zotero.sqlite"
PYTHONUTF8 = "1"
```

Prefer the official setter because it preserves unrelated configuration:

```text
codex mcp add zotero \
  --env ZOTERO_LOCAL=true \
  --env ZOTERO_NO_CLAUDE=true \
  --env ZOTERO_DB_PATH=/absolute/path/to/zotero.sqlite \
  --env PYTHONUTF8=1 \
  -- /absolute/path/to/zotero-mcp
```

Set `CODEX_HOME=~/.codex` explicitly if the terminal client does not see the same servers as Codex Desktop.

## Field mapping

| WorkBuddy/Claude JSON | Codex TOML |
|---|---|
| `mcpServers` | `mcp_servers` |
| `command` | `command` |
| `args` | `args` |
| `env` | `[mcp_servers.<name>.env]` |
| `disabled: false` | `enabled = true` |
| `disabled: true` | `enabled = false` |
| `~/.workbuddy/mcp.json` | global `~/.codex/config.toml` |

Codex Desktop, Codex CLI, and the Codex IDE extension share this host-level configuration. Restart an already-running client after adding a server.

## Cloud mode

Do not commit Zotero API credentials. Forward locally defined variables:

```toml
[mcp_servers.zotero]
command = "/absolute/path/to/zotero-mcp"
args = []
env_vars = ["ZOTERO_API_KEY", "ZOTERO_LIBRARY_ID", "ZOTERO_LIBRARY_TYPE"]
enabled = true
```

Define the three environment variables outside the repository. Use `ZOTERO_LIBRARY_TYPE=user` for a personal library or `group` for a group library.

## Hybrid mode

Hybrid mode combines local reads with Web API credentials:

```toml
[mcp_servers.zotero]
command = "/absolute/path/to/zotero-mcp"
args = []
env_vars = ["ZOTERO_API_KEY", "ZOTERO_LIBRARY_ID", "ZOTERO_LIBRARY_TYPE"]
enabled = true

[mcp_servers.zotero.env]
ZOTERO_LOCAL = "true"
ZOTERO_NO_CLAUDE = "true"
ZOTERO_DB_PATH = "/absolute/path/to/zotero.sqlite"
PYTHONUTF8 = "1"
```

Only request write-capable API credentials when the user's workflow requires Zotero mutations.

## Verification

Use `codex mcp get zotero` with the same `CODEX_HOME` as the desktop app, then run `scripts/verify_local.py` with the Zotero MCP virtual-environment Python. Keep verification read-only.
