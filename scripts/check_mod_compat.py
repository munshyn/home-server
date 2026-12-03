#!/usr/bin/env python3
"""Check whether the mods in an itzg/minecraft-server compose file exist for a Minecraft version.

Reads TYPE, VERSION and MODRINTH_PROJECTS from a docker-compose.yml and asks the
Modrinth API, for each project, whether a build exists for that game version and
loader. Useful before upgrading Minecraft: run it with --version <new> to see
what would break.

Usage:
    python scripts/check_mod_compat.py services/minecraft-explore/docker-compose.yml
    python scripts/check_mod_compat.py services/minecraft-explore/docker-compose.yml --version 26.4

Exit code: 0 if every mod has a build the compose file will accept, 1 otherwise.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.modrinth.com/v2"
HEADERS = {"User-Agent": "home-server-mod-check/1.0"}
TYPE_RANK = {"release": 0, "beta": 1, "alpha": 2}


def get(path: str, **params: object) -> object:
    query = urllib.parse.urlencode({k: json.dumps(v) if isinstance(v, list) else v for k, v in params.items()})
    url = f"{API}{path}" + (f"?{query}" if query else "")
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as resp:
        return json.load(resp)


def parse_compose(text: str) -> tuple[str | None, str | None, list[tuple[str, str]]]:
    """Return (TYPE, VERSION, [(slug, allowed_type), ...]) from a compose file's environment."""

    def scalar(key: str) -> str | None:
        m = re.search(rf"^\s*{key}:\s*\"?([^\"\n#]+?)\"?\s*(#.*)?$", text, re.MULTILINE)
        return m.group(1).strip() if m else None

    projects: list[tuple[str, str]] = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^\s*MODRINTH_PROJECTS:\s*\|", line):
            key_indent = len(line) - len(line.lstrip())
            for entry in lines[i + 1:]:
                if entry.strip() and len(entry) - len(entry.lstrip()) <= key_indent:
                    break  # dedent: end of the block
                item = entry.split("#", 1)[0].strip()
                if not item:
                    continue
                slug, _, suffix = item.partition(":")
                projects.append((slug, suffix if suffix in TYPE_RANK else "release"))
            break
    return scalar("TYPE"), scalar("VERSION"), projects


def check(slug: str, allowed: str, game_version: str, loader: str) -> tuple[str, str]:
    """Return (status, detail) for one project."""
    try:
        versions = get(f"/project/{slug}/version", loaders=[loader], game_versions=[game_version])
    except urllib.error.HTTPError as err:
        return ("ERROR", f"HTTP {err.code} (check the slug)")

    if not versions:
        # Report the newest game version the project does support, to show how far behind it is.
        all_versions = get(f"/project/{slug}/version", loaders=[loader])
        supported = {gv for v in all_versions for gv in v["game_versions"]}
        order = [t["version"] for t in get("/tag/game_version") if t["version_type"] == "release"]
        newest = next((gv for gv in order if gv in supported), "none")
        return ("MISSING", f"newest supported: {newest}")

    best = min(versions, key=lambda v: TYPE_RANK[v["version_type"]])
    if TYPE_RANK[best["version_type"]] > TYPE_RANK[allowed]:
        return ("BLOCKED", f"only {best['version_type']} builds; add ':{best['version_type']}' to allow")
    return ("OK", f"{best['version_number']} ({best['version_type']})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("compose", type=Path, help="path to a docker-compose.yml")
    parser.add_argument("--version", help="game version to check (default: VERSION from the file)")
    parser.add_argument("--loader", help="mod loader (default: TYPE from the file, lowercased)")
    args = parser.parse_args()

    mc_type, mc_version, projects = parse_compose(args.compose.read_text(encoding="utf-8"))
    game_version = args.version or mc_version
    loader = (args.loader or mc_type or "fabric").lower()
    if not game_version:
        parser.error("no VERSION in the compose file; pass --version")
    if not projects:
        print("No MODRINTH_PROJECTS found.")
        return 0

    print(f"Checking {len(projects)} mods for Minecraft {game_version} ({loader})\n")
    failures = 0
    for slug, allowed in projects:
        status, detail = check(slug, allowed, game_version, loader)
        failures += status != "OK"
        print(f"  {status:8} {slug:32} {detail}")

    print(f"\n{len(projects) - failures}/{len(projects)} ready" + (f", {failures} need attention" if failures else ""))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
