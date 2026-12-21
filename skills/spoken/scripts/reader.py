#!/usr/bin/env python3
"""Plan, assemble, validate and render a portable synchronized reader."""

import argparse
import csv
import hashlib
import html
import json
import re
import shutil
import struct
import subprocess
import tempfile
import wave
from contextlib import ExitStack
from decimal import Decimal, DecimalException, ROUND_FLOOR
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
ID = re.compile(r"[a-z][a-z0-9-]{0,79}")
MEDIA = re.compile(r"media/[a-z][a-z0-9-]{0,79}\.(wav|mp3|m4a|ogg|opus|webm)")
MAX_MS = 7 * 24 * 60 * 60 * 1000
CHUNK = 65536
DECODE_SHORTFALL_MS = 250
COMPRESSED_FORMATS = {".mp3": "mp3", ".m4a": "mov", ".ogg": "ogg", ".opus": "ogg", ".webm": "matroska,webm"}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    def object_pairs(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), "Duplicate JSON key")
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=object_pairs)


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")


def fields(obj, required, optional=()):
    need(isinstance(obj, dict) and set(required) <= obj.keys()
         and obj.keys() <= set(required) | set(optional), f"Expected fields {required}")


def plain(value):
    need(isinstance(value, str) and value.strip() and "\r" not in value
         and all(ord(c) >= 32 or c in "\t\n" for c in value)
         and not any(0xD800 <= ord(c) <= 0xDFFF for c in value),
         "Expected nonempty UTF-8 text with LF line endings")
    return value


def identifier(value):
    need(isinstance(value, str) and ID.fullmatch(value), f"Invalid ID {value!r}")
    return value


def items(value):
    need(isinstance(value, list) and value, "Expected a nonempty list")
    return value


def version(obj):
    need(type(obj["version"]) is int and obj["version"] == 1, "Expected version 1")


def derived(prefix, text):
    return prefix + "-" + digest(text.encode("utf-8"))[:16]


def plan(source):
    fields(source, ("version", "id", "title", "sections"), ("lang",))
    version(source)
    lang = source.get("lang", "en")
    need(isinstance(lang, str) and re.fullmatch(r"[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*", lang),
         "Invalid language tag")
    sections = []
    used = set()
    for section in items(source["sections"]):
        fields(section, ("heading", "passages"), ("id",))
        heading = plain(section["heading"])
        sid = identifier(section.get("id", derived("s", heading)))
        need(sid not in used, f"Duplicate section or passage ID {sid}")
        used.add(sid)
        passages = []
        for passage in items(section["passages"]):
            fields(passage, ("text",), ("id", "kind", "narration"))
            text = plain(passage["text"])
            kind = passage.get("kind", "paragraph")
            need(kind in ("paragraph", "subheading"), f"Invalid passage kind {kind!r}")
            pid = identifier(passage.get("id", derived("p", f"{sid}\n{kind}\n{text}")))
            need(pid not in used, f"Duplicate section or passage ID {pid}")
            used.add(pid)
            narration = plain(passage.get("narration", text))
            passages.append(dict(id=pid, kind=kind, text=text, narration=narration))
        sections.append(dict(id=sid, heading=heading, passages=passages))
    return dict(version=1, id=identifier(source["id"]), title=plain(source["title"]),
                lang=lang, sections=sections)


def passages(doc):
    return [p for section in doc["sections"] for p in section["passages"]]


def fingerprint(doc):
    return digest(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode("utf-8"))


def milliseconds(n):
    need(type(n) is int and 0 <= n <= MAX_MS, f"Invalid integer milliseconds: {n!r}")
    return n


def rows(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        need(reader.fieldnames == columns, f"{path}: expected CSV columns {','.join(columns)}")
        for row in reader:
            need(None not in row and None not in row.values(), f"{path}:{reader.line_num}: bad row")
            yield row


def stamp(value):
    need(len(value) <= 24 and re.fullmatch(r"(?:[0-9]{2,}:)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}", value),
         f"Use MM:SS.mmm or HH:MM:SS.mmm, got {value!r}")
    parts = value.split(":")
    hours, minutes = (0, int(parts[0])) if len(parts) == 2 else map(int, parts[:2])
    seconds, fraction = map(int, parts[-1].split("."))
    return milliseconds(((hours * 60 + minutes) * 60 + seconds) * 1000 + fraction)


def local_file(root, name):
    need(isinstance(name, str) and name and ":" not in name and "\\" not in name
         and not Path(name).is_absolute() and ".." not in Path(name).parts, "Expected local relative media path")
    resolved = (root / name).resolve()
    need(resolved.is_relative_to(root.resolve()) and resolved.is_file(), f"Missing or escaping media: {name}")
    return resolved


def frame_ms(frames, rate):
    return milliseconds(frames * 1000 // rate)


def pcm_info(wav):
    channels, width, rate, count = wav.getparams()[:4]
    need(channels in (1, 2) and width == 2 and 8000 <= rate <= 96000,
         "Use mono/stereo 16-bit PCM WAV at 8–96 kHz")
    need(count > 0, "WAV has no PCM frames")
    need(frame_ms(count, rate) > 0, "WAV must be at least one millisecond")
    return channels, width, rate, count


def copy_pcm(wav, info, write_frames=None):
    channels, width, _, count = info
    remaining = count
    while remaining:
        frames = min(CHUNK, remaining)
        data = wav.readframes(frames)
        need(len(data) == frames * channels * width, "Truncated WAV frames")
        if write_frames is not None:
            write_frames(data)
        remaining -= frames


def measure(path):
    if path.suffix == ".wav":
        with wave.open(str(path), "rb") as wav:
            info = pcm_info(wav)
            copy_pcm(wav, info)
            return frame_ms(info[3], info[2]), "pcm-frames"
    need(shutil.which("ffprobe"), "Non-WAV media requires FFprobe or normalization to PCM WAV")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file",
         "-format_whitelist", COMPRESSED_FORMATS[path.suffix], "-select_streams", "a:0",
         "-show_entries", "stream=codec_type:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, timeout=60, check=True)
    metadata = json.loads(result.stdout)
    need(any(s.get("codec_type") == "audio" for s in metadata.get("streams", [])),
         f"No audio stream in {path.name}")
    duration = Decimal(metadata.get("format", {}).get("duration", "NaN"))
    need(duration.is_finite() and 0 < duration <= Decimal(MAX_MS) / 1000,
         f"Invalid measured duration for {path.name}")
    return int((duration * 1000).to_integral_value(rounding=ROUND_FLOOR)), "ffprobe-format"


def verify_compressed_audio(path, duration_ms):
    need(shutil.which("ffmpeg"), "Non-WAV validation requires FFmpeg or normalization to PCM WAV")
    try:
        result = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-abort_on", "empty_output",
             "-nostats", "-stats_period", "600", "-progress", "pipe:1",
             "-protocol_whitelist", "file", "-format_whitelist", COMPRESSED_FORMATS[path.suffix],
             "-err_detect", "explode", "-i", str(path), "-map", "0:a:0",
             # Make output timestamps count decoded samples from zero.
             "-af", "asetpts=N/SR/TB", "-c:a", "pcm_s16le", "-f", "null", "-"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, errors="replace", timeout=600)
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"Audio integrity check timed out for {path.name}; split or re-export the track") from error
    if result.returncode or result.stderr.strip():
        details = result.stderr.strip()[-1000:]
        raise ValueError(f"Could not fully decode {path.name}; replace or re-export the track. {details}".rstrip())
    progress = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    output_time = progress.get("out_time_us", "")
    need(progress.get("progress") == "end" and re.fullmatch(r"[0-9]{1,15}", output_time)
         and int(output_time) > 0,
         f"Could not measure decoded audio for {path.name}; re-export as PCM WAV")
    decoded_us = int(output_time)
    need(decoded_us + DECODE_SHORTFALL_MS * 1000 >= duration_ms * 1000,
         f"Decoded audio is shorter than the measured duration for {path.name} "
         f"({decoded_us / 1000:.0f} ms decoded, {duration_ms} ms measured). "
         "Replace it with a complete recording, or normalize to PCM WAV and check the cues again.")


def track_record(tid, relative, root, start):
    path = local_file(root, relative)
    duration, measured_by = measure(path)
    return dict(id=tid, src=relative, start_ms=start, duration_ms=duration,
                measured_by=measured_by, sha256=file_digest(path))


def manifest(doc, tracks, cues, missing, method):
    return dict(version=1, document=fingerprint(doc), method=method, tracks=tracks,
                cues=cues, missing=missing)


def validate(doc, data, root):
    fields(data, ("version", "document", "method", "tracks", "cues", "missing"))
    version(data)
    need(data["document"] == fingerprint(doc), "Timeline belongs to a different document plan")
    need(data["method"] in ("imported-csv", "assembled-pcm"), "Unknown timing method")
    track_ids = {}
    duration = 0
    for track in items(data["tracks"]):
        fields(track, ("id", "src", "start_ms", "duration_ms", "measured_by", "sha256"))
        tid = identifier(track["id"])
        src = track["src"]
        need(tid not in track_ids and isinstance(src, str) and MEDIA.fullmatch(src)
             and Path(src).stem == tid, f"Duplicate track or invalid media path for {tid}")
        need(milliseconds(track["start_ms"]) == duration, f"Noncontiguous start for {tid}")
        need(milliseconds(track["duration_ms"]) > 0, f"Empty duration for {tid}")
        observed = track_record(tid, src, root, duration)
        need(track == observed, f"Media hash, duration or measurement changed for {tid}")
        if observed["measured_by"] == "ffprobe-format":
            verify_compressed_audio(local_file(root, src), observed["duration_ms"])
        track_ids[tid] = track
        duration = milliseconds(duration + track["duration_ms"])

    order = {p["id"]: index for index, p in enumerate(passages(doc))}
    seen = set()
    last_end = 0
    last_index = -1
    for cue in items(data["cues"]):
        fields(cue, ("id", "track", "start_ms", "end_ms"))
        pid = identifier(cue["id"])
        track = track_ids.get(identifier(cue["track"]))
        need(pid in order and order[pid] > last_index and track is not None,
             f"Unknown, duplicate or out-of-order cue or track for {pid}")
        start, end = milliseconds(cue["start_ms"]), milliseconds(cue["end_ms"])
        need(start < end <= track["duration_ms"], f"Invalid cue range for {pid}")
        absolute = track["start_ms"] + start
        need(absolute >= last_end, f"Overlapping or out-of-order cue for {pid}")
        last_end = track["start_ms"] + end
        last_index = order[pid]
        seen.add(pid)

    need(isinstance(data["missing"], dict), "Missing coverage must map IDs to reasons")
    for reason in data["missing"].values():
        plain(reason)
    need(set(data["missing"]) == order.keys() - seen,
         "Every untimed passage needs exactly one explicit missing reason")
    return duration


def import_audio(doc, track_csv, cue_csv, root):
    tracks, cues, missing = [], [], {}
    start = 0
    for row in rows(track_csv, ["track_id", "file"]):
        tid = identifier(row["track_id"])
        need(all(tid != t["id"] for t in tracks), f"Duplicate track {tid}")
        source = local_file(track_csv.parent, row["file"])
        relative = f"media/{tid}{source.suffix.lower()}"
        need(MEDIA.fullmatch(relative), f"Unsupported media extension: {source.suffix}")
        shutil.copyfile(source, root / relative)
        record = track_record(tid, relative, root, start)
        tracks.append(record)
        start = milliseconds(start + record["duration_ms"])
    seen = set()
    for row in rows(cue_csv, ["passage_id", "track_id", "start", "end", "missing_reason"]):
        pid = identifier(row["passage_id"])
        need(pid not in seen, f"Duplicate timing row for {pid}")
        seen.add(pid)
        if row["missing_reason"]:
            need(not any(row[k] for k in ("track_id", "start", "end")), f"Mixed cue and missing row for {pid}")
            missing[pid] = row["missing_reason"]
        else:
            cues.append(dict(id=pid, track=identifier(row["track_id"]),
                             start_ms=stamp(row["start"]), end_ms=stamp(row["end"])))
    return manifest(doc, tracks, cues, missing, "imported-csv")


def assemble(doc, clips, root):
    tracks, cues = [], []
    start = 0
    for section in doc["sections"]:
        tid = section["id"]
        relative = f"media/{tid}.wav"
        frames = 0
        format_ = None
        with ExitStack() as chapter:
            for passage in section["passages"]:
                pid = passage["id"]
                path = local_file(clips, f"{pid}.wav")
                with ExitStack() as clip:
                    try:
                        wav = clip.enter_context(wave.open(str(path), "rb"))
                        channels, width, rate, count = pcm_info(wav)
                    except (EOFError, wave.Error, ValueError) as error:
                        detail = str(error) or "empty or incomplete WAV header"
                        raise ValueError(f"Invalid clip {pid}.wav: {detail}") from error
                    if format_ is None:
                        format_ = (channels, width, rate)
                        output = chapter.enter_context(wave.open(str(root / relative), "wb"))
                        output.setparams((*format_, 0, "NONE", "not compressed"))
                    need(format_ == (channels, width, rate), f"PCM format differs in {pid}")
                    need((frames + count) * channels * width < 2**32 - 44,
                         f"Chapter {tid} exceeds WAV size limit")
                    begin = frame_ms(frames, rate)
                    frames += count
                    end = frame_ms(frames, rate)
                    copy_pcm(wav, (channels, width, rate, count), output.writeframesraw)
                    cues.append(dict(id=pid, track=tid, start_ms=begin, end_ms=end))
        record = track_record(tid, relative, root, start)
        tracks.append(record)
        start = milliseconds(start + record["duration_ms"])
    return manifest(doc, tracks, cues, {}, "assembled-pcm")


def metadata_text(text):
    # FFmetadata reserves these characters, including embedded newlines.
    return re.sub(r"([\\;#=\n])", r"\\\1", text)


def assemble_continuous(doc, clips, root):
    need(shutil.which("ffmpeg") and shutil.which("ffprobe"),
         "Continuous audiobook assembly requires FFmpeg and FFprobe")
    tid = doc["id"]
    relative = f"media/{tid}.m4a"
    cues = []
    metadata = [";FFMETADATA1", "title=" + metadata_text(doc["title"])]
    frames = 0
    end = 0
    pcm_format = None
    with tempfile.TemporaryDirectory(prefix="reader-pcm-") as scratch:
        raw = Path(scratch) / "book.pcm"
        with raw.open("wb") as output:
            for section in doc["sections"]:
                chapter_start = end
                for passage in section["passages"]:
                    pid = passage["id"]
                    path = local_file(clips, f"{pid}.wav")
                    try:
                        with wave.open(str(path), "rb") as wav:
                            info = pcm_info(wav)
                            if pcm_format is None:
                                pcm_format = info[:3]
                            need(info[:3] == pcm_format, "Use the same PCM format throughout the book")
                            start = end
                            frames += info[3]
                            end = frame_ms(frames, info[2])
                            copy_pcm(wav, info, output.write)
                    except (EOFError, wave.Error, ValueError) as error:
                        detail = str(error) or "empty or incomplete WAV header"
                        raise ValueError(f"Invalid clip {pid}.wav: {detail}") from error
                    cues.append(dict(id=pid, track=tid, start_ms=start, end_ms=end))
                metadata.extend(("[CHAPTER]", "TIMEBASE=1/1000", f"START={chapter_start}",
                                 f"END={end}", "title=" + metadata_text(section["heading"])))
        chapters = Path(scratch) / "chapters.ffmeta"
        chapters.write_text("\n".join(metadata) + "\n", encoding="utf-8")
        channels, _, rate = pcm_format
        result = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", "-protocol_whitelist", "file",
             "-f", "s16le", "-ar", str(rate), "-ac", str(channels), "-i", str(raw),
             "-protocol_whitelist", "file", "-f", "ffmetadata", "-i", str(chapters),
             "-map", "0:a:0", "-map_metadata", "1", "-map_chapters", "1", "-c:a", "aac",
             "-b:a", "96k", "-movie_timescale", str(rate), "-movflags", "+faststart",
             str((root / relative).resolve())], capture_output=True, text=True, errors="replace")
        need(result.returncode == 0, f"Could not encode audiobook: {result.stderr.strip()[-1000:]}")
    track = track_record(tid, relative, root, 0)
    need(end <= track["duration_ms"] <= end + 1,
         f"Audiobook duration differs from its PCM source ({track['duration_ms']} vs {end} ms)")
    return manifest(doc, [track], cues, {}, "assembled-pcm")


def reference_group(section, label):
    rows = "".join(f'<div id="reference-{p["id"]}"><p>{html.escape(p["text"])}</p></div>'
                   for p in section["passages"])
    return (f'<details class="references"><summary>{html.escape(label)}</summary>'
            f'{rows}</details>')


def render(doc, timeline, root, duration, references=()):
    esc = html.escape
    tracks = {t["id"]: t for t in timeline["tracks"]}
    cues = {
        c["id"]: [tracks[c["track"]]["start_ms"] + c["start_ms"],
                  tracks[c["track"]]["start_ms"] + c["end_ms"]]
        for c in timeline["cues"]
    }
    section_html, links = [], []
    remaining = {s["id"]: s for s in references}
    for section in doc["sections"]:
        sid, heading = section["id"], esc(section["heading"])
        passages_html = []
        first = next((cues[p["id"]][0] for p in section["passages"] if p["id"] in cues), None)
        seek_attr = f' data-seek="{first}"' if first is not None else ""
        links.append(f'<li><a href="#content-{sid}"{seek_attr}>{heading}</a></li>')
        seek = (f'<button hidden data-seek="{first}" aria-label="Seek to section: {heading}">'
                'Seek to section</button>' if first is not None else "")
        for passage in section["passages"]:
            pid = passage["id"]
            tag = "p" if passage["kind"] == "paragraph" else "h3"
            body = f'<{tag} class="prose">{esc(passage["text"])}</{tag}>'
            if pid in cues:
                offset = cues[pid][0]
                excerpt = esc(" ".join(passage["text"].split())[:72])
                actions = (f'<div class="passage-actions" hidden>'
                           f'<button data-seek="{offset}" aria-label="Seek: {excerpt}">Seek</button>'
                           f'<button data-seek="{offset}" data-play aria-label="Listen from here: {excerpt}">'
                           'Listen from here</button></div>')
            else:
                actions = f'<small>Transcript only · {esc(timeline["missing"][pid])}</small>'
            passages_html.append(f'<div class="passage" id="content-{pid}">{body}{actions}</div>')
        if sid in remaining:
            passages_html.append(reference_group(remaining.pop(sid), "Source notes"))
        section_html.append(f'<section id="content-{sid}" tabindex="-1"><header><h2>{heading}</h2>{seek}</header>'
                            f'{"".join(passages_html)}</section>')
    if remaining:
        links.append('<li><a href="#reading-only">Reading only</a></li>')
        groups = "".join(reference_group(s, s["heading"]) for s in remaining.values())
        section_html.append('<section id="reading-only" tabindex="-1">'
                            f'<header><h2>Reading only</h2></header>{groups}</section>')
    files = "".join(f'<li><a href="{track["src"]}">Audio file {index + 1} · {track["id"]}</a></li>'
                    for index, track in enumerate(tracks.values()))
    # Inert script data still needs HTML tokenizer protection against closing tags.
    player_data = dict(tracks=list(tracks.values()), cues=[[pid, *bounds] for pid, bounds in cues.items()],
                       duration=duration, key=digest(json.dumps(timeline, sort_keys=True).encode("utf-8")))
    safe_data = json.dumps(player_data, allow_nan=False).replace("<", "\\u003c")
    template = (SKILL / "assets/reader.html").read_text(encoding="utf-8")
    tokens = dict(lang=esc(doc["lang"]), title=esc(doc["title"]), nav="".join(links),
                  sections="".join(section_html), files=files, data=safe_data,
                  first=next(iter(tracks.values()))["src"])
    page = re.sub(r"\{\{([a-z]+)\}\}", lambda match: tokens[match[1]], template)
    (root / "index.html").write_text(page, encoding="utf-8")
    for name in ("player.js", "reader.css"):
        shutil.copyfile(SKILL / "assets" / name, root / name)


def new_output(target, callback):
    if target is None:
        target = Path(tempfile.mkdtemp(prefix="audio-reader-")) / "output"
    target = target.absolute()
    need(not target.resolve().is_relative_to(SKILL), "Choose an output directory outside the skill")
    need(not target.exists() and not target.is_symlink(), f"Output already exists: {target}")
    with tempfile.TemporaryDirectory(prefix=".reader-", dir=target.parent) as temp:
        stage = Path(temp) / "output"
        stage.mkdir()
        callback(stage)
        need(not target.exists() and not target.is_symlink(), f"Output already exists: {target}")
        stage.rename(target)
    print(target)


def export_plan(source, output):
    doc = plan(read(source))
    write(output / "plan.json", doc)
    narration = output / "narration"
    narration.mkdir()
    for passage in passages(doc):
        (narration / f'{passage["id"]}.txt').write_bytes(passage["narration"].encode("utf-8"))


def build(doc, mode, output, references=()):
    (output / "media").mkdir()
    timeline = mode(output)
    duration = validate(doc, timeline, output)
    write(output / "timeline.json", timeline)
    render(doc, timeline, output, duration, references)


def demo(output):
    doc = plan(read(SKILL / "fixtures/tide-notes.json"))
    with tempfile.TemporaryDirectory(prefix="reader-tones-") as temp:
        clips = Path(temp)
        # A short quiet pulse and silence give each passage a distinct audible marker.
        for i, passage in enumerate(passages(doc)):
            with wave.open(str(clips / f'{passage["id"]}.wav'), "wb") as clip:
                clip.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                period = (23, 19, 17, 13, 11, 9)[i]
                pulse = b"".join(struct.pack("<h", (1 if j % period < period // 2 else -1)
                                             * (2400 - j)) for j in range(2400))
                clip.writeframes(pulse + b"\0\0" * (32000 - 2400))
        build(doc, lambda root: assemble(doc, clips, root), output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, args in (("plan", ["source"]), ("assemble", ["plan", "clips"]),
                       ("import", ["plan", "tracks", "cues"]), ("demo", []),
                       ("validate", ["plan", "build"])):
        command = commands.add_parser(name)
        for arg in args:
            command.add_argument(arg, type=Path)
        if name == "assemble":
            command.add_argument("--continuous", action="store_true",
                                 help="Encode all chapters as one fast-start AAC audiobook")
        if name != "validate":
            command.add_argument("--out", type=Path, help="New directory; default is a temporary location")
    args = parser.parse_args()
    try:
        if args.command == "demo":
            new_output(args.out, demo)
        elif args.command == "plan":
            new_output(args.out, lambda out: export_plan(args.source, out))
        else:
            doc = plan(read(args.plan))
            if args.command == "validate":
                duration = validate(doc, read(args.build / "timeline.json"), args.build)
                print(f"Validated {duration} ms of media against {args.plan}")
            else:
                def mode(root):
                    if args.command == "assemble":
                        assembler = assemble_continuous if args.continuous else assemble
                        return assembler(doc, args.clips, root)
                    return import_audio(doc, args.tracks, args.cues, root)
                new_output(args.out, lambda out: build(doc, mode, out))
    except (ValueError, OSError, EOFError, wave.Error, csv.Error, DecimalException, subprocess.SubprocessError) as error:
        parser.exit(1, f"reader: {error}\n")


if __name__ == "__main__":
    main()
