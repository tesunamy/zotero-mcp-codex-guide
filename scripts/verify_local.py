#!/usr/bin/env python3
"""Verify Codex configuration and a read-only Zotero MCP round trip."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    import tomllib
except ImportError as exc:  # pragma: no cover - Python < 3.11
    raise SystemExit("ERROR: Python 3.11 or newer is required for this verifier.") from exc

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
except ImportError as exc:
    raise SystemExit(
        "ERROR: Run this verifier with the Python from the Zotero MCP virtual environment."
    ) from exc


def fail(message: str) -> "NoReturn":
    raise SystemExit(f"ERROR: {message}")


def load_server(config_path: Path) -> dict:
    if not config_path.is_file():
        fail(f"Codex config not found: {config_path}")
    with config_path.open("rb") as handle:
        config = tomllib.load(handle)
    server = config.get("mcp_servers", {}).get("zotero")
    if not isinstance(server, dict):
        fail("mcp_servers.zotero is missing from the Codex config.")
    return server


def check_local_api() -> None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open("http://127.0.0.1:23119/connector/ping", timeout=5) as response:
            if response.status != 200:
                fail(f"Zotero local API returned HTTP {response.status}.")
            print("PASS: Zotero local API returned HTTP 200.")
    except (OSError, urllib.error.URLError) as exc:
        fail(f"Zotero local API is unavailable: {exc}")


async def verify_mcp(server: dict) -> None:
    command = Path(server.get("command", "")).expanduser()
    if not command.is_file():
        fail(f"Configured Zotero MCP command does not exist: {command}")

    configured_env = {str(key): str(value) for key, value in server.get("env", {}).items()}
    if configured_env.get("ZOTERO_LOCAL", "").lower() != "true":
        fail("ZOTERO_LOCAL is not true in the Zotero MCP configuration.")
    database = Path(configured_env.get("ZOTERO_DB_PATH", "")).expanduser()
    if not database.is_file():
        fail(f"Configured Zotero database does not exist: {database}")

    params = StdioServerParameters(
        command=str(command),
        args=[str(value) for value in server.get("args", [])],
        env=configured_env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            initialized = await session.initialize()
            tools = await session.list_tools()
            names = {tool.name for tool in tools.tools}
            if "zotero_get_collections" not in names:
                fail("MCP initialized but zotero_get_collections is missing.")
            result = await session.call_tool("zotero_get_collections", {"limit": 3})
            if result.isError:
                fail("zotero_get_collections returned an MCP error.")
            text_blocks = [getattr(block, "text", "") for block in result.content]
            joined = "\n".join(block for block in text_blocks if block).strip()
            if not joined or joined.lower().startswith("error"):
                fail(f"Zotero collection read failed: {joined or 'empty response'}")
            print(
                f"PASS: MCP initialized as {initialized.serverInfo.name}; "
                f"{len(tools.tools)} tools are available."
            )
            print("PASS: Read-only collection query succeeded.")
            print(joined[:1200])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-home", help="Codex home directory; defaults to ~/.codex")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    codex_home = Path(args.codex_home).expanduser().resolve() if args.codex_home else Path.home() / ".codex"
    config_path = codex_home / "config.toml"
    server = load_server(config_path)
    print(f"PASS: Loaded Zotero server from {config_path}.")
    check_local_api()
    asyncio.run(verify_mcp(server))
    print("PASS: Zotero MCP is ready. Restart the Codex client if it was already open.")


if __name__ == "__main__":
    main()
