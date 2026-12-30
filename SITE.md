# Preview the skill pages

The GitHub Pages artifact is the contents of `site/` under the project path `/agent-skills/`. There is no build step. Keep development notes out of the artifact. To make a local preview from the repository root, run

```sh
preview=$(mktemp -d)
mkdir "$preview/agent-skills"
cp -R site/. "$preview/agent-skills/"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$preview"
```

Open [the local catalogue](http://127.0.0.1:8000/agent-skills/). Stop the server with Control-C. The landing pages and full examples can also open directly from disk. The 404 page uses the project path to support nested URLs on the host.

Run `python3 -B tests/test_site.py`, then `python3 -B skills/readout/scripts/check-render.py site/readout/sample/index.html --strict-copy`. Check the catalogue, pause and replay, reduced motion, narrow screens, both themes and the no-WebGL fallback. Change the guest count across the capacity limit. Test playback, opening and closing the full samples and copying an install command with clipboard access blocked.

## Content

Spoken uses the public [essay](skills/spoken/fixtures/article.json), the released reader and a recording generated with Kokoro Heart. Its timeline records the audio digest. Keep the reader and artwork [notices](skills/spoken/PROVENANCE.md), the MIT notice in the invented ferry report, and the local font licences. The landing-page ferry is an original, programmatically drawn SVG. The still is the initial 36-guest SVG with the hidden second boat removed. Keep the static drawing and running example in sync.

## Release

This change does not enable Pages. Before deployment, confirm the approved revision and its example materials. Stage only the site assets, excluding Markdown. Check the project prefix and direct sample links on the candidate. Save the last known good artifact for rollback. After deployment repeat those checks on the public URL. If they fail, restore the previous artifact or unpublish a failed first deployment.
