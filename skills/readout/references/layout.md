# Layout and render checks

## Slides

Let people see the answer before they scroll. Open with the outcome in the
`h1` and put a short key phrase inside a `span` for emphasis. Use the other
half of the opening for real evidence when it helps, such as the gap a delay
leaves or the path a policy changes. With no useful picture, remove the
figure and the `split` class.

Use a semantic `main`, a single `h1`, and one heading for each slide-sized
`section.slide`. Put its content in `.wrap`. Use `.split` for text beside a
tall figure, `.pair` for matched views and `.table` for a comparison. Most
slides use plain paper. Use `s-answer` for the opening only, `s-tint` to set
a decision apart and `s-ink` for an important comparison.

Set `--accent` for the topic and keep it across reports on the same topic.
Start with the template blue `#2545ab`, green `#00694f`, violet `#6d28d9` or
teal `#0b6a75`. White text on the accent needs a contrast of 5.5:1. The
template derives a lighter shade for dark mode. Use `pick` for the
recommendation and `warn` for a risk, and name the difference in words too.

Keep the template's headings and body type, which use fonts that come with
the reader's device. Shorten a headline before changing its size: three
lines on a desktop is the most. Give prose a single `p.say`. The template
indents its first line, justifies it, hyphenates long words and leaves the
last line natural. A paragraph that holds `code` or a `.ref` is left-aligned,
and neither gets a hyphen of its own. Put every command and path in `code`.
Rephrase a line with uneven gaps, and check it on a phone.

Keep the skip link, visible keyboard focus, native scrolling, and both the
light and dark palettes. Keep the reply closed until the reader asks for it.
Use inline CSS, script and SVG, and keep the template's content policy.
Embed a screenshot only when it is evidence, as a data URI. A source link
can go to a public URL if the reader chooses to open it.

## Tables

Give each row a name in a leading `th scope="row"` and each column one in
`th scope="col"`. Prefer at most four columns and four rows. Put `r` on
numeric headings and cells, and write the unit with the value. Use a short
phrase per cell. Spell out an unknown value so it never looks like zero.
Keep the order, units and precision the same when you split a table, and
repeat its headings.

On a phone each row stacks, with every value beside its column name. Give
each data cell a `data-label` that matches its column heading, so the table
also stacks without JavaScript. The template fills in missing labels when
scripts run.

## Choose a picture

- Use a flow for a path with a consequential step, a journey for what a
  person goes through, a branch for a choice, a sequence for an exchange, a
  boundary drawing for ownership, and a matched pair for a material before
  and after. For a screen, use a `zone` for the screen and a `box` for each
  region. Use a table for comparable values, and a sentence for a simple
  statement.
- Mark the moment the reader waits, gains access or loses a choice. Show
  feelings or scores only when you have evidence for them. For moving data,
  label what moves, who can see it and any boundary it crosses.
- Every box is a distinct idea and every arrow carries information. Two
  boxes that always go together are one box. Past nine boxes, twelve arrows
  or two highlights, draw an overview and a detail.
- For sizes, label each bar directly and start bars at zero on one scale.
  When there is a quota, a full bar means the whole allowance. Otherwise the
  longest bar is the largest value.

## Draw it

The [Diagram Design](https://github.com/cathrynlavery/diagram-design) skill
decides what to draw and how to lay it out. This section says how the drawing
fits in a slide: use these classes and sizes in place of its page, fonts and
colours, so every diagram matches the report and works in both themes.

Put an inline SVG in a `figure` with `class="dg"` on the SVG. Use
`role="img"`, unique IDs on its `title` and `desc`, and connect those IDs
with `aria-labelledby` and `aria-describedby`. The `desc` says what a reader
should learn, including where each branch leads. Write arrows first, then
their labels, then boxes and the words in them. The template provides the
shared arrow marker.

| | `tall` | `wide` |
|---|---|---|
| Markup | `<figure class="diagram tall">` | `<figure class="diagram wide">` with a `div.frame` round the SVG |
| `viewBox` | `0 0 420 H`, with `H` up to about 560 | `0 0 960 H`, with `H` up to about 440 |
| On a wide screen | sits beside the text in a `split` | takes the full width under the text |
| On a phone | shrinks to fit | keeps its size and scrolls sideways in its frame |

Prefer `tall`, because a phone shows all of it at once. Give the frame of a
wide diagram `tabindex="0"`, `role="region"` and a descriptive `aria-label`.

| Class | On | Means |
|---|---|---|
| `box` | `rect`, `polygon` | a step or a part: `rx="8"` for a step, half the height for a start or an end, a four-point polygon for a choice |
| `box pick` | | the change you recommend |
| `box warn` | | the step that fails or loses something, or where the risk in the headline would strike |
| `box ghost` | | outside our control, optional, not yet tried, or gone after the change |
| `zone` | `rect` | a boundary round boxes that belong together, drawn first |
| `edge` | `path`, `line` | a connector with an arrowhead at its end |
| `edge plain`, `edge both` | | no arrowhead, or one at each end |
| `edge pick`, `edge warn`, `edge soft` | | the path the change opens, the path that goes wrong, an optional path or a reply |
| `name`, `sub` | `text` | a box's name, and one line under it, both centred on `x` |
| `lbl` | `text` | up to four words beside a line, with `pick` or `warn` to match it |
| `mono` | `text` | a command or a path |
| `mask` | `rect` | a patch of the slide's background behind a label that crosses a line |

Each colour makes a claim, so check it against the text. A drawing of
something that simply works needs neither `pick` nor `warn`. A check that
can fail is a choice: draw it as a diamond with every way out labelled.

- **Room for text.** A name takes about 9.5 units a character and a `sub` or
  `lbl` about 8.5. Make a box at least as wide as its longest line plus 32.
  A box with a name and a `sub` is 72 high, with baselines 31 and 54 below
  its top. A box with a name only is 48 high, with its baseline at 30. Leave
  40 to 48 between boxes. Text stays at 16 units or more.
- **Connectors.** Run them level or upright, clear of other boxes and
  labels. Turn through a quarter circle of radius 8: from `(332, 88)` up and
  right to `(528, 68)` is `M332 88V76Q332 68 340 68H528`. Two lines never
  share a path.
- **Labels.** Start a label 16 units to the right of an upright line, or put
  its baseline 12 to 14 above a level one. Label a choice's ways out with
  the answer.
- **Before and after.** Put two `tall` figures in `div.pair`, each with a
  short `figcaption`. Keep the parts in place and change only what the
  proposal changes.

## Let the reader trace a path

When the order of a path helps, add `data-flow` to the figure and
`data-step="1"`, `data-step="2"` and so on to its `.edge` paths. Draw each
path from its source to its destination and number one route in order, up to
eight steps. Leave other branches unnumbered. Never animate two branches as
if both happened.

The template adds Play, Pause, Resume and Replay. The trace runs once each
time the reader asks for it. Every label and arrow stays readable at rest,
in print, with reduced motion, without scripts and with `?motion=static`
after the file name, before any `#D1`. Check the order against the evidence, and make sure
the moving mark never covers a label.

For any other motion, use it only to show a sequence, a state change or a
cause. Start it when the reader acts, and make the still view complete.

## Verification

The checked setup uses Python 3.12.2 and agent-browser 0.26.0 or 0.45.1 with a
compatible Chromium runtime. The checker launches Chromium with no way to reach
the network, so nothing a report asks for is fetched. It reports the remote
images, styles, fonts and frames a report uses. The report's offline policy
refuses network requests from scripts, including fetch, beacons and WebSockets.

To block the network, the checker adds to `AGENT_BROWSER_ARGS`. It keeps what
that variable already holds, except proxy switches. agent-browser 0.26.0 cuts
a value at its commas; 0.45.1 keeps it whole. Browser arguments from an
agent-browser config file don't apply during the check, so put any you need in
the variable. If your agent-browser settings attach to a browser that is
already running or hosted elsewhere, the checker can't block its network.

Before opening the report, the checker rejects script elements with a source
address, `javascript:` addresses, inline event attributes such as `onload`,
meta refresh, and scripts that call `window.open` or set `location`. It also
checks HTML inside a frame's `srcdoc`. The source check reads script text.
It can miss behavior such as a script clicking a link it made, inserting HTML
later or using `window['location']`. Review any scripts
you did not write or take from the template.

The source check can flag a literal script example even where a browser
would display it as text. Escape quoted markup in titles and text areas too.
For example, write `&lt;script src="demo.js"&gt;&lt;/script&gt;` to show the
tag to a reader.

It checks the retained MIT notice and early offline policy, looks
for hidden report sections, and uses real Tab input to check that focus
reaches the skip link first and the theme button near the report entry.
It fails a slide with more than one title or paragraph, with a subtitle, or
with a trace whose steps are not numbered in order.
For decisions, it intercepts both the first option's clipboard write and the
partial reply copied after a keyboard selection. It checks that Reply opens
by keyboard, the text stays selectable on refusal, and Escape closes the
popover and restores focus at both widths.
Exit status 0 indicates the configured checks passed, 1 indicates
findings, and 2 indicates the check could not run. `--no-screenshots` is for
a quick rerun. The checker uses its own browser session and closes it. It
runs with reduced motion, so it never plays a trace or works a live control.

Open the relocated file offline. At desktop and phone widths in light and
dark, inspect each section for overlap, clipping, label size, contrast,
uneven gaps in justified lines and reading order. Tab through the report and
inspect each focus indicator against its background. Activate the skip link
and theme control, and try slide navigation.
Try reflow at increased zoom and inspect the report with the target screen
reader when required for the audience. Follow internal citation links and check that external sources are available
to the intended reader. Check the figure against the cited mechanism,
including the outcome of each branch. Play each trace with motion enabled,
and check that nothing is lost with reduced motion. Tab to the choice and
copy controls and inspect their focus rings. Choose across decisions, change
or clear an answer, and check that the reply reflects it. With clipboard
access denied, check that the text remains visible and selectable.
These inspections also serve as the manual fallback when automation is
unavailable.
