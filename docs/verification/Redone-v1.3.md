# Redone v1.3 verification

v1.3 changes the game executables of All-in-One and of every standalone mod to fix
[issue 1](https://github.com/RetchERez/CastleOfTheWindsRedone/issues/1): with a
spare belt in a pack, every save stopped with "Can't write to save file". The
audio DLLs, the audio bank and the Help files are the v1.2 files.

## Cause

The original game expects new memory to arrive cleared, including the spare
bytes at the end of a block. Windows 3.1 clears them. Wine's 16-bit heap
leaves them as they were. A belt is created with one slot and then resized, so
under Wine its last slot can hold leftover bytes that the game takes for an
item. The original save routine counts an item with an empty name as a write
error and checks that only for carried items, so saving worked while the belt
lay on the floor and stopped once it was picked up.

Both parts of this are in the original game. No Redone mod creates the bad
entry or changes the save routine.

## Changes

- Memory the game asks for is cleared to its full size, so new belts and grown packs start with empty slots
- The save routine accepts an item with an empty name
- Loading a save or a stored level drops a slot entry that is not an item, which repairs saves that already hold one

## Tests

The test inputs were the original registered Win16 v1.1A archive, the published
v1.2 package, the save attached to the issue and disposable saves.

- v1.2 with the reporter's save, Save then Get then Save: the last save fails with "Can't write to save file" in Windows 3.1 under DOSBox and in Boxedwine (Wine 1.7.55)
- v1.3 with the same save and steps: "Game Saved." in both, the written save holds the belt in the pack and the leftover entry is gone
- The game's own item factory on an emulated heap that behaves like Wine's: the original game and v1.2 make belts with leftover bytes in the last slot, v1.3 makes none, in both chapters
- Round trips through the game's own save and load routines in both chapters: a spare belt in a pack, a belt in a bag in a pack and a belt holding a potion in a pack give the same items before saving, after loading in v1.3 and after loading in v1.2
- Saves written by v1.2 load to the same inventory in v1.3, including one written by v1.2 in Windows 3.1 with a spare belt in the pack
- Part II loads and saves in Windows 3.1 with Dark Slate and in Boxedwine, with the same inventory before and after
- Portable package: new installs in all three themes, theme changes, and updates of a published v1.2 install from each theme to each theme, with saves and audio settings kept
- Windows Setup: a new install, theme changes and three v1.2 updates, with saves and audio settings kept
- The unit tests in `tools/redone/test_container_fix.py` pass on both clean executables

## Not tested

- Wine 11, the runtime in the report. It does not run on the build PC, so the Wine checks used Boxedwine's Wine 1.7.55
- A full playthrough of either chapter
- The freeze on picking up loot that the report mentions once. It did not happen here. A leftover entry like the one above could cause it, but that is not shown

## Standalone mods

Diablo Loot, More Monsters, More Equipment, Graphics Overhaul, Enhanced
Interface and Enhanced Audio v1.3 install the same games as their earlier
releases with the fix above. They were made from the published v1.1 packages
and the published Enhanced Audio v1.2 Setup, not rebuilt from source.

- Each package accepts the inputs it accepted before, the fixed folder of the previous mod, and its own earlier folder as an update
- The full stack with Enhanced Audio gives the same executables as All-in-One v1.3 in all three themes
- One game, Part II with Diablo Loot alone, had no room left for the changed code. Its icon and cursor directory resources are moved to the end of the file to make room

Tests of the standalone packages:

- Every game the packages install was rebuilt from published files, 94 executables across both chapters. On an emulated heap that behaves like Wine's, each earlier game makes belts with leftover slot bytes and each fixed game makes none
- Portable packages: each mod alone from the original archive gives its v1.1 game with the fix, and its v1.1 folder as the source gives the same game
- The five-mod stack gives the same games from v1.3 folders and from v1.1 folders at every step
- Enhanced Interface: three themes install and switch, and a v1.1 folder in any theme updates in place to any theme, with saves kept
- Enhanced Audio: install, remove and reinstall on the fixed stack in each theme, on the original games, on a v1.1 stack, and as an update of folders that have Enhanced Audio v1.2, with AUDIO.INI kept
- BPS packages: Apply gives the same game as the installer and Restore gives back the original
- Windows Setups: each of the five installs from the original archive and from a v1.1 folder, Enhanced Interface Setup updates a v1.1 Warm Stone folder in place, and Enhanced Audio Setup installs, updates a v1.2 audio folder and removes
- Windows 3.1 under DOSBox: Part II with Diablo Loot v1.3 starts a new game, shows its inventory icons, saves twice and loads the save. The original Part I with Enhanced Audio v1.3 starts a new game and saves twice
- Boxedwine (Wine 1.7.55): Part II with Diablo Loot v1.3 starts a new game, loads the save made in Windows 3.1 and saves
- The unit tests in `tools/redone/test_standalone_fix.py` and `tools/redone/test_ne_patch.py` pass

Not tested for the standalone mods:

- The other standalone combinations in a real runtime. They were checked in the emulator and by checksum only
- Two earlier input builds that could not be rebuilt from published files. Their steps join the published step with the fix step, and the same joining code is checked on every input that could be rebuilt
- Sound output. The audio files are the v1.2 files and were not listened to again

All-in-One v1.3 Setup does not take a fixed standalone folder as its source.
Start it from the original archive, or keep using the standalone setups.

Use the release checksum file to verify the downloads. The portable README
lists the executable CRC32 checksums.
