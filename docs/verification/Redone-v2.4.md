# Redone v2.4 test record

v2.4 changes how rain and snow are drawn, and how the hero is drawn outside in the weather or after dark. The [v2.3](Redone-v2.3.md) record holds for what did not change.

## Tests on the new code

- Falling rain and snow: after every movement each pixel of the map was compared with what belongs there, in 4 test games; 0 wrong pixels
- 32 of 32 test runs for the mods that share the game code
- Mixes of options built the way Setup builds them: 40 compared with a build from source and 300 more, 0 problems
- 12 of 12 installer and picture tests
- Setup program: installs, changes options and goes back to the same files; the portable copy gives the same result
- Update of an installed v2.3: only the two games and the record of your choices change

## In the real games, Windows 3.1 under DOSBox

- 8 games (4 mixes of options, both parts) loaded a hero, walked, opened a window and saved; 6 of those saves were opened and saved again in the game with everything on
- Rain in both parts, and snow in Part I, were recorded and looked through frame by frame; rain and snow at night in Part I
- On a quiet PC neither rain nor snow stopped once in 8 seconds
- Turning Time & Weather off stops the rain at once, and on brings it back; nothing falls in the mine; both games quit cleanly while it rains

## Known

- On a PC that is very busy the emulator can wait for a moment, and the rain waits with it
- In 3 recorded frames the hero was seen on two squares at once; the emulator's picture had been caught halfway through a refresh

## Not tested

- Nobody has played v2.4 from start to finish by hand
- Screens with sixteen colors or with true color were tested with the game code only, not by eye

## Checksums (SHA-256)

| File | SHA-256 |
| --- | --- |
| `castle-of-the-winds-redone-v2.4-portable.zip` | `b3acc3d13726595fbda11c211fedc7c283add5506afa042f73925e84e1064cdd` |
| `castle-of-the-winds-redone-v2.4-windows-setup.exe` | `ec3667b1192a555ce6d3753fe20bf0e3c49e81768498edc009adf70a3bdf622f` |
