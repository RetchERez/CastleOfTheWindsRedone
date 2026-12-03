"""Stage DOS-compatible MIDI event streams and PCM for the Win16 DLL."""

import json
from pathlib import Path
import struct
import sys
import wave


development = Path(__file__).resolve().parents[1]
manifest = json.loads((development / "manifest.json").read_text())
stage = Path(sys.argv[1])
bank = stage / "AUDIOMOD"
bank.mkdir(parents=True, exist_ok=True)

header = ["enum { TRACK_NONE,"]
loops = ["0"]
for index, (name, info) in enumerate(manifest["music"].items(), 1):
    score = json.loads((development / "MUSIC" / f"{name}.json").read_text())
    events = score["events"]
    duration = round(score["duration"] * 1000)
    if not events or len(events) > 8000 or not 0 <= round(events[-1][0] * 1000) <= duration:
        raise ValueError(f"Invalid Win16 MIDI sequence for {name}")
    data = bytearray(struct.pack("<IH", duration, len(events)))
    previous = 0
    for elapsed, message in events:
        if elapsed < previous or not 0 <= message <= 0xffffff:
            raise ValueError(f"Invalid MIDI event in {name}")
        data.extend(struct.pack("<II", round(elapsed * 1000), message))
        previous = elapsed
    (bank / f"T{index:02}.SEQ").write_bytes(data)
    header.append(f"    TRACK_{name.upper()},")
    loops.append(str(int(info["loop"])))
header += ["    TRACK_COUNT", "};", "static const BYTE loop_track[] = {" + ", ".join(loops) + "};"]

header.append("enum { CUE_NONE,")
variants = [(0, 0)]
index = 1
for name, files in manifest["sfx"].items():
    if not files:
        raise ValueError(f"No WAV variants for {name}")
    header.append(f"    CUE_{name.upper()},")
    variants.append((index, len(files)))
    for filename in files:
        with wave.open(str(development / "SFX" / filename), "rb") as source:
            pcm = source.readframes(source.getnframes())
            if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, 22050):
                raise ValueError(f"Unsupported PCM format for {filename}")
        with wave.open(str(bank / f"W{index:02}.WAV"), "wb") as output:
            output.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
            output.writeframes(pcm)
        index += 1
header += ["    CUE_COUNT", "};", "static const struct Variants variants[] = {"]
header.extend(f"    {{{first}, {count}}}," for first, count in variants)
header.append("};")
(stage / "audio_bank.h").write_text("\n".join(header) + "\n", encoding="ascii")
