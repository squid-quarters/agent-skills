# Squid Quarters Agent Skills

[Explore the catalogue](https://squid-quarters.github.io/agent-skills/),
[listen to a Spoken article](https://squid-quarters.github.io/agent-skills/spoken/)
or [try a Readout decision](https://squid-quarters.github.io/agent-skills/readout/).

[Spoken](skills/spoken/SKILL.md) turns English text into a chaptered audiobook
and an offline website. Readers can follow the transcript, bookmark a passage,
adjust playback speed and resume later. The [listening edit](skills/spoken/references/listening.md)
helps authors prepare PDFs and articles before local Kokoro synthesis. You
can also align an existing recording.

[Readout](skills/readout/SKILL.md) turns findings, explanations and decisions
into an offline HTML report. Each slide has one headline, with a figure, a
short paragraph or both. A decision says what changes for the people it affects, and
what happens if the reader declines. Readers can step through a flow, try
[live controls](skills/readout/references/interactive-comparisons.md) and copy
their answers back to chat. It draws its diagrams with
[Diagram Design](https://github.com/cathrynlavery/diagram-design), a separate
skill by Cathryn Lavery. Install that one too, with
`npx skills add cathrynlavery/diagram-design`.

## Install either skill in a Codex project

Choose `spoken` or `readout` and copy the full commit SHA for that skill from
the [release record](CHANGELOG.md). Run the following from the consumer
project root. Repeat in a fresh staging directory to install the other skill.
Keep staging and backups outside the project and skill discovery paths.

```sh
skill=spoken
pin='<full commit SHA>'
project="$PWD"
stage=$(mktemp -d)
dest="$project/.agents/skills/$skill"

(
  set -eu
  case "$skill" in spoken|readout) ;; *) exit 1 ;; esac
  git clone https://github.com/squid-quarters/agent-skills.git "$stage/source"
  git -C "$stage/source" checkout --detach "$pin"
  test "$(git -C "$stage/source" rev-parse HEAD)" = "$pin"
  git -C "$stage/source" archive --output="$stage/skill.tar" "$pin" "skills/$skill"
  tar -xf "$stage/skill.tar" -C "$stage"
  test -f "$stage/skills/$skill/SKILL.md"
  test -f "$stage/skills/$skill/LICENSE"
  if test "$skill" = readout; then
    test -x "$stage/skills/readout/scripts/check-render.py"
  else
    test -f "$stage/skills/spoken/scripts/spoken.py"
  fi
)
printf 'Staging folder: %s\n' "$stage"
```

Keep that path until the checks below pass. Recovery needs it, and a new
shell does not remember `$project`, `$stage`, `$skill` or `$dest`, so set
them again there. Continue only if staging succeeded. Look for an existing
copy in the skill picker. When updating a project installation, close the session, move the
old directory at `"$dest"` to `"$stage/previous"` and save the prior full SHA
in `"$stage/previous.pin"`. Preserve any existing symlink and its target
separately. Install the complete staged folder.

```sh
mkdir -p "$project/.agents/skills"
if test -e "$dest" || test -L "$dest"; then
  printf 'Not installed: an old copy is still at %s\n' "$dest" >&2
  false
else
  mv "$stage/skills/$skill" "$dest"
fi
```

Start a fresh Codex session from this project. Select `$spoken` or `$readout`
and verify it resolves to this project's `.agents/skills/<name>/SKILL.md`.
Keep the previous copy until the appropriate smoke check succeeds. Record
the new pin alongside your project’s installation notes.

## Check Spoken

Use Python 3.12 for the [field report](skills/spoken/fixtures/field-report.json).
This preview needs no voice model.

```sh
python3 -B "$dest/scripts/spoken.py" preview "$dest/fixtures/field-report.json" \
  --edits "$dest/fixtures/field-report.edits.json" --out "$stage/preview"
cat "$stage/preview/narration.txt"
```

The spoken comparison should retain the exclusion of the tidal flats.
The table and note remain in `references.json`. Follow [Spoken setup](skills/spoken/SKILL.md#generate-english-audio-locally)
with `SKILL="$dest"` to install the voice runtime in a separate environment
and verify the model files. Use the [reviewed edit](skills/spoken/fixtures/field-report.edits.json)
with the same sample for a complete playback check.

```sh
"$py" -B "$spoken" build "$dest/fixtures/field-report.json" \
  --edits "$dest/fixtures/field-report.edits.json" \
  --models "$work/models" --out "$stage/site"
```

Open `site/index.html` under the staging directory offline. Play the
recording, open Source notes in Read along and return with Follow narration.
Check a bookmark after reload. Keep generated files separate from the skill.
Publication of a reader requires permission for its text, recording and images.

## Check Readout

Use Python 3.12.2 and the `agent-browser` CLI with Chromium for the tested
checker setup. The checker is tested with agent-browser 0.26.0 and 0.45.1.
If you need a browser setup, install [agent-browser](https://github.com/vercel-labs/agent-browser)
with `npm install -g agent-browser@0.26.0` and run `agent-browser install`.
The installer can select a newer browser over time.

From the same consumer project and shell, create a finished synthetic sample
from the installed template. Open the resulting HTML with browser networking
disabled to check that the report renders and its navigation works offline.
The check covers the slide shape and the layout. `--strict-copy` also fails
the sample on wording and length, which are notes by default.

```sh
sed -e 's/<title>Readout Template<\/title>/<title>Library Returns<\/title>/' \
    -e 's/ data-sample>/ >/' \
    "$dest/assets/template.html" > "$stage/sample.html"
python3 -B "$dest/scripts/check-render.py" "$stage/sample.html" \
  --strict-copy --out "$stage/screenshots"
```

Inspect the desktop and phone captures in both themes. In the open report,
select **Play flow** under the diagram on the second slide. The button is
absent when your system asks for reduced motion, and the diagram reads the
same without it. Choose answers, open
**Reply**, and use **Copy reply** to copy the visible lines, such as `library-hours D1: A`,
for the originating chat. With clipboard access denied, select the text in
the reply field and copy it by hand. See the
[layout guide](skills/readout/references/layout.md) for manual checks.

## Recover from a failed install or update

If discovery or the smoke check fails after an update, close the Codex
session, move the failed directory from `"$dest"` to `"$stage/failed"`, and
move `"$stage/previous"` back to `"$dest"`. Recover the prior SHA from
`"$stage/previous.pin"`. Compare the restored directory against an
extraction from that pin:

```sh
mkdir "$stage/verify"
git -C "$stage/source" archive "$(cat "$stage/previous.pin")" "skills/$skill" | tar -xf - -C "$stage/verify"
diff -r "$stage/verify/skills/$skill" "$dest"
test "$skill" != readout || test -x "$dest/scripts/check-render.py" || echo 'The checker is not executable.'
```

No output means they match. A report made with a newer Readout needs the
newer checker. Start a fresh Codex session to confirm discovery
at the expected path and repeat the smoke check. For a failed first install,
move the added directory out of discovery and confirm the skill’s entry is
gone in a fresh session.

## Verification and license

Use Python 3.12 and the browser setup above. From a source checkout, run
`python3 -B tests/test_check_render.py -v` for Readout. For Spoken run
`python3 -B -m unittest discover -s skills/spoken/tests` and
`python3 -B skills/spoken/tests/check_stride.py` with FFmpeg and FFprobe.
The browser checks use isolated Chromium sessions. Follow the
[phone check](skills/spoken/references/workflow.md#check-a-phone) to
assess screen-off playback on a real device.

The repository is [MIT licensed](LICENSE). Keep Readout’s
[MIT license](skills/readout/LICENSE), which names both copyright holders,
with it. Reports keep the same license text embedded. A report made with
Readout 0.1.0 carries the earlier notice, so check it with the version that
made it, which needs agent-browser 0.26.0. Spoken includes its [MIT license](skills/spoken/LICENSE),
[origin record](skills/spoken/PROVENANCE.md) and the
[Fraunces font license](skills/spoken/assets/OFL.txt). Voice models and
runtime dependencies are separate downloads with their own terms.
