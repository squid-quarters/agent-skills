# Ask for a decision the reader can return to chat

Give each decision its own section with the question, evidence, options and
consequences. Choose a short report name such as `library-hours` and put
it in `data-report-id` on the template's `<main id="report">`. Use up to 32
lowercase ASCII letters, digits and hyphens, with a letter or digit on both
sides of each hyphen. Use a distinct name for each report in the same chat.

Assign `D1`, `D2` and so on in reading order. Use the same ID on the section
and its `.decision[data-id]` so `#D1` opens at that question. Inside the
decision, use one direct-child `.option` per answer. The template letters
them A through Z in order and adds a native radio and a single-answer copy
button to each. Give every
option an `h3` and a `.costs` line for its tradeoff. Mark the recommendation
with `.rec` and visible text. See both decisions in the
[template](../assets/template.html).

Keep the template's reply popover after the report. Tell the reader to choose
answers, open **Reply**, use **Copy reply**, and paste the result into the
originating chat.
The panel shows one line per answered decision in report order, such as
`library-hours D1: A` followed by `library-hours D2: B` on the next line.
Changing a choice replaces its line. **Clear D1** removes that line.
**Review reply** opens the same controls from each decision, including on
a phone. Close the popover with **Close** or Escape to resume reading.

The individual Copy buttons copy just their own answer and leave the reply
intact. If clipboard access fails, the reply stays in its selectable field.
An individual copy failure reveals a field for that answer. Choices last
for the open page and clear on reload.

Check that the fragment opens at the question, Tab reaches its options,
Space or the arrows selects an answer, and Copy reply copies the visible
lines in report order. The reader or agent records the
decision separately after it is sent in chat. The HTML sends nothing.
