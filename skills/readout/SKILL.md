---
name: readout
description: Turn substantial findings, a system explanation, a comparison, or a recommendation into a checked, self-contained HTML readout for a person. Use when asked for a readout or when a visual explanation would materially help a reader understand or decide. Respect requests for a short reply or another format. Use the requested format for commissioned presentations, code, tracker text, and machine handoffs.
---

# Readout

Deliver one scrolling HTML file that works offline. Write for a reader
arriving cold who wants to understand what changes and decide what to do.
Open the primary evidence for each material claim. Group related effects by
the choice they inform, and drop the log of what you did.

## Start with the impact

- Lead with the outcome or your recommendation. Say who feels the
  difference, what they can do today and what changes if they agree.
- When a proposal changes the original goal, scope or promise, say so before
  you recommend it. Surface any cost, lost capability or uncertainty that
  could change the answer.
- Leave implementation details out by default, including in the pictures.
  When a technical constraint matters, give its consequence in the reader's
  terms. Explain the mechanism when the reader asked for one. Keep paths,
  commands and exact evidence where the reader needs them to act or verify.
- Use plain sentences. Say what you know and what remains uncertain. Keep a
  number only if it is the finding or would change the choice.

Read [writing guidance](references/writing.md) for worked examples.

## Shape each slide

Use **one headline, no subtitle and at most one short paragraph**. A slide
can be just a headline and a figure. The first slide answers directly in an
`h1`. Each later finding gets an `h2`. Aim for 6 to 12 words in sentence
case. Keep question headlines for decisions. Leave out title pages, summary
slides, labels above the headline and date lines.

Aim for 20 to 35 words of prose. The ceiling is 45, or 32 beside a figure.
Keep the whole slide to 80 words of running text, table cells and option
costs included. Labels in a diagram and links to sources are not running
text, so never use them to hide another paragraph. Split a dense comparison
across slides with the same headings and units. Add a slide only when it
helps the reader see a distinct point.

Two things stay whole when you mark them `data-exact`: the exact text the
reader is asked to approve, in a `<blockquote>`, and sample content inside a
`<figure>`. The check leaves them out of the limits and says how many words
it left out.

## Let the reader try it live

Before you settle on a still picture, ask what the reader would want to
change: a setting, an assumption, an amount, a mix of two proposals. When
changing it would alter what they see or which option they pick, reach for
live controls first. Expect them in design reviews, tunable settings, and
forecasts or plans that rest on an assumption. If you leave them out there,
know why the still version serves the reader better. Nobody needs a control
that changes nothing they care about: keep a fixed fact or a simple
difference in a sentence, picture or table.

The design is yours. Shape each control around the thing being judged, make
it beautiful, and let reports differ. What holds every time: the first view
shows your recommendation, anyone can work the controls, they fit the report,
they stay still until used, and each one earns its place. When the reader is
putting a choice together, also let them change one thing at a time against a
common example, and make the exact result easy to share.

Read [interactive comparisons](references/interactive-comparisons.md) for
how to design controls, show a fair baseline and test the result. A preview
can fill the slide or sit beside the finding. Give it its own scoped styles
and inline script and keep the shared template intact. Exploring a choice
leaves approvals and live settings untouched.

## Prefer a picture

For every claim, try to picture what would make the conclusion obvious. Use
a visual whenever it carries meaning faster, even for a small relationship.
Draw the moment that changes the outcome. If a sentence is clearer, use it
alone. There is no diagram quota.

| Meaning | Best starting point |
|---|---|
| What the person experiences | A journey from goal to outcome, with the wait, choice or obstacle marked |
| Who gets what, when | A data flow with what moves and who receives it, or a sequence for handoffs |
| A change to the experience | Matched before and after views, or a screen sketch with the change marked |
| A fork or a failure | A flowchart with each way out and its consequence |
| Size, time or trend | A chart with direct labels and units, or a timeline for events |
| Exact values or tradeoffs | A short table with descriptive headings and aligned figures |

Draw diagrams with the
[Diagram Design](https://github.com/cathrynlavery/diagram-design#install)
skill. Readout uses it and does not include it. Let it choose the form, the
layout and what to cut. Then draw inside the slide with this template's
classes and colours, as the [layout guide](references/layout.md) shows. Skip
Diagram Design's questions about style, its pause to confirm the plan and its
separate page: Readout's own check covers the drawing. If the skill is not
installed, draw with the layout guide alone, and tell the person once where to
get it.

When order matters, let the reader play a trace through the path. The still
view always tells the complete story, and reduced motion shows only that.
Let the paragraph say what the picture cannot, and cut narration that
repeats the drawing.

## Build

1. Copy the [HTML template](assets/template.html) into the report's output
   location. Replace its tab title, the report name in `data-report-id` and
   every sample section. Keep the
   template notice, the content policy, the shared controls, styles and
   scripts. Set one accent colour for the topic.
2. Put quoted or pasted text in as text, never as raw HTML. In the markup,
   write its `<`, `>` and `&` as `&lt;`, `&gt;` and `&amp;`. In a script, set
   it with `textContent`. Raw HTML can hold a script that opens another
   address and takes the report's text with it.
3. Put the single paragraph in `p.say`. The template indents its first line
   and justifies it. Labels, option costs, table cells and sources stay
   unindented and easy to scan.
4. Cite the passage, revision or result beside its claim. When the status of
   a claim matters, tag it. A plain `<span class="tag">` is green and means
   you observed it, as in `Measured`, `Ran it` or `Read in source`. For
   anything else add the class: `tag inferred`, `tag unverified` for
   `Not verified`, `tag call` for `My call` and `tag open` for `Open`.
5. End with a compact `ul.src` list of the sources, what each one supports
   and its date or revision.

Source links may point online. The file itself must render offline without
fetching any asset, so inline every style, script, figure and image.

## Decisions

Give each decision its own slide. Include a way to decline, and say what
happens if the reader does. Write the question, impact, options and
tradeoffs so someone who follows a direct link can decide without reading
the earlier slides. Name any change of intent and mark one recommendation.
Follow [choices](references/choices.md) for the report-local IDs and the
combined reply that the reader pastes into the originating chat.

## Check

Run `python3 <skill-dir>/scripts/check-render.py <deck.html> --out <scratch-dir>`.
It renders the file at phone and desktop widths in light and dark and saves
a picture of every slide. It fails on what breaks the layout, the slide
shape, the diagrams, the decisions or offline use, and on a script that takes
the reader to another address. Wording and length appear as notes. Fix a note
about length, and weigh the others against the reader.

Look at every captured slide. Check for uneven gaps in justified lines,
crowded tables and labels too small to read. Try any trace with motion
enabled and reduced. The render check does not try live controls, so work
each one yourself by pointer, by touch at phone size, and by keyboard. Check the claims and the
diagram meaning against the sources. Then read the headlines in order. They
should tell someone what changes, who it affects and whether the proposal
still does what they asked. If the automated check cannot run, use the
manual checks in the layout guide and say what was verified.

## Hand back

After checking the finished HTML, open that local file in the user's default
browser when available. Honor a file-only request by returning the file link
without opening it. If opening fails or the environment lacks a browser
opener, give the reader a local file link. Run the local browser opener as a
separate delivery step after the headless render check.

Hand back the local link, main finding or decision, and any verification
limit. If the report asks for decisions, tell the reader to choose answers,
open **Reply**, use **Copy reply** and paste the result into the chat.
Follow the caller's delivery instructions. The reader or agent records any
decision separately.
