#!/usr/bin/env python3
"""Install and configure Zotero MCP as a global Codex STDIO server."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path


MIN_PYTHON = (3, 10)


def fail(message: str) -> "NoReturn":
    raise SystemExit(f"ERROR: {message}")


def run(command: list[str], *, env: dict[str, str] | None = None) -> None:
    printable = " ".join(f'"{part}"' if " " in part else part for part in command)
    print(f"+ {printable}")
    subprocess.run(command, check=True, env=env)


def detect_codex(explicit: str | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("CODEX_CLI_PATH"):
        candidates.append(Path(os.environ["CODEX_CLI_PATH"]).expanduser())

    if platform.system() == "Windows":
        local_app_data = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        candidates.extend(
            sorted(
                (local_app_data / "OpenAI" / "Codex" / "bin").glob("*/codex.exe"),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
        )

    resolved = shutil.which("codex")
    if resolved:
        candidates.append(Path(resolved))

    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    fail("Codex CLI was not found. Pass --codex with the absolute executable path.")


def detect_database(explicit: str | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("ZOTERO_DB_PATH"):
        candidates.append(Path(os.environ["ZOTERO_DB_PATH"]).expanduser())

    candidates.extend(
        [
            Path.home() / "Zotero" / "zotero.sqlite",
            Path.home() / "Library" / "Zotero" / "zotero.sqlite",
        ]
    )
    candidates.extend(Path.home().glob(".zotero/zotero/*/zotero.sqlite"))

    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    fail("zotero.sqlite was not found. Pass --db-path with its absolute path.")


def check_local_api(allow_offline: bool) -> None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    request = urllib.request.Request("http://127.0.0.1:23119/connector/ping")
    try:
        with opener.open(request, timeout=5) as response:
            if response.status != 200:
                fail(f"Zotero local API returned HTTP {response.status}.")
            print(f"PASS: Zotero local API is available (HTTP {response.status}).")
    except (OSError, urllib.error.URLError) as exc:
        if allow_offline:
            print(f"WARN: Zotero local API is unavailable: {exc}")
            return
        fail(
            "Zotero local API is unavailable. Start Zotero and enable "
            "'Allow other applications to communicate with Zotero', then retry."
        )


def venv_paths(venv_dir: Path) -> tuple[Path, Path]:
    if platform.system() == "Windows":
        return (
            venv_dir / "Scripts" / "python.exe",
            venv_dir / "Scripts" / "zotero-mcp.exe",
        )
    return venv_dir / "bin" / "python", venv_dir / "bin" / "zotero-mcp"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", help="Absolute path to the Codex CLI executable")
    parser.add_argument("--codex-home", help="Codex home directory; defaults to ~/.codex")
    parser.add_argument("--db-path", help="Absolute path to zotero.sqlite")
    parser.add_argument(
        "--venv",
        default=str(Path.home() / ".codex" / "tools" / "zotero-mcp" / "venv"),
        help="Dedicated virtual environment directory",
    )
    parser.add_argument(
        "--package-spec",
        default="zotero-mcp-server",
        help="pip requirement to install (default: zotero-mcp-server)",
    )
    parser.add_argument("--skip-install", action="store_true", help="Reuse an existing environment")
    parser.add_argument(
        "--allow-api-offline",
        action="store_true",
        help="Write configuration even when Zotero is not currently reachable",
    )
    args = parser.parse_args()

    if sys.version_info < MIN_PYTHON:
        fail(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer is required.")

    codex = detect_codex(args.codex)
    database = detect_database(args.db_path)
    codex_home = Path(args.codex_home).expanduser().resolve() if args.codex_home else Path.home() / ".codex"
    venv_dir = Path(args.venv).expanduser().resolve()
    venv_python, zotero_mcp = venv_paths(venv_dir)

    print(f"Codex CLI: {codex}")
    print(f"CODEX_HOME: {codex_home}")
    print(f"Zotero database: {database}")
    print(f"Virtual environment: {venv_dir}")
    check_local_api(args.allow_api_offline)

    if not args.skip_install:
        if not venv_python.is_file():
            venv_dir.parent.mkdir(parents=True, exist_ok=True)
            run([sys.executable, "-m", "venv", str(venv_dir)])
        run([str(venv_python), "-m", "pip", "install", args.package_spec])

    if not zotero_mcp.is_file():
        fail(f"Zotero MCP executable is missing after installation: {zotero_mcp}")

    codex_env = os.environ.copy()
    codex_env["CODEX_HOME"] = str(codex_home)
    run(
        [
            str(codex),
            "mcp",
            "add",
            "zotero",
            "--env",
            "ZOTERO_LOCAL=true",
            "--env",
            "ZOTERO_NO_CLAUDE=true",
            "--env",
            f"ZOTERO_DB_PATH={database}",
            "--env",
            "PYTHONUTF8=1",
            "--",
            str(zotero_mcp),
        ],
        env=codex_env,
    )
    run([str(codex), "mcp", "get", "zotero"], env=codex_env)

    print("PASS: Zotero MCP is configured globally for Codex.")
    print(f"Verify with: {venv_python} scripts/verify_local.py")
    print("Restart Codex Desktop or the IDE extension before using the new tools.")


if __name__ == "__main__":
    main()
