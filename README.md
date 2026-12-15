# Castle of the Winds I & II: Redone

Six mods for both adventures of the original Win16 *Castle of the Winds* v1.1A, by **RetchERezzed**.

Redone adds **REDONE** in gold and **BY RETCH** in bold white on one line below the original title logo.

[Download Redone v1.3](https://github.com/RetchERez/CastleOfTheWindsRedone/releases/tag/redone-v1.3), which has All-in-One and the standalone mods

| Package | What it changes |
| --- | --- |
| **All-in-One** | Installs the gameplay and graphics mods, Enhanced Interface themes, and Enhanced Audio |
| **Diablo Loot** | Adds randomized gear to enemy drops and shops, with blue Enchanted, yellow Rare, and orange Legendary marks. Cursed gear reveals its rarity when equipped |
| **More Monsters** | Adds 25 enemy types in Part I and 40 in Part II, with original 32 × 32 sprites and the existing spawn points |
| **More Equipment** | Adds 16 weapons and 12 other equipment types to each game, including the Buckler and Potion Belt |
| **Graphics Overhaul** | Gives unexplored dungeon areas a black background and updates walls, outdoor textures, town details, monster art, item icons, and toolbar icons. Town graphics include wooden signs and reddish-brown roofs. Keeps the original dungeon floors, road layouts, and cobblestone |
| **Enhanced Interface** | Adds Warm Stone and Dark Slate themes for both adventures. Classic restores the appearance of the selected build |
| **Enhanced Audio** | Adds an original offline score and effects in both adventures, with location and story music, six distinct boss themes, and independent music, effects, and ambience levels |

## Install

1. Get the original, working registered Win16 v1.1A archive (`castl11a.zip`). It contains both games and their Help files. [Original game archive at Boxedwine](https://www.boxedwine.org/app/castleofthewindows/)
2. On 64-bit Windows, open Windows Setup and click **Choose ZIP…** to select `castl11a.zip` as downloaded. If you already extracted the archive, click **Choose folder…** and select the folder containing both `CASTLE1.EXE` and `CASTLE2.EXE` and their matching `.HLP` files
3. Setup checks the selected files. Once it confirms both games, keep the proposed destination or choose a new one and click **Install**. Click **Open install folder** when Setup finishes
4. Run `CASTLE1.EXE` for *A Question of Vengeance* or `CASTLE2.EXE` for *Lifthransir's Bane* in a Win16 runtime

For a scripted install, extract a portable ZIP and run `python3 apply_redone.py castl11a.zip Castle-Redone`. For Graphics Overhaul or More Equipment on the original release, the BPS archives provide per-game apply and restore patches and executable checksums.

### Install the mods individually

1. Install **Diablo Loot** from the original ZIP or extracted game folder
2. Install **More Monsters** from the Diablo Loot output folder
3. Install **More Equipment** from the More Monsters output folder
4. Install **Graphics Overhaul** from the More Equipment output folder
5. Install **Enhanced Interface** from the Graphics Overhaul output folder and select your theme
6. Run **Enhanced Audio Setup** and select the folder containing both adventures

Choose a new destination at each step through Enhanced Interface. When selecting a previous install, choose the parent folder that contains both adventure folders. Copy saves into the corresponding adventure folders after installing.

The v1.3 standalone setups also accept a folder made by the earlier standalone setups. To update one mod, choose its folder as the source and a new destination. To update an Enhanced Interface folder, use **Change the theme in an existing installation**. To update Enhanced Audio, run **Install Enhanced Audio** on the folder again.

The standalone Enhanced Interface setup defaults to Warm Stone. All-in-One defaults to Classic. To switch themes, close both games and rerun Setup with **Change the theme in an existing installation** selected.

Select **Preview themes…** to compare Classic, Warm Stone, and Dark Slate before applying a theme. [View all three themes side by side](tools/redone/theme_previews/comparison.png)

Keep the `CASTLE1 Classic.bak` and `CASTLE2 Classic.bak` files beside the game executables. Setup uses these backups to switch themes and restore Classic. v1.1 Updated preserves the Redone title when it switches a supported older installation and replaces its legacy `.bin` backups with `.bak` files. It also recognizes both chapters in the Collection repack's `Win3.1` folder.

### Enhanced Audio

Play using the usual chapter executable or the Collection's existing shortcut. The score and 89 effects are integrated into the game audio bank. Outdoor travel, mines, the fortress, and the castle each have their own ambience.

Edit `AUDIOMOD\AUDIO.INI` beside the chapter executable to set Music, Effects, and Ambience from 0 to 100. Dungeon music and footsteps default to off. Set `Enabled=0` to return to the original game sound. See [the music and sound effect credits](tools/redone/enhanced_audio/licenses/Audio%20Credits.txt).

## In-game preview

![Labeled native screenshots for Redone v1.0](docs/verification/Redone-v1.0-Labeled-Portrait.png)

[View the individual 640 × 480 screenshots](docs/verification/screenshots), including the Redone title screens for both chapters and a screenshot for each mod.

## Verification

[v1.3 verification](docs/verification/Redone-v1.3.md) covers the save fix for belts carried in a pack, in All-in-One and in every standalone mod.

[v1.2 verification](docs/verification/Redone-v1.2.md) covers the native audio and theme checks.

[v1.1 installer verification](docs/verification/Redone-v1.1.md) covers source checks, installation, and binary comparisons with v1.0.

See the [updated v1.0 test coverage and checksums](docs/verification/Redone-v1.0-refresh.md), the [original v1.0 test record](docs/verification/Redone-v1.0.md), and the [development notes for the earlier modular packages](docs/Building.md).
