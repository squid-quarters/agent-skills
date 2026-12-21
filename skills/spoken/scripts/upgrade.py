#!/usr/bin/env python3
"""Add the Stride reader to a fresh copy of a trusted standard Spoken export."""

import argparse
from contextlib import contextmanager
import ctypes
from decimal import DecimalException
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import wave

import reader
from envelope import write_envelope
from reader import need as require

ASSETS = reader.SKILL / "assets"
BIRDS = ("raspberry", "herb", "kumquat")
DEFAULT_BIRD = BIRDS[0]
READER_FILES = ("index.html", "reader.css", "player.js", "timeline.json")
SCRIPTS = ("envelope.js", "stride.js", "motion.js")
EXTRA_FILES = ("motion.css", "fraunces.woff2", "OFL.txt", *SCRIPTS[1:])
PLAYER_TAG = '<script src="player.js" defer></script>'
TIMELINE_TAG = re.compile(r'<script type="application/json" id="timeline">([\s\S]*?)</script>')
SHA256 = re.compile(r"[0-9a-f]{64}")


@contextmanager
def regular_file(path):
    require(stat.S_ISREG(path.lstat().st_mode), f"Expected a regular file: {path}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), f"Expected a regular file: {path}")
        yield stream


def copy_file(source, output, expected_digest=None):
    with regular_file(source) as original, output.open("xb") as copy:
        shutil.copyfileobj(original, copy, length=256 * 1024)
    if expected_digest is not None:
        require(reader.file_digest(output) == expected_digest,
                f"Media hash does not match timeline: {source.name}")


def validate_timeline(timeline, page):
    require(
        isinstance(timeline, dict)
        and set(timeline) == {"version", "tracks", "document", "method", "cues", "missing"}
        and type(timeline["version"]) is int and timeline["version"] == 1
        and isinstance(timeline["document"], str) and SHA256.fullmatch(timeline["document"])
        and timeline["method"] in ("imported-csv", "assembled-pcm")
        and isinstance(timeline["tracks"], list) and timeline["tracks"]
        and isinstance(timeline["cues"], list)
        and isinstance(timeline["missing"], dict),
        "Expected a current Spoken timeline",
    )

    duration = 0
    by_id = {}
    for track in timeline["tracks"]:
        require(
            isinstance(track, dict)
            and set(track) == {"id", "src", "start_ms", "duration_ms", "measured_by", "sha256"},
            "Invalid track record",
        )
        source, track_id = track["src"], track["id"]
        require(
            isinstance(source, str) and reader.MEDIA.fullmatch(source)
            and track_id == Path(source).stem and track_id not in by_id
            and isinstance(track["sha256"], str) and SHA256.fullmatch(track["sha256"])
            and track["measured_by"] == (
                "pcm-frames" if source.endswith(".wav") else "ffprobe-format"
            ),
            f"Invalid track source, identity or hash: {source!r}",
        )
        length = reader.milliseconds(track["duration_ms"])
        require(length > 0 and reader.milliseconds(track["start_ms"]) == duration,
                f"Empty or discontinuous track: {track_id}")
        duration = reader.milliseconds(duration + length)
        by_id[track_id] = track

    embedded_cues = []
    seen = set()
    last_end = 0
    for cue in timeline["cues"]:
        require(isinstance(cue, dict) and set(cue) == {"id", "track", "start_ms", "end_ms"},
                "Invalid cue record")
        cue_id, track_id = cue["id"], cue["track"]
        require(isinstance(cue_id, str) and reader.ID.fullmatch(cue_id) and cue_id not in seen
                and isinstance(track_id, str) and track_id in by_id, "Invalid cue identity")
        track = by_id[track_id]
        start, end = reader.milliseconds(cue["start_ms"]), reader.milliseconds(cue["end_ms"])
        offset = track["start_ms"]
        require(start < end <= track["duration_ms"] and offset + start >= last_end,
                f"Invalid cue range: {cue_id}")
        embedded_cues.append([cue_id, offset + start, offset + end])
        last_end = offset + end
        seen.add(cue_id)

    matches = TIMELINE_TAG.findall(page)
    require(len(matches) == 1, "Expected one embedded Spoken timeline")
    key = reader.digest(json.dumps(timeline, sort_keys=True).encode("utf-8"))
    expected = {"tracks": timeline["tracks"], "cues": embedded_cues, "duration": duration, "key": key}
    require(json.loads(matches[0]) == expected, "Embedded timeline does not match timeline.json")
    first = timeline["tracks"][0]["src"]
    require(page.count(PLAYER_TAG) == 1 and page.count("</body>") == 1
            and page.count('<link rel="stylesheet" href="reader.css" />') == 1
            and page.count(f'<audio controls preload="metadata" src="{first}"') == 1,
            "Expected the current Spoken reader template")
    return timeline["tracks"]


def add_motion(page):
    tags = ['<link rel="stylesheet" href="motion.css" />']
    tags.extend(f'<script src="{script}" defer></script>' for script in SCRIPTS)
    # Reuse the core seek handler to include an introduction before the first cue.
    origin = ('<button id="restartOrigin" hidden style="display:none" '
              'data-play data-seek="0">Replay</button>')
    page = page.replace("</body>", origin + "\n</body>", 1)
    return page.replace(PLAYER_TAG, PLAYER_TAG + "\n\t\t" + "\n\t\t".join(tags), 1)


def publish(source, target):
    """Rename a complete directory atomically without replacing any target."""
    if os.name == "nt":
        source.rename(target)
        return

    libc = ctypes.CDLL(None, use_errno=True)
    old, new = os.fsencode(source), os.fsencode(target)
    if sys.platform == "darwin":
        result = libc.renamex_np(old, new, ctypes.c_uint(0x00000004))  # RENAME_EXCL
    elif sys.platform == "linux" and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, old, -100, new, ctypes.c_uint(1))  # AT_FDCWD, RENAME_NOREPLACE
    else:
        raise ValueError("This system does not provide atomic no-replace directory publication")
    if result != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(target))


def enhance(root, tracks, bird, voice, page=None):
    """Add Stride assets inside an unpublished build directory."""
    require(bird in BIRDS, f"Unknown parrot: {bird}")
    index = root / "index.html"
    if page is None:
        page = index.read_bytes().decode("utf-8")
    require(shutil.which("ffmpeg"), "Install FFmpeg to generate the speech envelope")
    # The original HTML in a standard export may predate the embedded notice.
    copy_file(reader.SKILL / "LICENSE", root / "LICENSE")
    for name in EXTRA_FILES:
        copy_file(ASSETS / name, root / name)
    write_envelope(root / "envelope.js",
                   [(root / track["src"], track["duration_ms"]) for track in tracks],
                   bird, voice)
    index.write_bytes(add_motion(page).encode("utf-8"))


def upgrade(source, target, bird=DEFAULT_BIRD, voice=""):
    source = source.resolve(strict=True)
    require(source.is_dir(), "Expected a Spoken export directory")
    require(target.name not in ("", ".", ".."), "Choose a fresh output directory")
    target = target.parent.resolve(strict=True) / target.name
    require(not target.is_relative_to(source), "Choose output outside the input site")
    require(not target.is_relative_to(reader.SKILL), "Choose output outside the skill")
    require(not os.path.lexists(target), f"Output already exists: {target}")
    names = {path.name for path in source.iterdir() if path.name != ".DS_Store"}
    require(set(READER_FILES) | {"media"} == names,
            "Expected index.html, reader.css, player.js, timeline.json and media/")
    media = source / "media"
    require(stat.S_ISDIR(media.lstat().st_mode), "Expected a regular media directory")

    with tempfile.TemporaryDirectory(prefix=".spoken-", dir=target.parent) as temporary:
        staging = Path(temporary) / "site"
        staging.mkdir()
        (staging / "media").mkdir()
        for name in READER_FILES:
            # A legacy player lacks the follow and playback feedback used by Stride.
            directory = ASSETS if name == "player.js" else source
            copy_file(directory / name, staging / name)
        page = (staging / "index.html").read_bytes().decode("utf-8")
        timeline = reader.read(staging / "timeline.json")
        tracks = validate_timeline(timeline, page)
        media_names = {path.name for path in media.iterdir() if path.name != ".DS_Store"}
        require({Path(track["src"]).name for track in tracks} == media_names,
                "Media directory does not match the timeline")
        for track in tracks:
            path = track["src"]
            copy_file(source / path, staging / path, track["sha256"])
            measured = reader.measure(staging / path)
            require(measured == (track["duration_ms"], track["measured_by"]),
                    f"Media duration does not match timeline: {path}")

        enhance(staging, tracks, bird, voice, page)
        publish(staging, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--out", required=True, type=Path, metavar="NEW_SITE")
    parser.add_argument("--bird", choices=BIRDS, default=DEFAULT_BIRD,
                        help="Parrot for the reader (default: %(default)s)")
    parser.add_argument("--voice", default="", help="Credit the synthetic voice used in this export")
    options = parser.parse_args()
    try:
        upgrade(options.site, options.out, options.bird, options.voice)
    except (OSError, ValueError, EOFError, wave.Error, DecimalException, subprocess.SubprocessError) as error:
        parser.exit(1, f"spoken upgrade: {error}\n")


if __name__ == "__main__":
    main()
