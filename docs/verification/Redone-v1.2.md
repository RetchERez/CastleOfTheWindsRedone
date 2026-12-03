# Redone v1.2 verification

The audio revision keeps the supported game executable patches and updates the
Win16 audio DLL and data. The test inputs were the original registered Win16
v1.1A archive, installed Redone builds, and disposable saves in isolated
Windows 3.1 guests.

## Audio bank

The bank contains 17 music slots and 89 effects in 22.05 kHz mono PCM. Hamlet
and Crossroads share the same recording. The title uses the plucked-string
loop. All 106 entries passed the file and offset checks. The frozen Windows
setups and portable archive contain the same integrated bank.

The music and effects were balanced together before packing. The town level
matches the approved mix. Short action effects retain headroom when played
with music, while footsteps and ambience use lower levels.

## Gameplay

- Recorded the plucked-string title in both chapters and captured full repeats of the title and town loops
- Recorded native town music from Hamlet and Crossroads
- Started both chapters through the original Collection launcher on a private Windows desktop
- Verified silence during the original startup notice, playback on the Redone title screen, and silence in the Load Saved Game dialog before town music began
- Checked the Character Creation screen and the main window after canceling a dialog. Neither continued the title music
- Saved and reloaded in both chapters using the final bank
- Verified distinct selections for the four Giant Kings, Hrungnir, and Surtur in checkpoint fights. Boss music started on engagement and changed after defeat
- Verified the ending track started from the ending event in both chapters
- Verified ambient dungeon exploration and one uninterrupted optional dungeon track across stairs in each chapter
- Captured a shop purchase and its coin sound over town music, along with equipment and stair cues in representative gameplay
- Verified the story and death playback paths played their last samples once with short test audio
- Verified the fallback paths using a corrupt bank and a guest without a Wave device

## Packages and rollback

Windows Setup and the portable package use the registered v1.1A inputs.
Theme checks cover Classic, Warm Stone, and Dark Slate in both chapters.
Install and theme changes preserve saves and audio settings. Standalone
uninstall restores the supported executable bytes and removes the managed
audio files.

Use the release checksum file to verify the downloads. The portable README
lists supported executable CRC32 checksums.
