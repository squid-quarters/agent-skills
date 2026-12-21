"""Check the listening edit independently of any voice or network."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import listening
import reader


class ListeningEdit(unittest.TestCase):
    def setUp(self):
        self.source = reader.plan(reader.read(reader.SKILL / "fixtures/field-report.json"))
        self.edit = listening.draft(self.source)
        self.changes = self.edit["changes"]

    def review(self):
        for key in ("toc", "note", "row", "sources"):
            self.changes[key] = {"action": "reference"}
        self.changes["folio"] = {"action": "drop"}
        self.changes["opening"] = {"action": "rewrite", "text": "Outside the tidal flats we counted "
                                   "42 nests this spring, up from 28 last spring.",
                                   "narration": "Outside the tidal flats we counted forty-two nests "
                                   "this spring, up from twenty-eight last spring."}

    def test_review_required_even_if_a_flag_is_deleted(self):
        self.assertEqual(set(self.changes), {"toc", "note", "row", "sources", "opening", "folio"})
        with self.assertRaisesRegex(ValueError, "review"):
            listening.apply(self.source, self.edit)
        self.review()
        del self.changes["note"]
        with self.assertRaisesRegex(ValueError, "note"):
            listening.apply(self.source, self.edit)

    def test_clean_copy_and_reference_boundaries(self):
        self.review()
        doc, refs = listening.apply(self.source, self.edit)
        self.assertEqual([s["id"] for s in doc["sections"]], ["north"])
        self.assertEqual([p["id"] for p in reader.passages(doc)], ["opening", "close"])
        self.assertIn("forty-two", reader.passages(doc)[0]["narration"])
        self.assertIn("[1]", self.source["sections"][1]["passages"][0]["text"])
        self.assertEqual([p["id"] for s in refs for p in s["passages"]], ["entry", "note", "row", "cite"])
        self.changes["opening"] = dict(action="rewrite", text="New sentence.", retain=True)
        doc, refs = listening.apply(self.source, self.edit)
        self.assertEqual(reader.passages(doc)[0]["narration"], "New sentence.")
        self.assertEqual(refs[1]["passages"][0]["id"], "opening")

    def test_reject_stale_unknown_ambiguous_or_empty(self):
        self.review()
        for key, change in [
            ("unrelated", {"action": "drop"}), ("row", {"action": "delete"}),
            ("entry", {"action": "keep"}), ("opening", {"action": "rewrite", "text": " "}),
            ("opening", {"action": "reference", "text": "bad"}),
            ("north", {"action": "rewrite", "text": "bad"}),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                listening.apply(self.source, {**self.edit, "changes": {**self.changes, key: change}})
        with self.assertRaises(ValueError):
            listening.apply(self.source, {**self.edit, "changes": {
                key: {"action": "reference"} for key in ("north", "toc", "sources")}})
        self.source["sections"][0]["passages"][0]["text"] += "a"
        with self.assertRaisesRegex(ValueError, "changed"):
            listening.apply(self.source, self.edit)

    def test_read_only_material_is_escaped_and_untimed(self):
        self.source["sections"][1]["passages"][1]["text"] += " </details><script>alert(1)</script>"
        self.edit = listening.draft(self.source)
        self.changes = self.edit["changes"]
        self.review()
        doc, refs = listening.apply(self.source, self.edit)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            reader.render(doc, {"tracks":[{"src":"media/a.m4a","id":"a","start_ms":0}],
                                "cues":[{"id":p["id"],"track":"a","start_ms":i,"end_ms":i+1}
                                        for i,p in enumerate(reader.passages(doc))]}, root, 2, refs)
            page = (root / "index.html").read_text()
            self.assertIn('id="reference-note"', page)
            self.assertNotIn('id="content-note"', page)
            self.assertIn("&lt;script&gt;", page)
            self.assertNotIn("<script>alert", page)
            self.assertNotIn("Page 2 of 3", page)
            self.assertIn("Table of Contents", page)
            self.assertNotIn('href="#content-toc"', page)

    def test_cli_requires_a_decision_before_voices_load(self):
        import contextlib
        import io
        from unittest.mock import patch
        import spoken

        with tempfile.TemporaryDirectory() as tmp, patch.object(spoken, "generate") as generate:
            root = Path(tmp)
            source = reader.SKILL / "fixtures/field-report.json"
            edits = reader.SKILL / "fixtures/field-report.edits.json"
            def run(*args):
                with patch.object(sys, "argv", ["spoken.py", *map(str, args)]), \
                        contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    spoken.main()

            run("edit", source, "--out", root / "draft")
            self.assertEqual(reader.read(root / "draft/edits.json"), self.edit)
            run("preview", source, "--edits", edits, "--out", root / "copy")
            script = (root / "copy/narration.txt").read_text(encoding="utf-8")
            self.assertIn("forty-two", script)
            self.assertNotIn("Table of Contents", script)
            self.assertNotIn("Note 1.", script)
            self.assertNotIn("Field log", script)
            self.assertIn("Field log", (root / "copy/references.json").read_text(encoding="utf-8"))
            for command in ("sample", "build"):
                args = (command, source, "--models", root / "models", "--out", root / command)
                for options in ((), ("--edits", edits, "--verbatim"), ("--edits", root / "draft/edits.json")):
                    with self.assertRaises(SystemExit):
                        run(*args, *options)
                generate.assert_not_called()
                run(*args, "--edits", edits)
                self.assertEqual(generate.call_args.args[0], reader.read(root / "copy/plan.json"))
                self.assertEqual(generate.call_args.args[-1], reader.read(root / "copy/references.json"))
                run(*args, "--verbatim")
                self.assertEqual(generate.call_args.args[0], self.source)
                generate.reset_mock()

    def test_text_extractions_flag_printed_contents_and_interruptions(self):
        import spoken
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.txt"
            path.write_text("Table of Contents\n\nBackground ........ iv\n\n"
                            "The observers waited.\nNote 1. Counts exclude the shallows.\n"
                            "The tide returned.\n\nTable of Contents\nIntroduction .... 2\nDecisions .... 6\n\n"
                            "We took note of the birds.\n\nThe index rose by a third.\n\nI wondered … I could try again.", encoding="utf-8")
            source = spoken.document(path)
            work = listening.draft(source)
            self.assertEqual(list(work["changes"]), [f"section-1-p-{i}" for i in (1, 2, 3, 4)])
            with self.assertRaisesRegex(ValueError, "review"):
                listening.apply(source, work)
            work["changes"] = {k: {"action": "keep"} for k in work["changes"]}
            self.assertEqual(listening.apply(source, work), (source, []))
