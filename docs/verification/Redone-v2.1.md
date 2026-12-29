# Redone v2.1 test record

v2.1 changes three things: a text number the game does not have now reads "Unknown", the area past the edge of a dungeon map is black, not light gray, with Darkness when Graphics Overhaul is off, and the portable version warns about a hero's things like Setup does. The [v2.0 record](Redone-v2.0.md) still holds for everything else, including the balance.

## The crash

A save can name things from an option that is no longer installed. The game's text lookup then read past its table and copied whatever was there over the stack. With everything on except More Spells, Part I crashed while loading a hero with four of its spells in the spell menu, every time. In v2.1 the same save opens, the spells read "Unknown", casting them costs mana and does nothing, and the game saves.

## Options on and off

There are 8,192 different mixes of the options.

- All of them were built for both parts, 16,384 games, and the layout of each file was checked
- The 4,096 games with Darkness and without Graphics Overhaul were built again after the change to the map edge, and those two of the mixes below played again
- 30 mixes were played in Windows 3.1 under DOSBox, in both parts: nothing on, everything on, each option alone with what it needs, and everything except one. Each game loaded a hero, walked, opened the pack and saved
- The saves of the single options were then opened, played and saved with everything on
- Heroes with treasures, torches and quest progress were opened, played and saved in both parts after taking out each option that adds things a hero can own
- One installed folder was switched through the same 30 mixes; the games were right each time and the saves stayed as they were
- The behavior tests of Bows, Classes, Side Quests, Darkness, Time & Weather and Monster Drops ran on the original games, on the four older mods and on eight partial mixes, besides the full game
- Every text number was read in 60 games: the ones that exist are the same as in v2.0 and all others are "Unknown"

One of the 32 runs with an option taken out did not save the first time, most likely because the test clicked Save too early during a fight; it saved when repeated with longer pauses.

## Setup

- 32 of 32 mod tests and 9 of 9 installer tests; two of them are new, for the lookup and for the warning
- The finished Setup and the portable ZIP make the same files
- A v2.0 folder updates in place: only the two games change

## Not tested

- Playing every mix in the real game; most were only built and checked as files
- The black map edge was seen in the Part I mine; Part II has the same change, but no test save stood at a map edge there
- A full playthrough, Wine, and other Win16 setups besides Windows 3.1 under DOSBox

## Checksums (SHA-256)

| File | SHA-256 |
| --- | --- |
| `castle-of-the-winds-redone-v2.1-portable.zip` | `ddbfc0d16dc41329d716454e5d3154f948edc1bbbe78c114d28ca27a42db1cc4` |
| `castle-of-the-winds-redone-v2.1-windows-setup.exe` | `9fca0a89d964049945601763dd8dcad56484cdfe6725d82e84a34794277231cc` |
