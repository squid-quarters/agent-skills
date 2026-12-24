# Interactive comparisons

Start with the question the reader would ask after seeing your recommendation. “Can I keep the colours from this one and use the layout from that one?” is a good reason to give them controls. “Which option costs less?” usually needs only a table. If the answer depends on usage, a slider with the break-even point marked can explain when the recommendation changes.

## Make a fair comparison

- **Lead with a judgement.** Open on a workable recommendation. Say why you chose it, what it gives up and when you would choose differently. For a forecast, open on the reader’s situation today and mark what you recommend there. A few named presets should represent genuinely different approaches. Give the reader a quick way back to the recommendation.
- **Decide what stays fixed.** Match the content, scale, framing and starting conditions across alternatives. Give them stable labels and positions. Use real material when appropriate or clearly labelled, realistic samples. Identify which current settings you verified. Leave unknowns visible.
- **Separate the choice from the viewing conditions.** Give independent choices independent controls. Keep a shared setting linked wherever it applies. Let the reader stress the result with the same long name, warning, narrow window or usage scenario on both sides. Switching examples or the surrounding theme should preserve the design they built.
- **Show consequences immediately.** Keep the affected content next to the control. Show the actual output or experience at a useful size. A swatch alone cannot show whether a warning is legible. For calculated outcomes, show units and assumptions and distinguish estimates from measurements. Offer only combinations the product can support, or explain the constraint where it matters.
- **Preserve the reader’s work.** Make comparison with the current version reversible. Bring back their custom mix when they switch away and return. Remembering it after a reload is a bonus: some viewers block storage, so wrap every storage call (`localStorage`, `sessionStorage`) in `try`/`catch` and make the control work fully without it. As soon as a setting departs from a preset, show the actual selection. Keep a readable summary available to select or copy even if clipboard access fails. Include every setting needed to reproduce the choice and leave out temporary viewing conditions.

## Design the control

Toggles, sliders and dropdowns are a starting point. Ask what the reader would reach for if the thing were in front of them, and build that when it explains more. They might drag the break-even point along the chart, scrub through a day, pull a divider between before and after, turn a dial that repaints the room, or pick a palette from swatches that are the real thing in miniature. The best control shows its effect while it moves.

Give it the care you would give the finding: considered type and spacing, smooth feedback, and motion that explains a change. Let the subject suggest the form, so two decks on different subjects look different. This guide names no standard set of controls on purpose, and the examples here are not a menu.

Freedom of form keeps four promises:

- **Anyone can work it.** It has a visible label, shows its current value, and responds to touch and keyboard. A native input, restyled as far as you like, gives you most of this. A custom one needs the same role, name, value and keys.
- **It fits the deck.** Its frame uses the deck’s type, accent, and light and dark themes. The sample inside can look like itself.
- **It stays calm.** Reduced motion removes the movement and keeps the result. Nothing moves until the reader acts.
- **It earns its place.** If the reader can move it and learn nothing, take it out. A few controls that matter beat a full panel.

## Worked example

A reader wants to tell two terminal hosts apart. Start with a pair of dark palettes that are easy to distinguish. Show the same command, branch, warning and cursor in both terminals. Give each host its own palette selector and let the reader change the badge style for both. Host names and different symbols still identify the machines without colour.

The reader borrows the second host’s palette for the first, then takes a light palette from a different pair for the second. They try a failing build, compare the first host with its verified current appearance, and return to their mix. The answer still reads “Studio in Sea glass, Travel in Opal, soft badge.” A preset letter alone would have lost the decision.

For a plan comparison the same idea works differently. Hold the workload constant across plans. Let the reader vary demand and see the total for each plan at that demand. If they are choosing a plan, demand is an assumption to record alongside the estimate. If they are choosing a capacity limit, the limit belongs in the answer itself.

## Fit it into a readout

Use a figure on the relevant slide. Put the recommended result and its main tradeoff in the initial HTML so a screenshot or a viewer without scripts still tells the story. Give a larger comparison the full width of a slide. Use labels and a caption inside the figure so the slide keeps a single headline. Put `data-exact` on the element that holds the samples. The render check leaves out what is inside it, results that change with the controls included. State the main tradeoff in the `figcaption`, in a sentence, which does count. Put names and values in `label`, `legend`, `output` or `button`. The check leaves those out of the word limits unless they sit in a paragraph, list, table or caption, so keep them short yourself. Its wording rules still read them. A `<p>` in the figure counts as the slide’s one paragraph, and a heading there as a subtitle. Aim to fit the whole figure in a window of 1280 by 800, so the control and its effect are seen together.

On a phone, stack matched examples or switch between them in place. Keep the detail that decides the choice visible without sideways scrolling. For instance, when reviewing a desktop inbox on a phone, show the relevant rows with the sender, timestamp and urgent subject intact. Label a condensed preview if it changes the original layout.

Keep the deck’s shared styles, accent, navigation and decision code intact. Add only the figure’s own scoped CSS and a separate inline script in the same file. Attach events with `addEventListener`: the render check fails inline ones such as `onclick`. Scope queries and events to the figure, label every control and keep keyboard focus on the one being used. The arrow keys move between slides, so call `preventDefault` on any key that a custom control handles. Keep sample colours inside the sample. Avoid external embeds and global shortcuts.

Keep the preview outside the template’s `.decision` blocks. A local **Copy choice** button may copy the summary. It must never send, approve, install or apply anything. Use [Choices](choices.md) for the report’s actual questions. If an option allows a custom combination, tell the reader to paste its full summary alongside their copied reply. **Copy reply** contains only the report name, question IDs and option letters. It cannot capture custom settings.

## Check what the reader can actually do

Run the normal render check. It does not try your controls, so a dead or unlabelled one passes. Then exercise the paths the preview offers in the intended viewer. For a design comparison, start from a preset, change one variable, combine settings across presets, switch context, compare with the baseline and return. For a forecast, try values on either side of the point where the recommendation changes. Confirm that unrelated settings stayed put, the summary describes the visible result, and resetting restores the recommendation. Try an awkward input or boundary value and the manual copy path.

Inspect the changed states on a phone and desktop in light and dark surroundings. Check legibility, keyboard operation, visible focus, and identification without colour or motion. Verify that slide navigation and the report’s answers still work and that a static view makes sense. Report any material difference between the preview and the real product.
