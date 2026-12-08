# Layout and render checks

## Sections

Use a semantic `main`, a single `h1`, and a heading for each slide-sized
`section.slide`. Put prose or a figure in `.wrap`. Use `.split` for a figure
beside prose that stacks on narrow screens. Keep tables semantic with column
and row headings. For the template’s responsive `.table`, give each data cell
a `data-label` matching its column header so its meaning survives without
JavaScript. The template fills missing labels for enhanced viewing.

Keep the skip link, visible keyboard focus, native scrolling and readable
light and dark palettes. Use inline CSS, script and SVG. Embedded data images
are available when essential. Keep the template’s resource policy. A source
link can navigate to a public URL if the reader chooses to open it.

## Figures

- Use a flow for a path with a consequential step, a branch for a choice,
  a sequence for an exchange, a boundary drawing for ownership, and a
  matched pair for a material before and after. Use a table for comparable
  values, and prose for a simple statement.
- Draw each outcome and put its condition beside its connector. Route edges
  horizontally and vertically, clear of other boxes and labels. Highlight
  only the relevant change, risk or outcome. Make the same meaning available
  through labels and text alongside color.
- Put the SVG in a `figure` with `class="dg"` on the SVG. Use `role="img"`,
  unique IDs on its `title` and `desc`, and connect those IDs with
  `aria-labelledby` and `aria-describedby`. Explain what changes and where
  each branch leads. Use `.box`, `.edge`, `.name` and `.lbl` so the checker
  can identify visible geometry and text. The example provides the shared
  arrow marker. Draw lines behind nodes and separate adjacent edges.
- Prefer a narrow viewBox that fits a phone. When the content needs width,
  use `figure.diagram.wide` and put the SVG in a `div.frame` with
  `tabindex="0"`, `role="region"` and a descriptive `aria-label`. The frame
  scrolls independently. Split a dense figure to keep labels readable.

## Verification

The checked setup uses Python 3.12.2 and agent-browser with a compatible Chromium
runtime. It checks the retained MIT notice and early offline policy, looks
for hidden report sections, and uses real Tab input to check that focus
reaches the skip link first and the theme button near the report entry.
For decisions, it intercepts both the first option's clipboard write and the
partial reply copied after a keyboard selection. It checks the selectable
reply field on a simulated refusal at both widths.
Exit status 0 indicates the configured checks passed, 1 indicates
findings, and 2 indicates the check could not run. `--no-screenshots` is for
a quick rerun. The checker uses its own browser session and closes it.

Open the relocated file offline. At desktop and phone widths in light and
dark, inspect each section for overlap, clipping, label size, contrast and
reading order. Tab through the report and inspect each focus indicator
against its background. Activate the skip link and theme control, and
try slide navigation.
Try reflow at increased zoom and inspect the report with the target screen
reader when required for the audience. Follow internal citation links and check that external sources are available
to the intended reader. Check the figure against the cited mechanism,
including the outcome of each branch. Tab to the choice and copy controls
and inspect their focus rings. Choose across decisions, change or clear an
answer, and check that the reply reflects it. With clipboard access denied,
check that the text remains visible and selectable.
These inspections also serve as the manual fallback when automation is
unavailable.
