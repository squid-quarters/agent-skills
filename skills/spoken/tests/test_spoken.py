"""Exercise the local narration path without installing weights or reaching a service."""
import contextlib
import hashlib
import io
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import spoken
import upgrade


class SpokenTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "Field notes.txt"
        self.source.write_text("# East\nOne line\ncontinued.\n\nAgain.\n\n# West\nAgain.\n\nAgain.",
                               encoding="utf-8")
        self.models = self.root / "models"
        self.out = self.root / "site"

    def test_plain_text(self):
        doc = spoken.document(self.source)
        self.assertEqual(doc["title"], "Field notes")
        self.assertEqual([s["heading"] for s in doc["sections"]], ["East", "West"])
        parts = spoken.reader.passages(doc)
        self.assertEqual([p["narration"] for p in parts],
                         ["One line continued.", "Again.", "Again.", "Again."])
        self.assertEqual(len(set(p["id"] for p in parts)), 4)
        self.source.write_text("First paragraph.\n\nLast paragraph.", encoding="utf-8")
        self.assertEqual(len(spoken.document(self.source)["sections"]), 1)
        self.source.write_text("# Empty\n# Next\nText", encoding="utf-8")
        with self.assertRaises(ValueError):
            spoken.document(self.source)

    def test_narration_override_and_language(self):
        doc = spoken.document(self.source)
        data = self.root / "book.json"
        doc["sections"][0]["passages"][0]["narration"] = "One line, continued."
        spoken.reader.write(data, doc)
        self.assertEqual(spoken.document(data), doc)
        doc["lang"] = "fr"
        spoken.reader.write(data, doc)
        with self.assertRaisesRegex(ValueError, "English"):
            spoken.document(data)

    def test_verified_cache_only(self):
        files = {"a": (2, hashlib.sha256(b"ok").hexdigest())}
        with patch.object(spoken, "FILES", files), patch.object(spoken, "download") as download:
            with self.assertRaisesRegex(ValueError, "setup"):
                spoken.verify(self.models)
            download.assert_not_called()
            download.side_effect = lambda name, target: target.write_bytes(b"no")
            with self.assertRaisesRegex(ValueError, "checksum"):
                spoken.setup(self.models)
            self.assertFalse((self.models / "a").exists())
            download.side_effect = lambda name, target: target.write_bytes(b"ok")
            spoken.setup(self.models)
            download.reset_mock()
            spoken.setup(self.models)
            download.assert_not_called()
            (self.models / "a").write_bytes(b"no")
            with self.assertRaisesRegex(ValueError, "checksum"):
                spoken.setup(self.models)
            download.assert_not_called()
            self.assertEqual((self.models / "a").read_bytes(), b"no")

    def test_failed_build_is_private(self):
        doc = spoken.document(self.source)
        with (patch.object(spoken, "load_engine", return_value=object()),
              patch.object(spoken.shutil, "which", return_value=True),
              patch.object(spoken, "speak", side_effect=ValueError("bad audio")) as speak,
              contextlib.redirect_stdout(io.StringIO())):
            with self.assertRaisesRegex(ValueError, "bad audio"):
                spoken.generate(doc, self.models, self.out, "af_heart", 0.96, False)
            self.assertFalse(self.out.exists())
            self.assertFalse(speak.call_args.args[-1].parent.exists())

    def test_preview_uses_first_passage_only(self):
        doc = spoken.document(self.source)
        with (patch.object(spoken, "load_engine", return_value=object()),
              patch.object(spoken, "speak") as speak, contextlib.redirect_stdout(io.StringIO())):
            speak.side_effect = lambda *args: args[-1].write_bytes(b"stub")
            spoken.generate(doc, self.models, self.out, "am_michael", 1, True)
            self.assertEqual(speak.call_count, 1)
            self.assertEqual(speak.call_args.args[1], "One line continued.")
            self.assertEqual((self.out / "am_michael.wav").read_bytes(), b"stub")
            with self.assertRaisesRegex(ValueError, "already exists"):
                spoken.generate(doc, self.models, self.out, "af_heart", 1, True)
            self.assertEqual(speak.call_count, 1)

    @staticmethod
    def speak_fixture(engine, text, voice, speed, pause, path):
        with wave.open(str(path), "wb") as clip:
            clip.setparams((1, 2, 24000, 0, "NONE", ""))
            clip.writeframes(struct.pack("<hh", -12000, 12000) * 1200 + b"\0\0" * (24 * pause))

    def assert_motion(self, site, bird, voice):
        page = (site / "index.html").read_text(encoding="utf-8")
        offsets = [page.index(f'src="{name}"') for name in ("player.js", *upgrade.SCRIPTS)]
        self.assertEqual(offsets, sorted(offsets))
        self.assertIn('id="restartOrigin" hidden style="display:none" data-play data-seek="0"', page)
        self.assertIn('href="motion.css"', page)
        self.assertNotIn("ribbon.js", page)
        for name in upgrade.EXTRA_FILES:
            self.assertEqual((site / name).read_bytes(), (upgrade.ASSETS / name).read_bytes())
        data = (site / "envelope.js").read_text(encoding="utf-8").splitlines()
        speech = json.loads(data[0].removeprefix("window.speech = ").removesuffix(";"))
        settings = json.loads(data[1].removeprefix("window.spokenPreview = ").removesuffix(";"))
        self.assertEqual(settings, {"art": bird, "voice": voice})
        duration = sum(t["duration_ms"] for t in spoken.reader.read(site / "timeline.json")["tracks"])
        self.assertEqual(speech["rate"], 60)
        self.assertEqual(len(speech["samples"]), (duration * 60 + 999) // 1000)
        self.assertEqual(len(speech["bars"]), 160)
        self.assertGreater(max(speech["samples"]), 0)
        self.assertEqual(max(speech["bars"]), 1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/FFprobe unavailable")
    def test_build_adds_motion_and_actual_voice(self):
        for options, bird, credit in (([], "raspberry", "Kokoro Heart"),
                                      (["--bird", "kumquat", "--voice", "bm_george"],
                                       "kumquat", "Kokoro George")):
            with self.subTest(bird=bird):
                site = self.root / bird
                args = ["spoken.py", "build", str(self.source), "--models", str(self.models),
                        "--out", str(site), *options]
                with (patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()),
                      patch.object(spoken, "load_engine", return_value=object()),
                      patch.object(spoken, "speak", side_effect=self.speak_fixture)):
                    spoken.main()
                self.assert_motion(site, bird, credit)
                data = spoken.reader.read(site / "timeline.json")
                self.assertEqual(len(data["tracks"]), 1)
                self.assertTrue(data["tracks"][0]["src"].endswith(".m4a"))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/FFprobe unavailable")
    def test_envelope_failure_keeps_build_private(self):
        doc = spoken.document(self.source)
        with (patch.object(spoken, "load_engine", return_value=object()),
              patch.object(spoken, "speak", side_effect=self.speak_fixture),
              patch.object(upgrade, "write_envelope", side_effect=ValueError("cannot decode"))):
            with self.assertRaisesRegex(ValueError, "cannot decode"):
                spoken.generate(doc, self.models, self.out, "af_heart", 0.96, False)
        self.assertFalse(self.out.exists())
        self.assertEqual(list(self.root.glob(".reader-*")), [])

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg unavailable")
    def test_upgrade_copies_a_standard_export(self):
        site = self.root / "standard"
        site.mkdir()
        spoken.reader.demo(site)
        # Older standard readers lack the embedded notice for the new player.
        index = site / "index.html"
        page = index.read_text(encoding="utf-8")
        index.write_text(page[:page.index("<!--")] + page[page.index("<html "):], encoding="utf-8")
        old_player = site / "player.js"
        old_player.write_bytes(b"/* Previous player version */\n" + old_player.read_bytes())
        original = {p.relative_to(site): p.read_bytes() for p in site.rglob("*") if p.is_file()}
        result = subprocess.run(
            [sys.executable, "-B", str(upgrade.__file__), str(site),
             "--out", str(self.out)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_motion(self.out, "raspberry", "")
        self.assertEqual((self.out / "LICENSE").read_bytes(),
                         (spoken.reader.SKILL / "LICENSE").read_bytes())
        self.assertEqual({p.relative_to(site): p.read_bytes() for p in site.rglob("*") if p.is_file()},
                         original)
        self.assertEqual((self.out / "player.js").read_bytes(), (upgrade.ASSETS / "player.js").read_bytes())
        for path, contents in original.items():
            if path not in (Path("index.html"), Path("player.js")):
                self.assertEqual((self.out / path).read_bytes(), contents)
        with self.assertRaisesRegex(ValueError, "already exists"):
            upgrade.upgrade(site, self.out)

    def test_upgrade_rejects_mismatched_media_and_embedded_timeline(self):
        site = self.root / "standard"
        site.mkdir()
        spoken.reader.demo(site)
        tracks = spoken.reader.read(site / "timeline.json")["tracks"]
        audio = site / tracks[0]["src"]
        with audio.open("ab") as writable:
            writable.write(b"changed")
        with self.assertRaisesRegex(ValueError, "hash does not match"):
            upgrade.upgrade(site, self.out)
        index = site / "index.html"
        duration = sum(track["duration_ms"] for track in tracks)
        page = index.read_text(encoding="utf-8")
        index.write_text(page.replace(f'"duration": {duration}', '"duration": 1'), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Embedded timeline does not match"):
            upgrade.upgrade(site, self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual(list(self.root.glob(".spoken-*")), [])
