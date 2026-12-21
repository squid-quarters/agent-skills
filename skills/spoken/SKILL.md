---
name: spoken
description: Turn PDFs, articles, essays, notes and other text into a portable audio website with local Kokoro narration, a synchronized transcript, bookmarks and animated artwork. Use for text-to-speech, publishing text as an audio site, editing a document for listening, or aligning existing recordings.
---

# Spoken

Build a private, static listening site. Start with the artwork and player. Keep Read along one action away. Keep the author’s meaning, voice and section order. Keep source files, models and temporary audio outside the site. Flag missing parts. Get permission before uploading text, spending money or publishing. Use a voice the user has the right to use.

## Prepare the reading

For a PDF or a source with notes, citations, tables or page furniture, do a [listening edit](references/listening.md) before generating audio. Prepare a faithful JSON source first. Repair reading order, skip the printed contents, move references out of the audio and weave important qualifications into the prose. Preserve the substance and avoid abridging. Review the script before spending time on narration. Use the same reviewed `--edits` file for sample and build. Only use `--verbatim` when the user wants a literal reading.

For clean prose, use the direct path below. If the tool flags possible references, follow the listening edit. For existing recordings, keep the original spoken words and use the [alignment workflow](references/workflow.md#choose-an-audio-path).

## Generate English audio locally

Resolve `SKILL` to this folder. Use Python 3.12, uv, curl, FFmpeg and FFprobe. Keep the private working directory outside the repository. Reuse its environment and models between documents. Only the initial setup needs network access.

```sh
work=$(mktemp -d)
uv venv --python 3.12 "$work/env"
py="$work/env/bin/python"
uv pip install --only-binary :all: --python "$py" -r "$SKILL/scripts/requirements.txt"
spoken="$SKILL/scripts/spoken.py"
"$py" -B "$spoken" setup --models "$work/models"
```

Use a UTF-8 English `.txt` with blank lines between paragraphs and `# Heading` lines for sections. The filename supplies the title. Use [the JSON mapping](references/workflow.md) for stable IDs and spoken variants such as names and numbers. Replace the demonstration article below with the user's source for a real job.

```sh
source_file="$SKILL/fixtures/article.json"
"$py" -B "$spoken" sample "$source_file" --models "$work/models" --out "$work/sample"
```

Default to Kokoro Heart (`af_heart`). Listen before a long render. Check proper names, figures, sentence endings and the flow across paragraphs. Give the user the sample to judge when listening is unavailable. For other voices, rights and supplied audio, see [the narration workflow](references/workflow.md). Use matching voice and speed for the sample and the full render.

```sh
"$py" -B "$spoken" build "$source_file" --models "$work/models" --out "$work/site"
```

## Listen and read

The reader opens with Perch. Each site includes the animations of Raspberry, Herb and Kumquat, the local font, and motion data measured from the recording. Press the bird’s name to cycle through them in that order without interrupting playback. Raspberry opens first unless you set `--bird herb` or `--bird kumquat` on `build`. A listener’s saved choice or a link ending in `#raspberry`, `#herb` or `#kumquat` overrides the starting bird.

Tap the bird to follow the current passage. In Read along, scrolling independently turns following off. Use **Follow narration** above the waveform to return to the current passage without changing the audio. To navigate by text, use Sections or the controls on a passage. The birds appear in full colour. Choose **Perch** or **Flight** under **Settings → Bird scene**. Turn off **Animate artwork** for a still illustration. The player respects reduced motion.

For imported audio or an existing standard reader, use [the upgrade workflow](references/workflow.md#add-stride-to-an-existing-recording). Skip this step on a fresh `spoken.py build`.

## Deliver and verify

Open `site/index.html`. Give the user the complete site folder and the standalone chaptered M4A under `media/` for generated audio. Include every track for imports. Check for private metadata and embedded artwork before sharing recordings. Use fresh output directories. Report the voice, measured duration from `timeline.json` and any unverified behavior. Check a section boundary and alignment on the final encoded recording.

Check desktop and phone widths. Switch birds while playing, change scenes with playback paused, test manual scrolling and reattachment while playing and paused, and verify seeking, speed, bookmarks and resume after reload, the sleep timer, reduced motion and the native fallback. For screen-off playback follow the [phone check](references/workflow.md#check-a-phone). Claim it only for devices actually tested. Saved places stay in the same browser for that edition.

When changing the skill, run `"$py" -B -m unittest discover -s "$SKILL/tests"` and open [the player test](tests/player-controls.html). Run `"$py" -B "$SKILL/tests/check_stride.py"` for the optional local browser check with FFmpeg and agent-browser. The separate `reader.py demo` uses timing tones. Use `spoken.py build` for a listening demo.
