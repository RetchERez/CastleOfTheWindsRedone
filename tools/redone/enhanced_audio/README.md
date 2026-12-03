# Enhanced Audio source

Castle of the Winds I & II: Redone by **RetchERezzed**

Each supported Win16 executable loads its chapter's DLL from the game folder. The DLL plays MIDI and WAV audio through Windows multimedia services. Players start the game from the usual shortcut.

## Build

Use Python 3, NASM, Open Watcom with Win16 target support, and the repository's Python build dependencies. Set `WATCOM` to the absolute Open Watcom installation path, then run the following in a Linux shell or WSL.

```bash
bash tools/redone/enhanced_audio/native/build-win16-audio.sh
```

The build creates `COTAUD1.DLL`, `COTAUD2.DLL`, and the `AUDIOMOD` runtime bank in `native/win16-built`. The bank generator converts the attributed MIDI sources into timed sequencer streams and prepares DOS-compatible filenames for the PCM effects.

The patcher checks the registered v1.1A and supported Redone executable hashes before changing code. Use `build_all_in_one_audio.py --help` for the All-in-One composition inputs. Original game executables and test saves are kept outside this source tree.

## Configuration

Each chapter reads `AUDIOMOD/AUDIO.INI` at startup. Adjust Music, Effects, and Ambience independently from 0 to 100. DungeonMusic and Footsteps default to 0. `Enabled=0` restores the original game sound.

The audio module uses the built-in FM synth when MIDI device selection is automatic and a compatible synth is present. `MidiDevice=-1` uses the Windows MIDI mapper. If the native audio device is unavailable, the game keeps its original sound path.

See [Audio Credits](licenses/Audio%20Credits.txt) for the original music and effect authors and licenses.
