import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
CLI = SKILL / "scripts/reader.py"
spec = importlib.util.spec_from_file_location("reader", CLI)
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.demo = self.root / "demo"
        self.plan = self.root / "plan"
        self.source = SKILL / "fixtures/tide-notes.json"
        self.run_cli("demo", "--out", self.demo)
        self.run_cli("plan", self.source, "--out", self.plan)
        self.doc = reader.read(self.plan / "plan.json")
        self.timeline = reader.read(self.demo / "timeline.json")

    def run_cli(self, *args, ok=True):
        run = subprocess.run([sys.executable, "-B", str(CLI), *map(str, args)],
                             cwd=self.root, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0 if ok else 1, run.stderr)
        return run

    def test_both_paths_and_exact_export(self):
        (self.demo / "tracks.csv").write_bytes((SKILL / "fixtures/tracks.csv").read_bytes())
        imported = self.root / "imported"
        self.run_cli("import", self.plan / "plan.json", self.demo / "tracks.csv",
                     SKILL / "fixtures/cues.csv", "--out", imported)
        self.run_cli("validate", self.plan / "plan.json", imported)
        observed = reader.read(imported / "timeline.json")
        self.assertEqual(observed["tracks"], self.timeline["tracks"])
        self.assertEqual(observed["cues"], self.timeline["cues"])
        self.assertEqual(observed["tracks"][1]["start_ms"], 12000)
        self.assertEqual((self.plan / "narration/mudline.txt").read_bytes(),
                         self.doc["sections"][0]["passages"][0]["text"].encode())
        (imported / "media/the-bank.wav").write_bytes(b"")
        self.run_cli("validate", self.plan / "plan.json", imported, ok=False)
        self.run_cli("demo", "--out", self.demo, ok=False)

    def test_millisecond_boundaries_come_from_cumulative_frames(self):
        doc = reader.plan(dict(version=1, id="test", title="T", sections=[
            dict(id="chapter", heading="S", passages=[
                dict(id=pid, text=pid) for pid in ("one", "two", "three")])]))
        clips = self.root / "clips"
        clips.mkdir()
        for p in reader.passages(doc):
            with wave.open(str(clips / (p["id"] + ".wav")), "wb") as wav:
                wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                wav.writeframes(b"\0\0" * 15)
        out = self.root / "fractional"
        (out / "media").mkdir(parents=True)
        data = reader.assemble(doc, clips, out)
        self.assertEqual(reader.validate(doc, data, out), 5)
        self.assertEqual([(c["start_ms"], c["end_ms"]) for c in data["cues"]],
                         [(0, 1), (1, 3), (3, 5)])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/FFprobe unavailable")
    def test_continuous_book_chapters_and_cues_share_one_clock(self):
        clips = self.root / "clips"
        clips.mkdir()
        self.doc["sections"][1]["heading"] = "Return #2; tide=low \\ bank"
        reader.write(self.plan / "plan.json", self.doc)
        for passage in reader.passages(self.doc):
            with wave.open(str(clips / (passage["id"] + ".wav")), "wb") as wav:
                wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                wav.writeframes(b"\0\0" * 12020)
        out = self.root / "book"
        self.run_cli("assemble", self.plan / "plan.json", clips, "--continuous", "--out", out)
        self.run_cli("validate", self.plan / "plan.json", out)
        manifest = reader.read(out / "timeline.json")
        track, = manifest["tracks"]
        boundaries = [i * 12020 * 1000 // 24000 for i in range(7)]
        self.assertEqual(track["duration_ms"], boundaries[-1])
        self.assertEqual([(c["track"], c["start_ms"], c["end_ms"]) for c in manifest["cues"]],
                         [(track["id"], a, b) for a, b in zip(boundaries, boundaries[1:])])
        media = out / track["src"]
        probe = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_chapters", "-show_streams", "-of", "json", str(media)]))
        self.assertEqual([s["codec_name"] for s in probe["streams"] if s["codec_type"] == "audio"], ["aac"])
        self.assertEqual([(c["tags"]["title"], c["start_time"]) for c in probe["chapters"]],
                         [("The bank", "0.000000"), ("Return #2; tide=low \\ bank", "1.502000")])
        contents = media.read_bytes()
        self.assertLess(contents.index(b"moov"), contents.index(b"mdat"))

    def test_continuous_reports_missing_encoder(self):
        with patch.object(shutil, "which", return_value=None), self.assertRaisesRegex(ValueError, "FFmpeg"):
            reader.assemble_continuous(self.doc, self.root, self.root)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/FFprobe unavailable")
    def test_continuous_rejects_broken_clip_without_publishing_output(self):
        (self.root / "mudline.wav").write_bytes(b"")
        out = self.root / "book"
        result = self.run_cli("assemble", self.plan / "plan.json", self.root, "--continuous", "--out", out, ok=False)
        self.assertIn("Invalid clip mudline.wav", result.stderr)
        self.assertFalse(out.exists())

    def test_first_clip_failure_preserves_input_diagnostic_and_atomic_output(self):
        clips = self.root / "clips"
        clips.mkdir()
        first = clips / "mudline.wav"
        out = self.root / "assembled"
        args = ("assemble", self.plan / "plan.json", clips, "--out", out)
        result = self.run_cli(*args, ok=False)
        self.assertIn("Missing or escaping media: mudline.wav", result.stderr)
        self.assertFalse(out.exists())

        for empty_file in (True, False):
            with self.subTest(empty_file=empty_file):
                if empty_file:
                    first.touch()
                else:
                    with wave.open(str(first), "wb") as wav:
                        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                result = self.run_cli(*args, ok=False)
                diagnostic = "empty or incomplete WAV header" if empty_file else "WAV has no PCM frames"
                self.assertIn(f"Invalid clip mudline.wav: {diagnostic}", result.stderr)
                self.assertNotIn("channels not specified", result.stderr)
                self.assertFalse(out.exists())

    def test_validation_rejects_changed_sources_media_or_coverage(self):
        variants = [
            ("wrong document", lambda d: d.update(document="wrong")),
            ("unknown anchor", lambda d: d["cues"][0].update(id="unknown")),
            ("duplicate anchor", lambda d: d["cues"][1].update(id="mudline")),
            ("overlap", lambda d: d["cues"][1].update(start_ms=3999)),
            ("zero width", lambda d: d["cues"][0].update(end_ms=0)),
            ("past track end", lambda d: d["cues"][2].update(end_ms=12001)),
            ("boolean time", lambda d: d["cues"][0].update(start_ms=False)),
            ("infinite time", lambda d: d["cues"][0].update(end_ms=float("inf"))),
            ("missing coverage", lambda d: d["cues"].pop()),
            ("conflicting coverage", lambda d: d["missing"].update(mudline="omitted")),
            ("track gap", lambda d: d["tracks"][1].update(start_ms=12001)),
            ("duration mismatch", lambda d: d["tracks"][0].update(duration_ms=12001)),
            ("remote media", lambda d: d["tracks"][0].update(src="https://example.org/x.wav")),
            ("traversal", lambda d: d["tracks"][0].update(src="media/../the-bank.wav")),
        ]
        for case, mutate in variants:
            with self.subTest(case=case):
                data = copy.deepcopy(self.timeline)
                mutate(data)
                with self.assertRaises(ValueError):
                    reader.validate(self.doc, data, self.demo)
        self.timeline["cues"].pop()
        self.timeline["missing"]["marker"] = "Omitted from recording"
        self.timeline["cues"][0]["start_ms"] = 1  # a deliberate silent gap
        self.assertEqual(reader.validate(self.doc, self.timeline, self.demo), 24000)

    def test_stable_ids_and_strict_clock(self):
        doc = dict(version=1, id="test", title="T", sections=[
            dict(heading="Bank", passages=[dict(text="One"), dict(text="Two")])])
        first = reader.plan(doc)
        doc["sections"][0]["passages"].insert(0, dict(text="New"))
        reordered = reader.plan(doc)
        self.assertEqual(reader.passages(first), reader.passages(reordered)[1:])
        doc["sections"][0]["passages"].append(dict(text="Two"))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            reader.plan(doc)
        self.assertEqual(reader.stamp("01:02:03.004"), 3723004)
        for bad in ("0.003", "00:00.0031", "00:60.000", "-00:01.000", "nan"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                reader.stamp(bad)

    def test_escaped_document_and_missing_reasons(self):
        trap = '</script><img src=x onerror="alert(1)">&{{first}}'
        self.doc["title"] = trap
        self.doc["sections"][0]["heading"] = trap
        self.doc["sections"][0]["passages"][0]["text"] = trap
        self.timeline["cues"].pop(0)
        self.timeline["missing"]["mudline"] = trap
        self.timeline["document"] = reader.fingerprint(self.doc)
        duration = reader.validate(self.doc, self.timeline, self.demo)
        reader.render(self.doc, self.timeline, self.demo, duration)

        class Page(HTMLParser):
            def __init__(self):
                super().__init__()
                self.tags = []
                self.text = []
                self.scripts = []
                self.timeline = None

            def handle_starttag(self, tag, attrs):
                self.tags.append(tag)
                if tag == "script":
                    self.scripts.append(dict(attrs))

            def handle_data(self, text):
                self.text.append(text)
                if self.lasttag == "script" and self.scripts[-1].get("id") == "timeline" and text.strip():
                    self.timeline = json.loads(text)

        page = Page()
        page.feed((self.demo / "index.html").read_text())
        self.assertNotIn("img", page.tags)
        self.assertEqual(page.scripts, [{"src": "player.js", "defer": None},
                                       {"type": "application/json", "id": "timeline"}])
        self.assertGreaterEqual(page.text.count(trap), 4)
        self.assertEqual(page.tags.count("audio"), 1)
        self.assertEqual(page.timeline["cues"][0], ["small-tracks", 4000, 8000])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Optional FFmpeg/FFprobe unavailable")
    def test_vbr_mp3_duration_checked_after_clean_decode(self):
        encoded = self.demo / "bank.mp3"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i",
                        str(self.demo / "media/the-bank.wav"), "-c:a", "libmp3lame",
                        "-q:a", "4", str(encoded)], check=True)
        tracks = self.demo / "tracks.csv"
        tracks.write_text("track_id,file\nthe-bank,bank.mp3\nthe-return,media/the-return.wav\n")
        imported = self.root / "compressed"
        self.run_cli("import", self.plan / "plan.json", tracks, SKILL / "fixtures/cues.csv",
                     "--out", imported)
        data = reader.read(imported / "timeline.json")
        self.assertGreaterEqual(data["tracks"][0]["duration_ms"], 12000)
        self.assertEqual(data["tracks"][0]["measured_by"], "ffprobe-format")
        self.run_cli("validate", self.plan / "plan.json", imported)

        probe = ["ffprobe", "-v", "error", "-select_streams", "a:0", "-of", "json"]
        duration_args = [*probe, "-show_entries", "format=duration", str(encoded)]
        duration = subprocess.check_output(duration_args)
        packets = json.loads(subprocess.check_output(
            [*probe, "-show_entries", "packet=pos,size", str(encoded)]))["packets"]
        previous, next_packet = packets[len(packets) // 2 - 1:len(packets) // 2 + 1]
        cut = int(next_packet["pos"])
        self.assertEqual(int(previous["pos"]) + int(previous["size"]), cut)
        truncated = encoded.read_bytes()[:cut]
        encoded.write_bytes(truncated)

        self.assertEqual(subprocess.check_output(duration_args), duration)
        clean_decode = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-abort_on", "empty_output",
             "-err_detect", "explode", "-i", str(encoded), "-map", "0:a:0", "-c:a", "pcm_s16le",
             "-f", "null", "-"], capture_output=True, check=True)
        self.assertEqual(clean_decode.stderr, b"")

        with self.subTest(command="import"):
            rejected = self.root / "rejected-mp3"
            result = self.run_cli("import", self.plan / "plan.json", tracks,
                                  SKILL / "fixtures/cues.csv", "--out", rejected, ok=False)
            self.assertIn("Decoded audio is shorter than the measured duration", result.stderr)
            self.assertFalse(rejected.exists())

        (imported / "media/the-bank.mp3").write_bytes(truncated)
        data["tracks"][0]["sha256"] = hashlib.sha256(truncated).hexdigest()
        reader.write(imported / "timeline.json", data)
        with self.subTest(command="validate"):
            result = self.run_cli("validate", self.plan / "plan.json", imported, ok=False)
            self.assertIn("Decoded audio is shorter than the measured duration", result.stderr)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Optional FFmpeg/FFprobe unavailable")
    def test_fast_start_aac_truncation_rejected_on_import_and_validation(self):
        encoded = self.demo / "bank.m4a"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i",
                        str(self.demo / "media/the-bank.wav"), "-c:a", "aac",
                        "-movflags", "+faststart", str(encoded)], check=True)
        tracks = self.demo / "tracks.csv"
        tracks.write_text("track_id,file\nthe-bank,bank.m4a\nthe-return,media/the-return.wav\n")
        imported = self.root / "aac"
        args = ("import", self.plan / "plan.json", tracks, SKILL / "fixtures/cues.csv")
        self.run_cli(*args, "--out", imported)
        self.run_cli("validate", self.plan / "plan.json", imported)

        probe = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", str(encoded)]
        duration = subprocess.check_output(probe)
        media = encoded.read_bytes()
        truncated = media[:len(media) // 2]
        encoded.write_bytes(truncated)
        self.assertEqual(subprocess.check_output(probe), duration)

        rejected = self.root / "rejected"
        result = self.run_cli(*args, "--out", rejected, ok=False)
        self.assertIn("Could not fully decode the-bank.m4a", result.stderr)
        self.assertFalse(rejected.exists())

        (imported / "media/the-bank.m4a").write_bytes(truncated)
        timeline = reader.read(imported / "timeline.json")
        # Make the hash match so this check proves decoding, not digest comparison.
        timeline["tracks"][0]["sha256"] = hashlib.sha256(truncated).hexdigest()
        reader.write(imported / "timeline.json", timeline)
        result = self.run_cli("validate", self.plan / "plan.json", imported, ok=False)
        self.assertIn("Could not fully decode the-bank.m4a", result.stderr)


if __name__ == "__main__":
    unittest.main()
