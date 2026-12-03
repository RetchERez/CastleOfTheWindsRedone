# Enhanced Audio source

Castle of the Winds I & II: Redone by **RetchERezzed**

Each Win16 executable loads its chapter's DLL beside the game. It plays the
offline score and effects through Windows wave audio. Play using the usual
game executable or Collection shortcut.

## Build

Use Python 3, NASM, and Open Watcom with Win16 target support. Set `WATCOM`
to the absolute Open Watcom installation path. The release contains the
integrated `REDONE.AUD` game bank.

```bash
bash tools/redone/enhanced_audio/native/build-win16-audio.sh /path/to/REDONE.AUD
```

The build writes both DLLs and their runtime data under `native/win16-built`.
The manifest specifies the order of 17 music slots and 89 effect slots and
which music tracks repeat. The two starting towns use the same recording.
`make_packed_bank.py` builds the game bank from locally prepared WAV inputs.

The patcher verifies the original registered Win16 v1.1A and supported Redone
executable hashes. Use `build_all_in_one_audio.py --help` for the All-in-One
composition inputs. Game executables and saves stay outside this source tree.

## Configuration

Each chapter reads `AUDIOMOD/AUDIO.INI` at startup. Set Music, Effects, and
Ambience independently from 0 to 100. DungeonMusic and Footsteps default to 0.
Set `Enabled=0` to restore the original game sound. If the required audio files
or the Windows wave device are unavailable, the game uses its original sound.

See [Audio Credits](licenses/Audio%20Credits.txt) for attribution.
