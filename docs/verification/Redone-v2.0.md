# Redone v2.0 verification

Tests used the original registered Win16 v1.1A archive and test saves. "Emulated" means the games' own code ran in a CPU emulator. "In Windows 3.1" means the real game ran under DOSBox.

## Installer

- All 7 installer tests pass: a new install, another choice, audio off, and an update of an older install, with saves and audio settings kept
- The finished Setup installs, changes its choice and changes back to the same files; the portable ZIP gives the same files as Setup
- Every possible mix was made once, 16,384 games, without a problem. After later code changes, samples were made again: 800, and 300 after the very last one
- 16 random mixes made by the installer match the ones made with the assembler, byte for byte
- An update from v1.3 All-in-One works
- 40 random mixes were started in Windows 3.1

## Mods

- 32 of 32 emulated test runs pass: treasures, classes, quests, bows, item signs, WASD, Darkness and Time & Weather, each on four games covering both parts
- Items: 311 kinds in many versions, about 17,500 saves and reloads. No item was lost or changed. Containers save one spare byte differently, and the original game does the same
- Carry-over from Part I to Part II: class, skills, points, spells, gear and quests arrive. A Part I winner with the mods' items was saved, loaded in Part II, saved and loaded again; only the place where the hero stands differs
- Floors: in two views without Darkness, one in each part, all 83 plain floor squares match the original pixel for pixel

## Played in Windows 3.1

- Ten sessions of random keys, about two to three minutes each, without a crash or an error message; one of them never loaded its save and was run again
- Learning a skill, taking a quest in Part II, the Quest Log, the overview map, stairs, saving and loading
- Buying a bow, arrows, torches and a spell book in the shops of Part II. For the arrows and torches, the price paid and the goods were also checked in the save
- Loading a bow from a bundle: 19 arrows moved, 1 was left. Learning a spell from a book in the Activate menu
- Killing Utgardhalok, prepared to have 5 health left; his Mantle of Utgard dropped and went into the pack. His room was lit
- The overview map of a whole fortress floor, next to the same map in the original
- Fighting Thrym and Thiassa from full health to their death. Rungnir also started at full health, but a dragon's breath gave the last blow. The test hero had 5,000 HP, so this shows that the fights work, not how hard they are
- Rungnir's Mace, the Crown of Thrym and the Boots of Thiassa dropped and went into the pack. All boss rooms were lit, Surtur's too
- The ending of Part II: Surtur, lowered to 6 health, was killed; the Helm of Storms was picked up; the Jarl and the shade of the king gave their speeches; the hero was entered as a Total Winner. The way between these places was shortened with a test game
- The village shops of Part I: buying in the armor, weapon, outfitter and magic shops, selling a bow and a potion, and being refused without enough money. The temple, the sage, the bank and the junk store open
- A Mage who had won Part I, brought into Part II with the released build
- Class pictures: all six choices and both genders in the new hero window, on the map, after saving and loading, and in Part II. Emulated, all 11 places that show the hero pick the right picture for every class and gender
- Torches: one burned out and the next was lit, the warning before that, and the larger light after The Miner's Lamp
- Time & Weather: dawn and night in Bjarnarhaven and in Part II, night in the burned hamlet
- 16-color and true-color screens, in towns and in the dungeon

Three flaws were found this way and fixed: on 16-color screens the grass got brighter at night; with Darkness the rock past the edge of a revealed map stayed bright; shops that sell weapons did not buy bows, arrows and torches. The new shop rule was also checked for every shop on eight emulated games. The boss fights, the 40 random starts and the random-key sessions were played before the last class tuning and the class pictures

## Balance

A simulation played 5,000 different heroes: 250 for each of five classes under four sets of rules. Each hero had another level (one up or down), weapon, enchantment, armor, attributes and order of skills; one in three learned skills in random order from any tree. They fought random groups of one to three monsters on 11 floors of both parts, then five much deeper monsters at once, then the six bosses with two guards and four potions. No hero had more health than normal.

The rules for hits, damage and levels are the games' own. Gear by floor, experience by floor, group sizes and the damage of breath and touch attacks are estimates, so the numbers only compare setups.

Fights won in a row without resting, compared with a fighter in the original game. In brackets: the unlucky tenth and the lucky tenth of the heroes.

| Class | Original rules | Classes alone | v2.0, everything on |
| --- | --- | --- | --- |
| Warrior | 1.0 (0.5 to 1.5) | 2.4 (1.2 to 3.6) | 3.3 (1.9 to 4.8) |
| Rogue | 0.4 (0.2 to 0.6) | 1.8 (0.9 to 2.9) | 2.8 (1.5 to 4.3) |
| Ranger | 0.4 (0.2 to 0.6) | 1.6 (1.0 to 2.3) | 2.5 (1.5 to 3.6) |
| Mage | 0.3 (0.2 to 0.4) | 2.3 (1.1 to 3.4) | 2.5 (1.3 to 3.5) |
| Priest | 0.5 (0.2 to 0.8) | 1.5 (0.7 to 2.3) | 2.8 (1.4 to 4.2) |

Before the last tuning, with everything on, the Warrior was at about 3.8 to 4.1 and the Mage at 1.2. With everything on, every class wins 98 to 100% of the simulated boss fights. The game is easier than the original.

## Not tested

- A full playthrough of either part, or any longer play by hand
- A boss fight in the real game with a hero of normal health; only the simulation did that
- Surtur from full health to his death
- Wine and other Win16 setups besides Windows 3.1 under DOSBox

## Checksums (SHA-256)

These are the published files.

| File | SHA-256 |
| --- | --- |
| `castle-of-the-winds-redone-v2.0-portable.zip` | `f21323599cd29808f64f0f8da256218c428622b56f62664e255a6949ec7bf604` |
| `castle-of-the-winds-redone-v2.0-windows-setup.exe` | `877c05a99dcceb70b05a03f938d24c8216024cffb4cfda9cc38ed56cc2affbd3` |
