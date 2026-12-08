# Ask for a decision the reader can return to chat

Give each decision its own section with the question, evidence, options and
consequences. Choose a short report name such as `library-hours` and put
it in `data-report-id` on the template's `<main id="report">`. Use up to 32
lowercase ASCII letters, digits and hyphens, with a letter or digit on both
sides of each hyphen. Use a distinct name for each report in the same chat.

Assign `D1`, `D2` and so on in reading order. Use the same ID on the section
and its `.decision[data-id]` so `#D1` opens at that question. Inside the
decision, use one direct-child `.option` per answer. The template letters
them A through Z in order and adds a native Copy button to each. Give every
option an `h3` and a `.costs` line for its tradeoff. Mark the recommendation
with `.rec` and visible text. See both decisions in the
[template](../assets/template.html).

Tell the reader to use a Copy button and paste the answer into the chat where
they received the report. For example, the first option of the first decision
copies `library-hours D1: A`. If clipboard access fails, the button reveals
an answer field for manual copying. Keyboard activation normally focuses and
selects the text. The reader can also select it in the field by hand.

Check that the fragment opens at the question, Tab reaches the wanted option,
and Enter or Space prepares its answer. The reader or agent records the
decision separately after it is sent in chat. The HTML sends nothing.
