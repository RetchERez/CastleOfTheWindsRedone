# Redone v2.3 test record

v2.3 changes the skills (no locks, three steps each, new numbers and three new names), the window for a new hero, one skill picture, and the stairs down. The [v2.2](Redone-v2.2.md) record holds for what did not change.

## Tests on the new code

- Skills: the changed effects were run from the game code of both parts with every step from 0 to 3; 0 failures in 4 test games
- Heroes from older versions: mastered skills stay mastered, better values are added once, and heroes from before Classes still get their points
- 32 of 32 test runs for the mods that share the game code
- Mixes of options built the way Setup builds them: 40 compared with a build from source and 300 more, 0 problems
- 12 of 12 installer and picture tests
- Setup program: installs, changes options and goes back to the same files; the portable copy gives the same result
- Update of an installed v2.1: only the two games and the record of your choices change
- Real games in Windows 3.1 under DOSBox: 8 games (4 mixes of options, both parts) loaded a hero, walked, opened windows and saved, and all 8 saves loaded and saved again
- Learning skills and making a new hero were done by script in the real game

## Balance, simulated

Simulated heroes of every class went through both parts with everything turned on. The first number is how many fights in a row they last without potions, compared with a warrior in the original game. Then come the shares of hard fights and of boss fights won, the bosses without a single potion.

| Class | Fights in a row | Hard fights | Bosses |
| --- | --- | --- | --- |
| Warrior | 3.1 | 78% | 100% |
| Rogue | 2.4 | 72% | 100% |
| Ranger | 2.3 | 49% | 98% |
| Mage | 1.9 | 77% | 100% |
| Priest | 2.9 | 80% | 100% |
| Original warrior | 1.0 | not compared | 97% |

- Most fighting skills, with all three steps, make a hero last about 10 to 30% longer in the classes that use them; Divine Grace adds less there and helps in hard fights
- Quick Feet, Sharp Senses, Treasure Hunter, Arrow Saver, Strong Back, Vigor and Meditation work outside the fights and are not in these numbers
- For Undead Slayer the simulation takes one enemy in four as undead
- Eleven different ways to spend the points were tried with every class, and no single one is far ahead of the others
- Skills that do not suit a hero, such as bow skills on a Mage, help little
- Heroes with Classes and Skills are stronger than heroes in the original game; pick a higher difficulty if you want more danger
- Rangers have the hardest time in tough fights at close range

## Not tested

- Nobody has played v2.3 from start to finish by hand
- The balance numbers come from a simulation, not from players

## Checksums (SHA-256)

| File | SHA-256 |
| --- | --- |
| `castle-of-the-winds-redone-v2.3-portable.zip` | `f796905011d12d5ea050d1a8e54a586005ecefc4a0ca0f715fa0c1ae8e975874` |
| `castle-of-the-winds-redone-v2.3-windows-setup.exe` | `cd6ab3a47f4447e8d379d290d1b1dca8229452aa1e7bd4f7c35d774be0eaa31c` |
