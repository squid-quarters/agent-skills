# Ask for a decision the reader can return to chat

## Write the question

Give each decision its own slide. The `h2` asks one question about the
outcome, for a reader who may land there through a direct link. In the
single `p.say`, give the original intent and say who gains, loses or has to
act. If the proposal changes that intent, say exactly how. If it keeps the
goal, spend the space on the tradeoff. Explain an implementation only when
it is the subject of the decision. Otherwise turn a constraint into its
consequence, such as a longer wait or wider access.

For example, “Should a saved reply go straight to the team?” makes a change
of authority visible. “Today you review a draft before anyone sees it.
Automatic sending would let the team act at once, and you would lose that
review.” The options might be “Keep the review”, which makes the team wait,
and “Send at once”, which lets a mistake reach the team.

Always include a way to decline, and let its cost line say what happens
then. State which option fits the reader's goal and why. A recommendation
never grants permission, and silence is not an answer.

## Show the exact text to approve

When the reader is asked to approve wording, such as a rule, a message or a
command, put all of it in a `<blockquote data-exact>` on a slide of its own,
after a one-line `p.say`. Link the decision to that slide. The check leaves
the marked text out of the limits, so never shorten it to fit. It also says
how many words it left out: none of them may be your own prose.

## Build the block

Choose a short report name such as `library-hours` and put it in
`data-report-id` on the template's `<main id="report">`. Use up to 32
lowercase ASCII letters, digits and hyphens, with a letter or digit on both
sides of each hyphen. Use a distinct name for each report in the same chat.

Assign `D1`, `D2` and so on in reading order. Use the same ID on the section
and its `.decision[data-id]` so `#D1` opens at that question. Inside the
decision, use one direct-child `.option` per answer. The template letters
them A through Z in order and adds a native radio and a single-answer copy
button to each. Give every option an `h3` for its name and one `p.costs` for
its tradeoff in a short phrase, and no other paragraph. Mark one
recommendation with `.rec` and visible text. See both decisions in the
[template](../assets/template.html).

## How the reader answers

Keep the template's reply popover after the report. The reader chooses
answers, opens **Reply**, uses **Copy reply**, and pastes the result into the
originating chat. Say so when you hand back the report, so the slide can
spend its paragraph on the decision. The panel shows one line per answered
decision in report order, such as `library-hours D1: A` followed by
`library-hours D2: B` on the next line. Changing a choice replaces its line.
**Clear D1** removes that line. **Review reply** opens the same controls from
each decision, including on a phone. Close the popover with **Close** or
Escape to resume reading.

The individual Copy buttons copy just their own answer and leave the reply
intact. If clipboard access fails, the reply stays in its selectable field.
An individual copy failure reveals a field for that answer. Choices last
for the open page and clear on reload.

Check that the fragment opens at the question, Tab reaches its options,
Space or the arrows selects an answer, and Copy reply copies the visible
lines in report order. A partial reply is a complete answer to the questions
it names, and the others stay open. The reader or agent records the
decision separately after it is sent in chat. The HTML sends nothing.
