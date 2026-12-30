# Squid Quarters skill pages

GitHub Pages serves [the catalogue](https://squid-quarters.github.io/agent-skills/), [Spoken](https://squid-quarters.github.io/agent-skills/spoken/) and [Readout](https://squid-quarters.github.io/agent-skills/readout/) from `main` at `/docs`. A merge that changes this directory publishes the result. Get approval for the public change before merging. Keep private material and development notes outside `docs/`. The empty `.nojekyll` file lets Pages serve the static files as written.

## Preview a candidate

From the repository root, serve a copy under the project path.

```sh
preview=$(mktemp -d)
mkdir "$preview/agent-skills"
cp -R docs/. "$preview/agent-skills/"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$preview"
```

Open [the local catalogue](http://127.0.0.1:8000/agent-skills/). Stop the server with Control-C. The landing pages and examples also open directly from disk. The 404 page links back to the project path even for nested URLs.

Run the local checks with Python 3.12, agent-browser and Chromium. Save screenshots outside the published directory.

```sh
python3.12 -B tests/test_site.py
python3.12 -B tests/test_readout_site.py
python3.12 -B skills/readout/scripts/check-render.py docs/readout/sample/index.html --strict-copy --out "$(mktemp -d)"
```

Inspect line breaks and slide navigation at phone and desktop widths in both themes. Try reduced motion, pause and replay, the fallback without WebGL, changing the guest count across the capacity limit and playing the article. Open both full examples, check focus after closing and try the install commands with clipboard access blocked.

## Content

Spoken uses the public [essay](skills/spoken/fixtures/article.json), the released reader and a recording generated with Kokoro Heart. The timeline records the audio digest. Keep the reader and artwork [notices](skills/spoken/PROVENANCE.md) and the MIT notice in the invented ferry report. The landing-page ferry is an original SVG drawn in code. Its still shows the initial 36 guests with the hidden second boat removed. Keep the still and running example in sync.

The fonts are served locally. Keep the SIL Open Font Licenses in [docs/fonts](docs/fonts) with Archivo, DM Sans, Fraunces and Newsreader. DM Sans uses the Latin variable weight file from `@fontsource-variable/dm-sans` 6.0.1.

## Verify and recover a release

Record the reviewed commit and tree, then save a copy of the release with `git archive --format=zip --prefix=agent-skills/ HEAD:docs > "$preview/agent-skills.zip"`. Check it with `unzip -tq "$preview/agent-skills.zip"`. Confirm the Pages build used the approved commit on `main`. Compare the public HTML, scripts, styles, fonts, illustrations and recordings to the candidate. Open the catalogue, the introductions and both direct sample links on the live site.

If the first deployment fails, use **Settings → Pages → Unpublish site** to take it offline. For a later rollback, restore `docs/` from the last verified commit in a reviewed, approved PR. Repeat the public checks after the build.
