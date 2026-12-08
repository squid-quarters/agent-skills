# Show choices without recording them

An open question needs the context, available options, what follows from
each, and a recommendation if supported. Use the template’s
`.open-choice` section for an ordinary untracked choice. It reads as text
offline and needs no tracker ID or widget.

When the caller provides a real decision ID, give its section that exact
`id` and use the same value on `.decision[data-id]`. Write the question and
its evidence so a reader landing at the anchor can answer it in context.
Preserve the caller’s option order. The first `.option` is A, the second B,
and so on, up to Z. Give each option a heading and a `.costs` line for the
tradeoff, and mark the recommendation with `.rec` and visible text.

Keep the template’s draft bar if using tracked controls. Picks and optional
notes stay in the browser. The Copy draft control prepares text for the
reader to send using their agreed process. The responsible person or system
records the answer. The file has no tracking, submission or approval
authority.

Check the fragment with the actual ID, the option order, the visible draft
and keyboard operation. Keep options as static text or use an untracked
choice if the supplied identifiers or response format do not fit the controls.
