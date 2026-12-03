# Redone v1.2 verification

The test inputs were the original registered Win16 v1.1A archive, installed Redone v1.1 builds, and disposable copies of the collection layout. Gameplay checks used controlled checkpoints in isolated Windows 3.1 guests. The launcher checks used private Windows desktops.

## Theme switching

The frozen Windows Setup installed both chapters from the original ZIP. The test switched to Warm Stone, Dark Slate, Classic, and back to Warm Stone. Each chapter matched its expected executable hash, kept its saved games and audio settings, and retained the native DLL and bank. The portable installer passed its install and theme restoration checks.

The upgrade checks covered legacy `Classic.bin` backups and v1.1 installations with separately installed audio. The collection-layout checks covered the collection, its parent, and the guest game layout. The standard `PLAY GAME!.exe` and its configuration retained their original hashes.

| Theme | Part I via the collection launcher | Part II via the collection launcher |
| --- | --- | --- |
| Classic | Native title MIDI started | Native title MIDI started |
| Warm Stone | Native title MIDI started | Native title MIDI started |
| Dark Slate | Native title MIDI started | Native title MIDI started |

## Gameplay audio

- Recorded the opening tracks, ambience, spell effects, melee, and creature sounds in the Windows 3.1 guest
- Verified sound on real door opening and closing, stairs, a chest, purchases and sales, gear changes, floor item transfers, potion and scroll use, fountain drinking, level-up, injury, and defeat
- Verified audible music during both story sequences and a return to the prior location's audio when the story window closed
- Exercised all six boss engagements and defeats and both ending sequences. The boss tracks followed combat onset and defeat in the assisted encounters
- Verified ordinary dungeon exploration and optional dungeon music through a real stair transition in each chapter. The optional tune kept its playhead when the next floor used the same music

The available game routes informed the sound mappings. The handoff's arrow-ready and enchanting samples have no confirmed original gameplay trigger. The food selector is guarded by the game's consumption branch. The original random factory skips that item category, so no naturally attainable food use was verified.

The 26 live action and launcher scenarios passed on the final audio build. Acid, poison, and enemy projectile cues were checked against the native message paths and remain outside those live scenarios.

## Packages and rollback

The standalone Setup installed over the public v1.1 All-in-One output and over an installation built from the individual mod packages. Uninstall restored both exact executable byte streams. Eight original and themed executable pairs passed reversible patch checks.

The installer and theme tool tests and native patch tests passed. An independent All-in-One build reproduced 331 staged files byte for byte, including the portable ZIP. The Win16 DLLs rebuilt from this repository matched the staged DLLs.

The downloadable assets contain patches and authored audio. Refer to `SHA256SUMS.txt` on the release page for the exact downloads, and the portable README for supported executable CRC32 checksums.
