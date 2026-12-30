# Redone v2.2 test record

v2.2 changes pictures and how the ground past the edge of an outdoor map is drawn, all of it in Graphics Overhaul; Time & Weather gives that ground the light of the hour. The rules, items, enemies and saves are those of v2.1, so the [v2.0](Redone-v2.0.md) and [v2.1](Redone-v2.1.md) records still hold for everything else.

## Pictures

- Every new picture replaces an original of the same size in place; a test makes sure nothing else in the game file changes
- The new pictures were seen in Part II, side by side in a test hall made for this; doors, stairs and pillars were also seen where they belong, in dungeons of both parts
- The mountains, the village edge and the trails were seen in Part I, by day, in the evening and at night, and while Time & Weather was switched off and on

## Options on and off

- Every mix with Graphics Overhaul or Time & Weather was built for both parts, 12,288 games, and the layout of each file was checked. The other mixes are the same as in v2.1
- 17 mixes were played in Windows 3.1 under DOSBox, in both parts: everything on, Graphics Overhaul alone, Time & Weather alone, and everything except one option. Each game loaded a hero, walked, opened the pack and saved
- 40 games made with and without NASM were the same, byte for byte

## Setup

- 32 of 32 mod tests, 9 of 9 installer tests and 3 of 3 picture tests, with a new check that the ground past the edge gets the right light in every hour and weather
- The finished Setup and the portable ZIP make the same files
- A v2.1 folder updates in place: only the two games change, and saves stay as they were

## Not tested

- Every new picture in its own place in the dungeons; the rarer ones were only seen in the test hall
- A full playthrough, Wine, and other Win16 setups besides Windows 3.1 under DOSBox

## Checksums (SHA-256)

| File | SHA-256 |
| --- | --- |
| `castle-of-the-winds-redone-v2.2-portable.zip` | `d92288cccd685954bba7d78d2680e8646b3709322a5c5611c3f288b2cd3c25ea` |
| `castle-of-the-winds-redone-v2.2-windows-setup.exe` | `017e6099fa62b1a48f0c2fb7304b2848a94107f9e075bd92553939724e115436` |
