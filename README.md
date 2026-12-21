# Squid Quarters Agent Skills

[Spoken](skills/spoken/SKILL.md) turns English text into a chaptered audiobook
and an offline website. Readers can follow the transcript, bookmark a passage,
adjust playback speed and resume later. The [listening edit](skills/spoken/references/listening.md)
helps authors prepare PDFs and articles before local Kokoro synthesis. You
can also align an existing recording.

[Readout](skills/readout/SKILL.md) turns findings, explanations and decisions
into an offline HTML report. Readers can try
[interactive comparisons](skills/readout/references/interactive-comparisons.md)
and copy their answers back to chat.

[WoW Forever](skills/wow-forever/SKILL.md) helps players and addon authors
diagnose missing buttons, compare UI layouts and plan changes across
characters. It works with player observations, a local Windows inventory
or an optional ForeverKit report. The game addon is separate.

## Install a skill

Each folder under `skills/` includes its own `SKILL.md` entry point.
Use the same complete folder with any agent that supports directory-based
skills. The shell example stages the skill first, then shows a Codex
project installation. With another host, use its discovery folder or
point it at the staged `SKILL.md` and keep its sibling files together.

For `spoken` or `readout`, copy the full commit SHA from the
[release record](CHANGELOG.md). For the unreleased `wow-forever` skill,
use a reviewed full commit SHA that contains its directory. Set `skill`
and `pin` below. Run from the consumer project root. Use a fresh
staging directory for each installation.
Keep staging and backups outside the project and skill discovery paths.

```sh
skill=spoken
pin='<full commit SHA>'
project="$PWD"
stage=$(mktemp -d)
dest="$project/.agents/skills/$skill"

(
  set -eu
  case "$skill" in spoken|readout|wow-forever) ;; *) exit 1 ;; esac
  git clone https://github.com/squid-quarters/agent-skills.git "$stage/source"
  git -C "$stage/source" checkout --detach "$pin"
  test "$(git -C "$stage/source" rev-parse HEAD)" = "$pin"
  git -C "$stage/source" archive --output="$stage/skill.tar" "$pin" "skills/$skill"
  tar -xf "$stage/skill.tar" -C "$stage"
  test -f "$stage/skills/$skill/SKILL.md"
  test -f "$stage/skills/$skill/LICENSE"
  case "$skill" in
    readout) test -x "$stage/skills/readout/scripts/check-render.py" ;;
    spoken) test -f "$stage/skills/spoken/scripts/spoken.py" ;;
    wow-forever)
      test -f "$stage/skills/wow-forever/scripts/inspect_client.py"
      test -f "$stage/skills/wow-forever/scripts/read_report.py"
      test -f "$stage/skills/wow-forever/fixtures/warrior.lua" ;;
  esac
)
```

Continue only if staging succeeded. Look for an existing copy in the skill
picker. When updating a project installation, close the session, move the
old directory at `"$dest"` to `"$stage/previous"` and save the prior full SHA
in `"$stage/previous.pin"`. Preserve any existing symlink and its target
separately. Install the complete staged folder.

```sh
mkdir -p "$project/.agents/skills"
test ! -e "$dest" && test ! -L "$dest" && mv "$stage/skills/$skill" "$dest"
```

Start a fresh session. In Codex, select `$spoken`, `$readout` or
`$wow-forever` and verify it resolves to the installed
`.agents/skills/<name>/SKILL.md`. In another agent, verify the resolved
skill path using its own discovery mechanism.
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
checker setup.
If you need a browser setup, install [agent-browser](https://github.com/vercel-labs/agent-browser)
with `npm install -g agent-browser@0.26.0` and run `agent-browser install`.
The installer can select a newer browser over time.

From the same consumer project and shell, create a finished synthetic sample
from the installed template. Open the resulting HTML with browser networking
disabled to check that the report renders and its navigation works offline.

```sh
sed -e 's/<title>Readout Template<\/title>/<title>Library Returns<\/title>/' \
    -e 's/ data-sample>/ >/' \
    "$dest/assets/template.html" > "$stage/sample.html"
python3 -B "$dest/scripts/check-render.py" "$stage/sample.html" \
  --strict-copy --out "$stage/screenshots"
```

Inspect the desktop and phone captures in both themes. Choose answers, open
**Reply**, and use **Copy reply** to copy the visible lines, such as `library-hours D1: A`,
for the originating chat. With clipboard access denied, select the text in
the reply field and copy it by hand. See the
[layout guide](skills/readout/references/layout.md) for manual checks.

## Check WoW Forever

With Python 3.9 or newer, run this from the same shell. It needs no
game installation, account, network connection or third-party packages.

```sh
python3 -B "$dest/scripts/read_report.py" "$dest/fixtures/warrior.lua"
python3 -B -m unittest discover -s "$dest/tests"
```

Ask the agent why the sample warrior's first Defensive Stance button
looks empty. It should distinguish Secondary's saved spell at slot 85
from the same spell on Berserker's page at 97. It should leave the
macro at 61 alone and explain that the sample cannot prove the cause.
See the [report guide](skills/wow-forever/references/foreverkit.md)
for the optional in-game workflow.

## Recover from a failed install or update

If discovery or the smoke check fails after an update, close the agent
session, move the failed directory from `"$dest"` to `"$stage/failed"`, and
move `"$stage/previous"` back to `"$dest"`. Recover the prior SHA from
`"$stage/previous.pin"`. Compare the
restored directory against an extraction from that pin, including the
checker’s executable mode for Readout. Start a fresh session to confirm discovery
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

For WoW Forever, run `python3 -B -m unittest discover -s skills/wow-forever/tests`
from the source checkout. Keep its [MIT license](skills/wow-forever/LICENSE)
and [origin record](skills/wow-forever/PROVENANCE.md) with the skill.

The repository is [MIT licensed](LICENSE). Keep Readout’s
[distribution terms](skills/readout/LICENSE), [original MIT notice](skills/readout/NOTICE)
and [origin record](skills/readout/PROVENANCE.md) with it. Reports keep
the embedded notice. Spoken includes its [MIT license](skills/spoken/LICENSE),
[origin record](skills/spoken/PROVENANCE.md) and the
[Fraunces font license](skills/spoken/assets/OFL.txt). Voice models and
runtime dependencies are separate downloads with their own terms.
