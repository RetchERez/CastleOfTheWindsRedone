# Build Castle of the Winds Redone

## Build v2.1

v2.1 has one Setup for every mix of options. It holds 192 prepared games (the older mods, themes and Enhanced Audio) as differences from the originals, and adds the new mods on the player's PC without NASM.

You need Python 3.10 or later, Capstone, Pillow, NASM, the original `castl11a.zip`, the v1.3 release ZIP files, and a build of the Enhanced Audio DLLs. Setup itself is built on 64-bit Windows with PyInstaller.

```sh
cd tools/redone
python make_bases.py castl11a.zip v1.3-zips bases --nasm nasm
python make_library.py learn bases library.json --nasm nasm
python make_library.py check bases library.json --nasm nasm --seed 1 --count 60
python make_library.py cover bases library.json --seed -1
python package_setup.py castl11a.zip bases library.json audio-build audio-settings pictures package
python build_setup.py package output
```

- `learn` assembles the new mods and stores their code; run it again after any change to an `.asm` or `.inc` file. `check` and `cover` refuse a library that is out of date
- `check` compares games made with and without NASM, byte for byte
- `cover --seed -1` makes every possible mix once and takes long; `--seed 2 --count 800` is a quick sample
- `audio-build` holds `COTAUD1.DLL` and `COTAUD2.DLL`, with `REDONE.AUD` in the folder above it; `audio-settings` holds `AUDIO.INI` and `WAVONLY.ON`; and `pictures` holds one PNG for every option and theme (see `screenshots/v2.0`)

The names and texts of the options are in `options.py`, the order of the mods in `compose.py`, the quests in `quest_table.py` and the treasures in `treasures.py`. `test_redone_install.py` tests the installer.

The sections below describe the older packages.

## Build the v1.0 packages

Building requires Python 3.10 or later, Capstone for Python, and NASM on your `PATH`. The installer in a release ZIP only needs Python.

Extract the clean 16-bit v1.1A archive into a local folder with all four files.

```text
CASTLE1.EXE
CASTLE1.HLP
CASTLE2.EXE
CASTLE2.HLP
```

From the repository root, run the following. Pick a new build destination.

```sh
python -m pip install capstone
python tools/redone/build_mods.py private-inputs dist
```

This creates the three installer folders under `dist`. Zip each folder's contents to make a patch distribution. The build checks the original executable hashes. The installer checks all four input files and writes a new output directory.

To include direct upgrades from the previous releases, pass both `--previous-loot` and `--previous-combined` with folders containing their two verified EXEs. Omit both arguments for a build from the original game and current standalone mods.

To run the relocation tests with your original files on Linux:

```sh
COTW_VANILLA=private-inputs python -m unittest discover -s tools/redone -v
```

In PowerShell, set `$env:COTW_VANILLA = 'private-inputs'` before running the same unittest command. Original binaries, runtime files, and saves stay outside version control.

## Build the Windows setup files

Use 64-bit Python for Windows with Tcl/Tk installed and build the three patch folders above first. Then run the following from the repository root.

```powershell
py -3 -m pip install pyinstaller==6.22.3
py -3 tools/redone/package_windows.py dist dist/windows
```

The resulting three EXEs bundle the setup runtime, the corresponding patch data, and runtime license notices. The original game files stay in your own source folder.

## Build More Monsters and the three-mod All-in-One

Put copies of both installed All-in-One v1.1 EXEs in `stable-all-in-one`. Keep the original EXEs and help files in `private-inputs`. Use the same Python, Capstone and NASM setup.

```sh
python tools/redone/more_monsters/build_packages.py private-inputs stable-all-in-one roster-dist
```

This builds the More Monsters and three-mod All-in-One packages. To support direct upgrades, use `--previous-monsters`, `--previous-preview`, `--diabloloot`, or `--black-background` with the folders containing the respective installed EXEs. On 64-bit Windows, pass `roster-dist` to `package_windows.py` to build their self-contained installers.

The sprite sources are in `tools/redone/more_monsters/art`. To regenerate the checked-in DIB and PNG assets, install Pillow and run `draw_more_monsters.py`, `draw_creatures.py`, and `draw_humanoids.py` in that directory.

## Build All-in-One v1.3

v1.3 is the published v1.2 package plus the container fix in `tools/redone/container_fix.py`. It needs Python and the original archive. NASM is not used.

```sh
python tools/redone/build_container_fix_release.py castle-of-the-winds-redone-all-in-one-full-v1.2-portable.zip private-inputs/castl11a.zip dist/v13
```

This writes the patch folder to `dist/v13/patches` and the portable ZIP to `dist/v13/assets`. On 64-bit Windows, pass `dist/v13/patches` to `package_windows.py` with `--edition all-in-one-full` to build Windows Setup.

## Build the standalone v1.3 packages

The standalone v1.3 packages are the published v1.1 packages with the same container fix on every game they install. Put the published v1.1 standalone ZIP files in one folder. Pass the earlier release ZIP files with `--history`, so the builder can rebuild every game the packages accept as input, and the Enhanced Audio v1.2 Setup payload folder with `--audio`.

```sh
python tools/redone/build_standalone_fix_release.py published-v1.1 private-inputs/castl11a.zip dist/standalone --history earlier-releases --history castle-of-the-winds-redone-all-in-one-full-v1.2-portable.zip --audio NativeAudio
python tools/redone/package_audio_setup.py dist/standalone/audio/NativeAudio dist/standalone/assets
python tools/redone/package_windows.py dist/standalone/patches dist/standalone/assets --edition diablo-loot --edition more-monsters --edition more-equipment --edition graphics-overhaul --edition enhanced-interface
```

The first command writes the portable and BPS ZIP files and `Standalone Builds.json`, which maps each earlier game to its fixed game. The other two need 64-bit Windows and PyInstaller.
