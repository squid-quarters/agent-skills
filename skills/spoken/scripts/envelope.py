"""Generate normalized speech movement and waveform data from local audio."""

import array
from itertools import islice
import json
import math
import statistics
import subprocess
import sys
import tempfile

from reader import COMPRESSED_FORMATS, DECODE_SHORTFALL_MS

PCM_RATE = 24000
ENVELOPE_RATE = 60
FRAME_LENGTH = PCM_RATE // ENVELOPE_RATE
BAR_COUNT = 160
INPUT_FORMATS = {".wav": "wav", **COMPRESSED_FORMATS}


def pcm_chunks(path, duration_ms):
    """Decode bounded chunks of mono floats from one local audio file."""
    command = [
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-err_detect", "explode",
        "-protocol_whitelist", "file", "-format_whitelist", INPUT_FORMATS[path.suffix],
        "-i", str(path.resolve()), "-map", "0:a:0",
        # A short resampling filter retains samples even in millisecond clips.
        "-ac", "1", "-af", f"aresample={PCM_RATE}:filter_size=4",
        "-t", f"{(duration_ms + 1000) / 1000:.3f}", "-f", "f32le", "pipe:1",
    ]

    with tempfile.TemporaryFile() as errors, subprocess.Popen(
        command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errors
    ) as decoder:
        try:
            while data := decoder.stdout.read(FRAME_LENGTH * 4 * 32):
                chunk = array.array("f", data)
                if sys.byteorder != "little":
                    chunk.byteswap()
                yield chunk
            if decoder.wait():
                errors.seek(0)
                detail = errors.read(1000).decode("utf-8", errors="replace").strip()
                raise ValueError(f"Could not decode {path.name}. {detail}".rstrip())
        finally:
            if decoder.poll() is None:
                decoder.kill()


def timeline_pcm(tracks):
    """Fit each track to its approved duration so track offsets do not drift."""
    for path, duration_ms in tracks:
        expected = duration_ms * (PCM_RATE // 1000)
        decoded = 0
        for chunk in pcm_chunks(path, duration_ms):
            remaining = expected - decoded
            if remaining > 0:
                yield chunk[:remaining]
            decoded += len(chunk)
        if decoded == 0 or decoded < expected - DECODE_SHORTFALL_MS * (PCM_RATE // 1000):
            raise ValueError(f"Decoded audio is shorter than the timeline for {path.name}")
        if decoded >= expected + PCM_RATE:
            raise ValueError(f"Decoded audio exceeds the timeline for {path.name}")
        # The reader allows up to 250 ms of codec/container shortfall.
        if decoded < expected:
            yield array.array("f", [0.0]) * (expected - decoded)


def frame_levels(chunks):
    """Yield one level per 60 Hz frame, with a partial frame at the end."""
    frame = array.array("f")
    for chunk in chunks:
        for start in range(0, len(chunk), FRAME_LENGTH):
            frame.extend(chunk[start:start + FRAME_LENGTH])
            if len(frame) >= FRAME_LENGTH:
                yield level(frame[:FRAME_LENGTH])
                del frame[:FRAME_LENGTH]
    if frame:
        yield level(frame)


def level(frame):
    rms = math.sqrt(statistics.fmean(sample * sample for sample in frame))
    decibels = 20 * math.log10(max(rms, 1e-6))
    # Gate room tone and codec residue.
    return min(1.0, max(0.0, (decibels + 43) / 31)) ** 1.3


def animation_samples(levels):
    attack = 1 - math.exp(-1 / (ENVELOPE_RATE * 0.016))
    release = 1 - math.exp(-1 / (ENVELOPE_RATE * 0.052))
    smoothed = 0.0
    for value in levels:
        coefficient = attack if value > smoothed else release
        smoothed += coefficient * (value - smoothed)
        yield round(smoothed, 3)


class Waveform:
    """Accumulate RMS time bins, splitting frames that cross a bin edge."""

    def __init__(self, duration_samples):
        self.duration_samples = duration_samples
        self.energy = [0.0] * BAR_COUNT

    def add(self, index, value):
        # Scale positions so bin boundaries stay integral regardless of duration.
        start = index * FRAME_LENGTH * BAR_COUNT
        end = min(start + FRAME_LENGTH * BAR_COUNT, self.duration_samples * BAR_COUNT)
        first = start // self.duration_samples
        last = (end - 1) // self.duration_samples
        for bar in range(first, last + 1):
            overlap = min(end, (bar + 1) * self.duration_samples) - max(
                start, bar * self.duration_samples
            )
            self.energy[bar] += value * value * overlap

    def bars(self):
        bins = [math.sqrt(energy / self.duration_samples) for energy in self.energy]
        peak = max(bins) or 1
        return [round(value / peak, 3) for value in bins]


def write_samples(output, chunks, duration_samples, preview):
    """Write speech data without retaining decoded PCM or the sample array."""
    waveform = Waveform(duration_samples)

    def levels():
        for index, value in enumerate(frame_levels(chunks)):
            waveform.add(index, value)
            yield value

    with output.open("x", encoding="utf-8") as stream:
        stream.write(f'window.speech = {{"rate":{ENVELOPE_RATE},"samples":[')
        samples = animation_samples(levels())
        delimiter = ""
        while batch := list(islice(samples, 2048)):
            stream.write(delimiter + ",".join(map(str, batch)))
            delimiter = ","
        stream.write('],"bars":' + json.dumps(waveform.bars(), separators=(",", ":")) + "};\n")
        stream.write("window.spokenPreview = " + json.dumps(preview) + ";\n")


def write_envelope(output, tracks, bird, voice):
    duration_samples = sum(duration for _, duration in tracks) * (PCM_RATE // 1000)
    write_samples(output, timeline_pcm(tracks), duration_samples, {"art": bird, "voice": voice})
