# Squid Quarters Agent Skills

[Readout](skills/readout/SKILL.md) turns findings, explanations, and decisions
into a standalone HTML report. It includes an offline template, authoring
guides, and a browser checker. Readers only need a browser.

## Install Readout in a Codex project

Use the full verified commit SHA from the
[release record](CHANGELOG.md). From the consumer project root, set `pin` to
that SHA and run this block. It extracts the complete skill directly from the
pinned Git tree, including both MIT notices and the executable checker.
[Agent Skills format](https://agentskills.io/specification)

```sh
pin='<full commit SHA>'
project="$PWD"
stage=$(mktemp -d "$project/.readout-stage.XXXXXX")
dest="$project/.agents/skills/readout"

(
  set -eu
  git clone https://github.com/squid-quarters/agent-skills.git "$stage/source"
  git -C "$stage/source" checkout --detach "$pin"
  test "$(git -C "$stage/source" rev-parse HEAD)" = "$pin"
  git -C "$stage/source" archive --output="$stage/readout.tar" "$pin" skills/readout
  tar -xf "$stage/readout.tar" -C "$stage"
  test -f "$stage/skills/readout/SKILL.md"
  test -x "$stage/skills/readout/scripts/check-render.py"
)
```

Continue after the staging block succeeds. Check for an existing Readout
installation or another `readout` in the skill picker. For an update, move
the existing `"$dest"` directory to `"$stage/previous"` and save its prior
full SHA in the sibling file `"$stage/previous.pin"`. Keep that file outside
the backup directory so the restored directory matches the pinned tree.
Keep staging and backups outside skill discovery.
Install the complete staged directory with the following commands.

```sh
mkdir -p "$project/.agents/skills"
test ! -e "$dest" && test ! -L "$dest" && mv "$stage/skills/readout" "$dest"
```

Start a fresh Codex session from the consumer project. Find `readout` in
the skill picker or type `$readout` to select it. Confirm it resolves to
`.agents/skills/readout/SKILL.md` in this project, then run the smoke
check below. Record the new pin after both checks pass.

## Smoke check the installed copy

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

## Recover from a failed install or update

If discovery or the smoke check fails after an update, close the Codex
session, move the failed directory from `"$dest"` to `"$stage/failed"`, and
move `"$stage/previous"` back to `"$dest"`. Recover the prior SHA from
`"$stage/previous.pin"`. Compare the
restored directory against an extraction from that pin, including the
checker’s executable mode. Start a fresh Codex session to confirm discovery
at the expected path and repeat the smoke check. For a failed first install,
move the added directory out of discovery and confirm Readout's entry is
gone in a fresh session.

## Verification and license

The checked environment was macOS 26.5.2 with Codex CLI 0.174.0, Git 2.48.0,
Python 3.12.2, agent-browser 0.26.0, and Chrome for Testing 152.0.7977.75.
From a source checkout, run `python3 -B tests/test_check_render.py -v`. The
suite skips browser tests when the CLI is absent. The checker uses local HTML
and the documented Chromium checks. Other browser engines and assistive
technologies have separate verification needs.

The repository is [MIT licensed](LICENSE). The complete installable folder
includes the [distribution terms](skills/readout/LICENSE), the
[original MIT notice](skills/readout/NOTICE), and the
[origin and attribution record](skills/readout/PROVENANCE.md). Reports
derived from the template retain its embedded MIT notice.
