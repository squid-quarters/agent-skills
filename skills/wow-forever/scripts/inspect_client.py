"""Print a read-only addon inventory of a WoW: Forever client."""

import argparse
import csv
import json
import os
from pathlib import Path
import re


CLIENT_FOLDER = "_forever_"
PRODUCT = "wowf"
INTERFACE_LINE = re.compile(r"^\s*##\s*Interface:\s*(.*)", re.IGNORECASE)
BUILD_VERSION = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,6}){3}")


def find_client(explicit_path):
    if explicit_path is not None:
        candidates = [Path(explicit_path)]
    else:
        candidates = [
            Path(path) / "World of Warcraft"
            for variable in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432")
            if (path := os.environ.get(variable))
        ]

    for candidate in candidates:
        client = candidate if candidate.name.casefold() == CLIENT_FOLDER else candidate / CLIENT_FOLDER
        if not (client / "Wow.exe").is_file():
            continue
        flavor_info = client / ".flavor.info"
        if flavor_info.is_file():
            with flavor_info.open(encoding="utf-8-sig", errors="replace") as stream:
                stream.readline()  # Product Flavor column header.
                if stream.readline().strip() != PRODUCT:
                    continue
        return client
    return None


def read_build_version(client):
    for build_info in (client.parent / ".build.info", client / ".build.info"):
        if not build_info.is_file():
            continue
        with build_info.open(encoding="utf-8-sig", errors="replace", newline="") as stream:
            rows = csv.DictReader(stream, delimiter="|")
            rows.fieldnames = [name.split("!", 1)[0] for name in (rows.fieldnames or [])]
            for row in rows:
                version = row.get("Version") or ""
                if (
                    row.get("Product") == PRODUCT
                    and row.get("Active", "1") == "1"
                    and BUILD_VERSION.fullmatch(version)
                ):
                    return version
    return None


def addon_metadata(folder, client_interface):
    toc_files = {
        path.name.casefold(): path
        for path in folder.iterdir()
        if path.suffix.casefold() == ".toc" and path.is_file()
    }
    name = folder.name.casefold()
    # Keep flavor-specific declarations together if a package ships both names.
    matching_tocs = [
        toc_files[key]
        for flavor in ("camelot", "forever")
        for separator in ("_", "-")
        if (key := f"{name}{separator}{flavor}.toc") in toc_files
    ]
    generic = toc_files.get(f"{name}.toc")
    if not matching_tocs and generic:
        matching_tocs.append(generic)

    metadata = []
    for toc in matching_tocs:
        interfaces = set()
        with toc.open(encoding="utf-8-sig", errors="replace") as stream:
            for line in stream:
                if match := INTERFACE_LINE.match(line):
                    interfaces.update(
                        int(value)
                        for value in re.split(r"[,\s]+", match[1])
                        if re.fullmatch(r"[0-9]{1,8}", value)
                    )
        metadata.append({
            "file": toc.name,
            "interfaces": sorted(interfaces),
            "matches_client_interface": client_interface in interfaces if client_interface else None,
        })
    return {"folder": folder.name, "tocs": metadata}


def directories(parent):
    if parent.is_dir():
        yield from (path for path in parent.iterdir() if path.is_dir())


def profile_presence(client):
    accounts = list(directories(client / "WTF" / "Account"))
    characters = [
        character
        for account in accounts
        for realm in directories(account)
        for character in directories(realm)
    ]
    return {
        scope: {
            "edit_mode": any((folder / edit_mode_file).is_file() for folder in folders),
            "bindings": any(
                (folder / name).is_file()
                for folder in folders
                for name in ("bindings-cache.wtf", "click-bindings-cache.txt")
            ),
        }
        for scope, folders, edit_mode_file in (
            ("account", accounts, "edit-mode-cache-account.txt"),
            ("character", characters, "edit-mode-cache-character.txt"),
        )
    }


def inspect_client(client):
    version = read_build_version(client)
    client_interface = None
    if version:
        major, minor, patch, _build = map(int, version.split("."))
        client_interface = major * 10000 + minor * 100 + patch

    folders = sorted(directories(client / "Interface" / "AddOns"), key=lambda folder: folder.name.casefold())
    return {
        "status": "ok",
        "client": {
            "flavor": "Forever",
            "product": PRODUCT,
            "version": version,
            "interface": client_interface,
        },
        "addons": [addon_metadata(folder, client_interface) for folder in folders],
        "profiles": profile_presence(client),
    }


class InventoryParser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps({"status": "invalid_arguments"}))
        raise SystemExit(2)


def main():
    parser = InventoryParser(
        prog="inspect_client.py",
        description=__doc__,
    )
    parser.add_argument("path", nargs="?", help="Path to the _forever_ or World of Warcraft directory")
    args = parser.parse_args()
    try:
        client = find_client(args.path)
        if client is None:
            print(json.dumps({"status": "client_not_found"}))
            return 1
        inventory = inspect_client(client)
    except (OSError, ValueError, csv.Error):
        print(json.dumps({"status": "inspection_failed"}))
        return 1

    print(json.dumps(inventory, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
