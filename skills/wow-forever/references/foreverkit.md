# ForeverKit 0.1 and 0.2

ForeverKit is a separate prototype that runs in WoW. Confirm the installed version before suggesting its commands. The original spell and layout commands work in both versions. Charcoal requires 0.2. This skill runs outside the game. Either can be installed independently. No network service or polling process connects them.

## Preview a Charcoal layout in 0.2

Charcoal is the optional appearance layer in ForeverKit 0.2. Warriors start with it on. Other characters can join with `/fkit ui on`. Check `/fkit ui` before suggesting changes. The character opt-in and shared Charcoal positions are separate from Blizzard Edit Mode layout selection and from spell protection.

Ask which part of the fight should stay clear and which information must be visible. Consider chat, the minimap, players with long names and the largest raid. Close Blizzard Edit Mode first. Use `/fkit edit` outside combat to preview the party and raid anchor, player, target and focus. The **Bars & map** view moves visible bars and the minimap. Blizzard Edit Mode still controls the raid grid, scale, aura options and which bars are visible. Changing the sample size only changes the preview.

To propose positions from a description or the addon's separate local preview, use a plain chat command such as `/fkit edit c1-20-20-840-340-335-660-335`. Explain the proposed placement before offering the command. The first number is the sample raid size (10, 20 or 40). The remaining integers are three x/y pairs in thousandths of the UI width and height, measured right and up from the bottom left. Each coordinate must be between 0 and 1000. In order, the pairs place the top left of the raid and party frames, the player frame center and the target frame center. The example puts the group near the left edge and separates the unit frames below center. Allow for frame extents and confirm the result at the player's actual UI scale.

Save or cancel an existing Charcoal draft first. Pasting the command opens a new draft. It leaves other positions intact. **Save** applies the positions across participating characters. After saving, use `/reload` to write the positions to disk. **Cancel** discards the draft. **Reset all** followed by **Save** restores defaults for all shared positions, including bars and the minimap. Preserve prior positions before replacing a custom layout. To stop using the appearance on just this character, use `/fkit ui off` and then `/reload`. This leaves spell saves intact. The FK1 report cannot show the layout or tell you which appearance is active.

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
