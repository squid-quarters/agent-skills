# ForeverKit 0.1

ForeverKit is a separate prototype that runs in WoW. Use its commands only when that version is installed. This skill runs outside the game. Either can be installed independently. No network service or polling process connects them.

## Try the reader without a game installation

From the installed skill folder, run the command below against the synthetic example.

```sh
python3 -B scripts/read_report.py fixtures/warrior.lua
```

The example represents a Secondary warrior. Slot 85 was empty when captured. The player had saved spell ID 222 there and the game reported it known. Slot 97 also held that spell, matching its own save. This does not prove the player moved the ability. Slot 61 held a macro. Leave it alone. The example IDs are illustrative and have no implied spell names.

## Reading the current setup

In the target talent group, use `/fkit report`, then `/reload` or log out normally. Use the per-character file, which sits under `_forever_/WTF/Account/<account>/<realm>/<character>/SavedVariables/ForeverKit.lua`. The account-level file has no character report. Read a supplied file with `python3 -B scripts/read_report.py "<file>"` from the skill directory. If locating a local file, select by the requested character and pass its path directly to the reader without printing personal directory names. For sharing, prefer the reader's JSON.

The reader accepts the literal character table emitted by the prototype. It rejects unsupported syntax, escaped strings, duplicate report fields and files over 64 KiB. For an invalid report, request a fresh capture or a sanitized account of the buttons. Never evaluate the file as Lua.

Each report describes the last explicit capture on that character. A new capture replaces it. Check the game build, class token and spec group (1 Primary, 2 Secondary). The report omits slots empty in both the approved and live views. An approved ID of zero means there is no saved spell there. Availability applies to the approved spell. A live spell ID identifies a button, which alone cannot prove that the character knows the spell. Macros are opaque, and bindings, roles, talent allocations, character names and layout details are absent. Use `/fkit roles` and `/fkit layout` in game for the missing context. Ask for fresh evidence when a report may be stale.

## Resolving a position

Each page holds 12 buttons. The first physical slots for bars 1 through 8 are 1, 61, 49, 25, 37, 145, 157 and 169. Main page 2 starts at 13. Warrior Battle, Defensive and Berserker pages start at 73, 85 and 97. Verify against [Forever's multibars](https://github.com/Gethe/wow-ui-source/blob/forever/Interface/AddOns/Blizzard_ActionBar/Shared/MultiActionBars.xml) and the [Forever planner's stance research](https://github.com/rubensayshi/wowforever-barplanner) on a new build. Avoid a paged main bar for a position that must stay visible through stance changes.

## In-game proposals

- `/fkit share` follows the selected account or preset Edit Mode layout on participating characters. Use `/fkit local` for a character exception, `/fkit follow` to rejoin and `/fkit unshare` to stop sharing. These commands leave the layout definitions intact.
- `/fkit protect` records this spec's current spell slots and enables repair of eligible empty positions after world entry and talent group changes unless paused. Use it only on good bars. Never replace a good save with a damaged observation. Automatic repair skips occupied slots, unavailable spells and spells newly seen at a different position. A deliberate deletion can look like a gap. Use `/fkit check` to diagnose, `/fkit repair` for eligible empty slots, and `/fkit pause` while changing bars. After intentional edits, `/fkit update` accepts the whole spec and `/fkit resume` re-enables repair. `/fkit revert` swaps saved versions without directly rewriting the visible bars.
- To label bar 2 button 1 across characters, use `/fkit role interrupt 61` on the character with the preferred binding. It records the position and its first Blizzard key if bound. Repeating it refreshes the shared reference. `/fkit roles` flags a mismatch if none of the configured keys match that reference. It cannot detect every addon override. To remove the label and reference key use `/fkit role interrupt off`.
- With a protected profile for the active group, preview an existing saved spell with `/fkit preview 85` or `/fkit preview interrupt`. For a new assignment use `/fkit preview interrupt <confirmed-spell-ID>`. Preview checks the active spec, target and spell. A single `/fkit apply` within 60 seconds changes that slot and its save. This copies a spell onto the button and leaves its other appearances in place. `/fkit cancel` discards the proposal. `/fkit undo` reverses the last applied edit on that spec if the button still matches. A new whole-spec save or revert discards that undo. Use actual IDs supported by evidence, never an example number as a live instruction.

The prototype leaves key bindings, items and macros alone. A conflicting macro or item needs a player decision. If a spell rank is unavailable, check the spellbook before proposing a replacement. Never treat an AI suggestion as an executed change.
