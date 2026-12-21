#!/usr/bin/env python3
"""Turn English prose into a static Spoken reader using local Kokoro voices."""

import argparse
import os
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import listening
import reader
from upgrade import BIRDS, DEFAULT_BIRD, enhance

ORIGIN = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL = "kokoro-v1.0.onnx"
VOICES = "voices-v1.0.bin"
FILES = {
    MODEL: (325532387, "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    VOICES: (28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}
LANGUAGES = {"af_heart": "en-us", "am_michael": "en-us", "bf_emma": "en-gb", "bm_george": "en-gb"}

VOICE_CREDITS = {
    "af_heart": "Kokoro Heart",
    "am_michael": "Kokoro Michael",
    "bf_emma": "Kokoro Emma",
    "bm_george": "Kokoro George",
}


def download(name, target):
    subprocess.run(["curl", "--disable", "--fail", "--location", "--proto", "=https",
                    "--max-time", "900", "--retry", "2", "--max-filesize", str(FILES[name][0]),
                    "--output", str(target), ORIGIN + name], check=True)


def check(path, name):
    size, sha = FILES[name]
    reader.need(not path.is_symlink() and path.is_file(), f"Missing regular {name}. Run setup.")
    reader.need(path.stat().st_size == size and reader.file_digest(path) == sha,
                f"Wrong size or checksum for {name}. Run setup in a fresh directory.")


def verify(models):
    for name in FILES:
        check(models / name, name)


def setup(models):
    reader.need(not models.resolve().is_relative_to(reader.SKILL), "Keep models outside the skill")
    models.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        path = models / name
        if path.exists() or path.is_symlink():
            check(path, name)
            continue
        with tempfile.TemporaryDirectory(prefix=".spoken-", dir=models) as tmp:
            part = Path(tmp) / name
            download(name, part)
            check(part, name)
            os.link(part, path)  # Never replace a file that appeared during download.


def document(source):
    if source.suffix.lower() == ".json":
        doc = reader.plan(reader.read(source))
        reader.need(doc["lang"].split("-")[0].lower() == "en", "These voices require English text")
        return doc
    reader.need(source.suffix.lower() == ".txt", "Use a UTF-8 .txt file or a version 1 .json document")
    sections = []
    body = source.read_text(encoding="utf-8-sig")
    for block in re.split(r"(?m)(?=^#[ \t]+)", body):
        if not block.strip():
            continue
        heading = source.stem
        if re.match(r"^#[ \t]+", block):
            line, _, block = block.partition("\n")
            heading = line[1:].strip()
        parts = re.split(r"\n(?:[ \t]*\n)+", block.strip())
        sid = f"section-{len(sections) + 1}"
        sections.append(dict(id=sid, heading=heading, passages=[
            dict(id=f"{sid}-p-{i}", text=" ".join(line.strip() for line in part.splitlines()))
            for i, part in enumerate(parts, 1)
        ]))
    return reader.plan(dict(version=1, id=reader.derived("book", source.stem),
                            title=source.stem, sections=sections))


def load_engine(models):
    verify(models)
    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise ValueError("Install scripts/requirements.txt in a Python 3.12 environment") from exc
    return Kokoro(str(models / MODEL), str(models / VOICES))


def speak(engine, text, voice, speed, pause_ms, path):
    import numpy as np

    samples, rate = engine.create(text, voice=voice, lang=LANGUAGES[voice], speed=speed)
    reader.need(rate == 24000 and samples.ndim == 1 and samples.size and np.isfinite(samples).all(),
                f"Invalid model output for {path.stem}")
    peak = float(np.max(np.abs(samples)))
    reader.need(peak > 0.0001, f"Silent audio for {path.stem}")
    pcm = (samples * (28500 / peak)).astype("<i2")
    with wave.open(str(path), "wb") as clip:
        clip.setparams((1, 2, rate, 0, "NONE", ""))
        clip.writeframes(pcm.tobytes())
        clip.writeframes(b"\0\0" * (rate * pause_ms // 1000))


def generate(doc, models, output, voice, speed, preview, bird=DEFAULT_BIRD, references=()):
    reader.need(0.5 <= speed <= 2, "Use a speed between 0.5 and 2")

    def render(root):
        if not preview:
            reader.need(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Install FFmpeg and FFprobe")
        engine = load_engine(models)
        if preview:
            text = doc["sections"][0]["passages"][0]["narration"]
            speak(engine, text, voice, speed, 0, root / f"{voice}.wav")
            return
        with tempfile.TemporaryDirectory(prefix="spoken-clips-") as scratch:
            clips = Path(scratch)
            for section in doc["sections"]:
                for passage in section["passages"]:
                    pause = 700 if passage is section["passages"][-1] else 350
                    speak(engine, passage["narration"], voice, speed, pause, clips / f"{passage['id']}.wav")
            reader.build(doc, lambda target: reader.assemble_continuous(doc, clips, target), root, references)
        timeline = reader.read(root / "timeline.json")
        enhance(root, timeline["tracks"], bird, VOICE_CREDITS[voice])

    reader.new_output(output, render)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("setup", "edit", "preview", "sample", "build"):
        cmd = commands.add_parser(name)
        if name in ("setup", "sample", "build"):
            cmd.add_argument("--models", required=True, type=Path, help="Private model directory outside the site")
        if name != "setup":
            cmd.add_argument("source", type=Path, help="English .txt or version 1 .json")
            cmd.add_argument("--out", type=Path, required=True, help="New directory under an existing parent")
        if name in ("preview", "sample", "build"):
            cmd.add_argument("--edits", type=Path, required=name == "preview",
                             help="Reviewed listening edit for this source")
        if name in ("sample", "build"):
            cmd.add_argument("--verbatim", action="store_true",
                             help="Bypass listening review and use the original narration fields")
            cmd.add_argument("--voice", default="af_heart", choices=LANGUAGES)
            cmd.add_argument("--speed", default=0.96, type=float)
        if name == "build":
            cmd.add_argument("--bird", choices=BIRDS, default=DEFAULT_BIRD,
                             help="Parrot for the reader (default: %(default)s)")
    args = parser.parse_args()
    try:
        if args.command == "setup":
            setup(args.models)
            print(f"Verified Kokoro v1.0 in {args.models}")
            return
        doc = document(args.source)
        if args.command == "edit":
            reader.new_output(args.out, lambda root: listening.start(doc, root))
            return
        references = []
        if args.edits:
            reader.need(not getattr(args, "verbatim", False), "Choose --edits or --verbatim")
            doc, references = listening.apply(doc, reader.read(args.edits))
        elif not args.verbatim and listening.draft(doc)["changes"]:
            raise ValueError("Source may contain references or page furniture. Run edit and preview, "
                             "then use --edits. Use --verbatim to read the supplied narration as is.")
        if args.command == "preview":
            reader.new_output(args.out, lambda root: listening.preview(doc, references, root))
        else:
            generate(doc, args.models, args.out, args.voice, args.speed,
                     args.command == "sample", getattr(args, "bird", DEFAULT_BIRD), references)
    except (ValueError, OSError, EOFError, wave.Error, subprocess.SubprocessError) as error:
        parser.exit(1, f"spoken: {error}\n")


if __name__ == "__main__":
    main()
