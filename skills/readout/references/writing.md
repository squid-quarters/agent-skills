# Write the answer the reader came for

Read enough of the underlying material to describe the actual sequence and
its consequences. A change request can establish intent. Current code,
instructions or observed behavior establish what runs. Test records establish
what was exercised. Cite each for the claim it supports, and explain where two
sources disagree. Give a meaningful link label and, where it matters, a stable
revision, section or date.

Then write as you would explain it to a bright, busy colleague who has not
seen the material and will act on what you say. Say what is wrong or what
changes, why it matters to them and what you would do, in that order.

The passages below are invented. Read each pair for how the second version
is built. Their phrases are not there to be reused.

## Lead with what changes for the reader

Before:

> Should we enable automatic retries for the outbound queue?

After:

> **Should the app try to send your message again?**
>
> You asked to review failed messages before they go out again. Automatic
> retries would deliver some of them sooner, and they would skip your review.

The first version names a feature. The second says who gains, what they lose
and that the proposal changes what they asked for. If the reader asked how
retries work, explain the mechanism. Otherwise the missing review is what
matters.

## Give the result, and leave out the work

Before:

> **Backup audit: 5 findings across 14 files**
>
> The audit covered 14 files and surfaced 5 issues. 3 are fixed and 2 remain
> open. All 46 tests pass.

After:

> **Your photos went six weeks without a backup**
>
> After the move, the backup kept checking an empty folder. Last night it
> copied the whole library from its new location. An empty folder now
> triggers a warning. `Ran it`

Six weeks tells the reader which photos were at risk. The amount of work
says little about whether they are safe now.

## Make each headline carry its finding

| Before | After |
|---|---|
| Return slot: the missing step | A book left at night still counts against its reader |
| Fast check-in, zero effort | Most evening returns would clear without staff |
| It's not the desk, it's the tags | Worn tags leave one return in ten waiting for staff |
| Key risks | Staff would see damage only after the account clears |

Someone who hears the second version in a corridor knows what you found.
The first version means nothing without its slide. State the finding in one
plain sentence. Avoid a label, a slogan, a count, or a contrast with
something nobody said.

## Say where your knowledge stops

Before:

> The new scanner is dramatically faster and should be rock solid.

After:

> The scanner checked a book in within the hour on every evening of the
> trial. I have not tried it with a full slot, so I do not know whether a
> busy weekend takes longer.

Name the check behind a claim and its boundary. A reader trusts the second
version more because it says where it stops.

## Let the picture and the words do different jobs

Before, beside a diagram of the same steps:

> A reader leaves a book in the slot. The slot holds it overnight. Staff
> then check it in at nine, and finally the account clears.

After, beside the same diagram:

> Someone who has reached the loan limit cannot borrow anything else that
> evening, even though the book is back.

The first version is the diagram again in words. The second leaves the steps
to the drawing and tells the reader what they add up to.

## Group changes by what the reader does

A report on many changes at once often arrives as a list. Ask what the
reader has to do about each one. A change that needs action comes first,
with the action. A risk to watch gets its own slide, naming who it affects.
Several fixes that need nothing from the reader can share one finding.
Leave out a change that alters nothing they decide.

## What to leave out

- Teasers, set-ups and a question you answer yourself.
- A contrast nobody raised, such as “X, not Y” or “not just X but Y”.
- Words only the project uses, with no explanation at first use.
- Text that repeats the picture beside it.
- Fragments in a row, and a list of three for the sound of it.
- Hype and stock words such as “seamless”, “leverage” and “robust”.
- Tallies of findings, files, tests, commits or rounds of review.
- A summary of the report itself.

The checker reports these wording heuristics and the word limits as notes.
Weigh the wording against the reader and the caller's house style. Use
`--strict-copy` when the caller wants both to block delivery.

The plain-language guidance draws on descriptive headings and ordering by
reader need, and on naming the actor and choosing familiar words.
[GOV.UK writing guidance](https://guidance.publishing.service.gov.uk/writing-to-gov-uk-standards/writing-guidelines/)
· [Digital.gov writing guide](https://digital.gov/guides/plain-language/writing)
