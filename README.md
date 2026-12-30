# Castle of the Winds I & II: Redone

Fourteen options for both adventures of the original Win16 *Castle of the Winds* v1.1A, by **RetchERezzed**. One Setup installs any mix of them, with a picture and a short text for each.

[Download Redone v2.4](https://github.com/RetchERez/CastleOfTheWindsRedone/releases/tag/redone-v2.4)

![The original and the new pictures](screenshots/v2.3/before-and-after.png)

## Options

Everything except Darkness is on unless you change it.

### Loot and items

| Option | What it changes |
| --- | --- |
| **Diablo Loot** | Enemies and shops can have Enchanted (blue), Rare (yellow) and Legendary (orange) gear with random bonuses. Cursed gear shows what it is once you put it on |
| **Monster Drops** | Enemies drop things that suit them. Fifteen named treasures: ten lie in the dungeons and five belong to bosses |
| **More Equipment** | 16 weapons and 12 other pieces in each part, from sickles and bucklers to great axes and potion belts |
| **Bows** | Short, long and elven bows. A bow stays in your pack and holds its own arrows; press T to shoot. Bundles of arrows refill it |

### Hero and magic

| Option | What it changes |
| --- | --- |
| **Classes and Skills** | Warrior, Rogue, Ranger, Mage, Priest, or an Adventurer who sets their own attributes. 25 skills, open to every class. Needs Bows |
| **More Spells** | Thunderclap, Drain Life, Haste, Restoration, Teleport Away, Slumber and Magic Map |
| **Rebalanced** | Overpriced spells cost less mana, small attribute gains count, a new level restores drained attributes, and Part II shops keep up with your level. Enemies are not harder |

### World

| Option | What it changes |
| --- | --- |
| **More Monsters** | 25 new enemies in Part I and 40 in Part II |
| **Side Quests** | 9 quests in Part I and 10 in Part II, all from new people. Needs Classes and Skills |
| **Time & Weather** | Day and night outside, lit windows, chimney smoke, and now and then light rain or snow that falls by itself. Nothing changes indoors or below ground |
| **Darkness** | You need a torch in the dungeons. Torches burn out, stack and are sold in shops. Off unless you choose it, and you can switch it on or off in the File menu |

### Look, sound and controls

| Option | What it changes |
| --- | --- |
| **Graphics Overhaul** | Brick walls in castles, dark rock in caves, mountains outside, new doors, furniture and traps, and better outdoor textures, buildings, monsters and icons. Unexplored places are black. The dungeon floors are the original ones |
| **Enhanced Audio** | A full score with boss themes, sound effects and ambience, each with its own volume |
| **WASD Controls** | Walk with W, A, S and D. The arrow keys and number pad still work |

![Rain and snow by day and by night](screenshots/v2.4/weather.gif)

There are three window themes: Classic, Warm Stone and Dark Slate. More pictures: [screenshots](screenshots/v2.3)

## Install

1. Get the original registered Win16 v1.1A archive, `castl11a.zip`. It holds both games and their Help files. [Original game archive at Boxedwine](https://www.boxedwine.org/app/castleofthewindows/)
2. Run the Windows Setup on 64-bit Windows and click **Original ZIP…** to choose `castl11a.zip`
3. Choose your options, theme and folder, then click **Install**
4. Start `CASTLE1.EXE` for *A Question of Vengeance* or `CASTLE2.EXE` for *Lifthransir's Bane* in Windows 3.1 or another Win16 setup

These are 16-bit games, so 64-bit Windows cannot start them by itself. Setup installs the games but no Windows 3.1.

### Change your options later

Run Setup again and choose the installed folder. Saves and audio settings stay.

A hero who already has gear, spells or skills from an option loses them when you turn that option off, or sees them as "Unknown". The game still runs and saves, and Setup warns you first. Copy your saves before you try it.

### Update from v1.x All-in-One

Choose the old folder in Setup, then `castl11a.zip`. Setup keeps a copy of the old game files in `Redone Setup` and leaves your saves in place.

A hero from an older version becomes an Adventurer and gets the skill and attribute points they would have earned by now. Copy your saves before you update. A save from v2.0 is not meant to go back to an older version.

### Without the Windows Setup

The portable ZIP needs Python 3.

```sh
python apply_redone.py castl11a.zip Redone
python apply_redone.py castl11a.zip Redone --add darkness --theme dark
python apply_redone.py castl11a.zip Redone --only bows classes
python apply_redone.py Redone Redone --leave-out wasd
```

## Keys

| Action | Normal | With WASD Controls |
| --- | --- | --- |
| Skills and attributes | A | K |
| Quest Log | Q | J |
| Shoot a bow | T | T |
| Light or put out a torch | E | E |
| Search | S | H |
| Disarm | D | L |

## Classes and skills

| Class | Strength | Intelligence | Constitution | Dexterity | First skill |
| --- | --- | --- | --- | --- | --- |
| Warrior | 64 | 40 | 66 | 60 | Weapon Training |
| Rogue | 64 | 38 | 62 | 66 | Quick Feet |
| Ranger | 60 | 40 | 60 | 70 | Marksman |
| Mage | 36 | 72 | 56 | 66 | Deep Mind |
| Priest | 50 | 66 | 64 | 50 | Healer |

Every class has its own picture for a man and a woman. The Warrior keeps the original ones, and a custom icon still works.

An Adventurer starts at 45 in everything with 50 points to hand out and 3 skill points.

Every new level gives one skill point and two attribute points. No gear, spell or skill is locked to a class. Every skill has three steps, and you can put a point into any of them at any time.

Side quests also pay in skill and attribute points. New people appear in the towns as you get deeper, and a message tells you when somebody new needs help.

Your hero, class, skills, gear and quest results carry over from Part I to Part II.

## Enhanced Audio settings

Edit `AUDIOMOD\AUDIO.INI` beside each game to set Music, Effects and Ambience from 0 to 100. Dungeon music and footsteps are off unless you turn them on. `Enabled=0` brings back the original sound. [Music and sound credits](tools/redone/enhanced_audio/licenses/Audio%20Credits.txt)

## Good to know

- v2.x was tested with scripts and short sessions in Windows 3.1. Nobody has played it from start to finish yet
- With everything on, the game is easier than the original, because heroes grow stronger and monsters do not
- What was tested, and what was not: [v2.4](docs/verification/Redone-v2.4.md), [v2.3](docs/verification/Redone-v2.3.md), [v2.2](docs/verification/Redone-v2.2.md), [v2.1](docs/verification/Redone-v2.1.md), [v2.0](docs/verification/Redone-v2.0.md)
- [How to build it](docs/Building.md)
- The separate v1.3 mods remain on the [v1.3 release page](https://github.com/RetchERez/CastleOfTheWindsRedone/releases/tag/redone-v1.3)
- Older test records: [v1.3](docs/verification/Redone-v1.3.md), [v1.2](docs/verification/Redone-v1.2.md), [v1.1](docs/verification/Redone-v1.1.md), [v1.0](docs/verification/Redone-v1.0.md)

---

Unofficial fan project. Ownership, reuse and warranty: [legal notice](LEGAL.md)
