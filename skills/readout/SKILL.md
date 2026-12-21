---
name: readout
description: Turn substantial findings, a system explanation, a comparison, or a recommendation into a checked, self-contained HTML readout for a person. Use when asked for a readout or when a visual explanation would materially help a reader understand or decide. Respect requests for a short reply or another format. Use the requested format for commissioned presentations, code, tracker text, and machine handoffs.
---

# Readout

Write for a reader arriving cold. Identify what they need to predict, decide or
do. Open the primary evidence for each material claim. Lead with the answer,
then explain what happens, why it matters and what follows. Cite the passage,
revision or result beside its claim. Mark disagreements, proposals and limits
on verification where they affect the reader.

- Use [writing guidance](references/writing.md) to shape the explanation.
- Copy the [HTML template](assets/template.html) into the report's output
  location. Replace its tab title and sample sections. Keep the template
  notice in the HTML. Use one finding per
  section and choose the blocks and length appropriate to the reader. Keep
  the template’s palette, type hierarchy, spacing and navigation.
  Keep the meaning in semantic HTML and inline figures. Source links may point
  online. The file itself must render offline without fetching any assets.
- Draw a mechanism, branch or boundary when a picture helps the reader
  predict the outcome. Use [diagram and layout guidance](references/layout.md)
  for accessible SVG, tables and screenshots.
- When the reader might combine parts of different proposals or change an
  assumption that could shift your recommendation, use an
  [interactive comparison](references/interactive-comparisons.md). Show
  the recommendation in the initial HTML. Let readers vary one choice at
  a time against the same example and share their exact settings. For a
  simple difference, use a sentence, picture or table.
- Present any decision the reader needs to answer with its options and
  consequences. Follow [choices](references/choices.md) for report-local IDs
  and a combined reply the reader can paste into the originating chat.
- Run `python3 <skill-dir>/scripts/check-render.py <deck.html> --out <scratch-dir>`.
  Inspect all captured sections at phone and desktop widths in light and
  dark. Fix broken geometry, navigation and links. Check the claims and
  diagram meaning against the sources. If the automated check cannot run,
  use the manual checks in the layout guide and say what was verified.

After checking the finished HTML, open that local file in the user's default
browser when available. Honor a file-only request by returning the file link
without opening it. If opening fails or the environment lacks a browser
opener, give the reader a local file link. Run the local browser opener as a
separate delivery step after the headless render check.

Hand back the local link, main finding or decision, and any verification
limit. Follow the caller's delivery instructions. The reader or agent records
any decision separately.
