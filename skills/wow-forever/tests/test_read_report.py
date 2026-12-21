import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "read_report.py"
VALID_REPORT = "FK1|71542|WARRIOR|2|1,0,s100,none;85,123,i124,known;97,202,other,unknown;180,0,macro,none"


class ReportReaderTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="private-profile-")
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "private-character" / "ForeverKit.lua"
        self.path.parent.mkdir()

    def run_cli(self, *args, expected_status=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, args)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, expected_status, result.stderr)
        self.assertEqual(result.stderr, "")
        for secret in ("private-profile", "private-character", "ForeverKit.lua", "secret-content"):
            self.assertNotIn(secret, result.stdout)
        return json.loads(result.stdout)

    def write_saved_variables(self, report):
        self.path.write_text(
            'ForeverKitCharacter = {\n'
            '\t["settings"] = { ["label"] = "secret-content { }" },\n'
            f'\t["report"] = "{report}", -- secret-content\n'
            '}\n',
            encoding="utf-8-sig",
        )

    def test_portable_example(self):
        sample = SCRIPT.parents[1] / "fixtures" / "warrior.lua"
        result = self.run_cli(sample)
        self.assertEqual((result["class_token"], result["spec_group"]), ("WARRIOR", 2))
        slots = {s["physical_slot"]: s for s in result["slots"]}
        self.assertEqual(slots[61]["live_action"], {"type": "macro"})
        self.assertEqual(slots[85]["live_action"], {"type": "empty"})
        self.assertEqual(slots[85]["approved_spell_availability"], "known")
        self.assertEqual(slots[85]["approved_spell_id"], 222)
        self.assertEqual(slots[97]["live_action"], {"type": "spell", "id": 222})
        self.assertEqual(slots[97]["approved_spell_id"], 222)

    def test_literal_report_is_decoded_into_structured_state(self):
        self.write_saved_variables(VALID_REPORT)
        result = self.run_cli(self.path)
        self.assertEqual(result, {
            "status": "ok",
            "report_version": "FK1",
            "game_build": 71542,
            "class_token": "WARRIOR",
            "spec_group": 2,
            "slots": [
                {"physical_slot": 1, "approved_spell_id": 0, "live_action": {"type": "spell", "id": 100},
                 "approved_spell_availability": "none"},
                {"physical_slot": 85, "approved_spell_id": 123, "live_action": {"type": "item", "id": 124},
                 "approved_spell_availability": "known"},
                {"physical_slot": 97, "approved_spell_id": 202, "live_action": {"type": "other"},
                 "approved_spell_availability": "unknown"},
                {"physical_slot": 180, "approved_spell_id": 0, "live_action": {"type": "macro"},
                 "approved_spell_availability": "none"},
            ],
        })

    def test_saved_array_entries_and_nested_keys(self):
        self.path.write_text(
            'ForeverKitCharacter = {\n'
            '["specs"] = {nil, {["saved"] = {[85] = 222, [97] = 222,},}, -- [2]\n},\n'
            '["paused"] = false,\n'
            f'["report"] = "{VALID_REPORT}",\n'
            '}\n', encoding="utf-8")
        self.assertEqual(self.run_cli(self.path)["spec_group"], 2)

    def test_empty_report_and_non_warrior_boundary_slots(self):
        self.write_saved_variables("FK1|71542|EVOKER|1|")
        self.assertEqual(self.run_cli(self.path)["slots"], [])
        self.write_saved_variables("FK1|71542|EVOKER|1|72,0,empty,none;145,3,s3,known")
        self.assertEqual([slot["physical_slot"] for slot in self.run_cli(self.path)["slots"]], [72, 145])

    def test_malformed_reports_fail_closed(self):
        for report in (
            "FK2|71542|WARRIOR|2|",
            "FK1|secret-content|WARRIOR|2|",
            "FK1|71542|warrior|2|",
            "FK1|71542|WARRIOR|3|",
            "FK1|71542|WARRIOR|2|73,0,s100,none;073,0,empty,none",
            "FK1|71542|WARRIOR|2|109,0,empty,none",
            "FK1|71542|MAGE|2|73,0,empty,none",
            "FK1|71542|MAGE|2|1,0,empty,known",
            "FK1|71542|MAGE|2|1,9,empty,none",
            "FK1|71542|MAGE|2|1,9,i0,known",
            "FK1|71542|MAGE|2|1,9,macro:secret-content,known",
            "FK1|71542|MAGE|2|1,9,macro,known;",
            "FK1|71542|MAGE|2|1,9,macro,known|",
        ):
            with self.subTest(report=report):
                self.write_saved_variables(report)
                self.assertEqual(self.run_cli(self.path, expected_status=1), {"status": "invalid_report"})

    def test_duplicate_and_nonliteral_report_fields_fail_closed(self):
        literal = f'["report"] = "{VALID_REPORT}"'
        for table_contents in (
            f'{literal},\n{literal}',
            f'{literal},\n["\\114eport"] = "FK1|71542|WARRIOR|2|85,123,s123,known",',
            f'["settings"] = true\n{literal}',
            f'["settings"] = getSettings(),\n{literal}',
            f'["specs"] = {{["broken"] = 1 2}},\n{literal}',
            f'{literal},\nreport = "secret-content"',
            f'{literal},\n["report"] = getReport()',
            f'{literal} .. "secret-content"',
            f'--[[\n{literal}\n]]',
            f'["nested"] = {{\n{literal}\n}}',
        ):
            with self.subTest(table_contents=table_contents):
                self.path.write_text(f"ForeverKitCharacter = {{\n{table_contents}\n}}\n", encoding="utf-8")
                self.assertEqual(self.run_cli(self.path, expected_status=1), {"status": "invalid_report"})

    def test_unreadable_and_oversized_files_are_anonymous(self):
        self.assertEqual(self.run_cli(self.path, expected_status=1), {"status": "report_unreadable"})
        self.assertEqual(self.run_cli(self.path, "secret-content", expected_status=2), {"status": "invalid_arguments"})
        self.path.write_bytes(b" " * (64 * 1024 + 1))
        self.assertEqual(self.run_cli(self.path, expected_status=1), {"status": "invalid_report"})


if __name__ == "__main__":
    unittest.main()
