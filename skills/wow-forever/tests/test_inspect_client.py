import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "inspect_client.py"


class ClientInventoryTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="private-install-")
        self.addCleanup(temporary.cleanup)
        self.program_files = Path(temporary.name)
        self.install = self.program_files / "World of Warcraft"
        self.client = self.install / "_forever_"
        self.write(self.client / "Wow.exe", "Synthetic executable placeholder")

    def write(self, path, contents):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8-sig")

    def run_cli(self, *arguments, env=None, expected_status=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, arguments)],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        self.assertEqual(result.returncode, expected_status, result.stderr)
        self.assertEqual(result.stderr, "")
        for private in ("private-install", "example-account", "example-realm", "example-character", "sensitive-content"):
            self.assertNotIn(private, result.stdout)
        return json.loads(result.stdout)

    def test_inventory_filters_build_and_matches_tocs(self):
        self.write(self.client / ".flavor.info", "Product Flavor!STRING:0\nwowf\n")
        self.write(
            self.install / ".build.info",
            "Product!STRING:0|Version!STRING:0|Active!DEC:1\n"
            "wow|12.0.7.100000|1\n"
            "wowf|1.60.0.1000|0\n"
            "wowf|1.60.1.2000|1\n",
        )
        addons = self.client / "Interface" / "AddOns"
        self.write(addons / "Generic" / "Generic.toc", "## Interface: 120107, 16001, 50504, 16001\n")
        self.write(addons / "Specific" / "Specific_Camelot.toc", "## Interface: 16001\n")
        self.write(addons / "Specific" / "Specific-Forever.toc", "## Interface: 16000\n")
        self.write(addons / "Specific" / "Specific.toc", "## Interface: 120107\n")
        self.write(addons / "OtherFlavor" / "OtherFlavor_Classic.toc", "## Interface: 11509\n")
        self.write(addons / "OtherFlavor" / "addon.lua", "error('must-never-run')")
        account = self.client / "WTF" / "Account" / "example-account"
        character = account / "example-realm" / "example-character"
        self.write(account / "edit-mode-cache-account.txt", "sensitive-content")
        self.write(account / "bindings-cache.wtf", "sensitive-content")
        self.write(character / "click-bindings-cache.txt", "sensitive-content")
        self.write(character / "edit-mode-cache-character.old", "sensitive-content")
        self.write(character / "macros-cache.txt", "sensitive-content")

        result = self.run_cli(self.install)
        self.assertEqual(self.run_cli(self.client), result)
        self.assertEqual(result["client"], {
            "flavor": "Forever", "product": "wowf", "version": "1.60.1.2000", "interface": 16001,
        })
        self.assertEqual(result["addons"], [
            {"folder": "Generic", "tocs": [
                {"file": "Generic.toc", "interfaces": [16001, 50504, 120107], "matches_client_interface": True},
            ]},
            {"folder": "OtherFlavor", "tocs": []},
            {"folder": "Specific", "tocs": [
                {"file": "Specific_Camelot.toc", "interfaces": [16001], "matches_client_interface": True},
                {"file": "Specific-Forever.toc", "interfaces": [16000], "matches_client_interface": False},
            ]},
        ])
        self.assertEqual(result["profiles"], {
            "account": {"edit_mode": True, "bindings": True},
            "character": {"edit_mode": False, "bindings": True},
        })

    def test_default_location_with_unknown_version(self):
        toc = self.client / "Interface" / "AddOns" / "Example" / "Example.toc"
        self.write(toc, "## Interface: 16001\n")
        self.write(self.install / ".build.info", "Product|Version\nwow|12.0.7.100000\n")
        env = {**os.environ, "ProgramFiles(x86)": str(self.program_files)}
        result = self.run_cli(env=env)
        self.assertIsNone(result["client"]["version"])
        self.assertIsNone(result["addons"][0]["tocs"][0]["matches_client_interface"])
        self.assertEqual(result["profiles"], {
            "account": {"edit_mode": False, "bindings": False},
            "character": {"edit_mode": False, "bindings": False},
        })

    def test_path_errors_are_anonymous(self):
        invalid = self.client / "example-character"
        self.assertEqual(self.run_cli(invalid, expected_status=1), {"status": "client_not_found"})
        self.assertEqual(self.run_cli(self.client, invalid, expected_status=2), {"status": "invalid_arguments"})

    def test_conflicting_flavor_is_rejected(self):
        self.write(self.client / ".flavor.info", "Product Flavor!STRING:0\nwow_classic\n")
        self.assertEqual(self.run_cli(self.client, expected_status=1), {"status": "client_not_found"})


if __name__ == "__main__":
    unittest.main()
