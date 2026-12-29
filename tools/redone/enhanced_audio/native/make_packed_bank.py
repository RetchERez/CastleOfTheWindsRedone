"""Balance and pack the enhanced game audio for the Win16 mixer."""

import argparse
import json
from pathlib import Path
import struct
import wave

import numpy as np


RATE = 22050
MAGIC = b"COTWAUD1"
EXPECTED_TRACKS = 17
EXPECTED_EFFECTS = 104
QUIET_EFFECTS = {"step", "step_outdoor", "drip", "wind", "mine_air", "fortress_air", "castle_air", "outdoor_air"}
UI_EFFECTS = {"equip", "coin", "error", "pickup", "drop"}


def load_pcm(path):
    with wave.open(str(path), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, RATE):
            raise ValueError(f"{path.name} is not 22.05 kHz, mono, 16-bit PCM")
        samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2").astype(np.float64)
    if not len(samples) or not abs(samples).max():
        raise ValueError(f"{path.name} is empty or silent")
    return samples


def active_level(samples, milliseconds, percentile):
    width = min(len(samples), round(RATE * milliseconds / 1000))
    windows = samples[:len(samples) // width * width].reshape(-1, width)
    rms = np.sqrt(np.mean(windows * windows, axis=1))
    audible = rms[rms >= rms.max() / 10]
    return 20 * np.log10(np.percentile(audible, percentile) / 32768)


def balance(samples, *, duration, percentile, target, limit):
    before = active_level(samples, duration, percentile)
    current_peak = 20 * np.log10(abs(samples).max() / 32768)
    gain = min(target - before, limit - current_peak, 8)
    result = samples * 10 ** (gain / 20)
    return result.round().astype("<i2").tobytes(), before, before + gain


def pack(music, effects, manifest, destination, mastered=False):
    tracks = list(manifest["music"])
    cues = [name for name, variants in manifest["sfx"].items() for _ in variants]
    if len(tracks) != EXPECTED_TRACKS or len(cues) != EXPECTED_EFFECTS:
        raise ValueError("The music and effect inventory changed")
    entries = []
    report = {}
    for number, name in enumerate(tracks, 1):
        filename = f"T{number:02}.WAV"
        source = load_pcm(music / filename)
        if mastered or name in {"title", "hamlet", "crossroads"}:
            # Retain the approved title and town balance.
            level = active_level(source, 400, 70)
            pcm, before, after = source.astype("<i2").tobytes(), level, level
        else:
            target = -28 if name.startswith("optional_") else -24
            pcm, before, after = balance(source, duration=400, percentile=70, target=target, limit=-6)
        entries.append(pcm)
        report[filename] = (name, before, after)
    for number, name in enumerate(cues, 1):
        filename = f"W{number:02}.WAV"
        source = load_pcm(effects / filename)
        target = -32 if name in QUIET_EFFECTS else -24 if name in UI_EFFECTS else -22
        if mastered:
            before = after = active_level(source, 50, 85)
            pcm = source.astype("<i2").tobytes()
        else:
            pcm, before, after = balance(source, duration=50, percentile=85, target=target, limit=-8)
        entries.append(pcm)
        report[filename] = (name, before, after)

    offset = len(MAGIC) + 8 * len(entries)
    table = bytearray(MAGIC)
    for payload in entries:
        table.extend(struct.pack("<II", offset, len(payload)))
        offset += len(payload)
    if offset > 0x7fffffff:
        raise ValueError("The bank exceeds the Win16 file size limit")
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = destination.with_suffix(".tmp")
    with pending.open("wb") as output:
        output.write(table)
        output.writelines(entries)
    pending.replace(destination)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("music", "effects", "manifest", "destination"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--level-report", type=Path)
    parser.add_argument("--mastered", action="store_true", help="the recordings are finished: keep their levels")
    args = parser.parse_args()
    report = pack(args.music, args.effects, json.loads(args.manifest.read_text()), args.destination, args.mastered)
    if args.level_report:
        args.level_report.write_text("file,cue,input_active_dbfs,output_active_dbfs\n" + "".join(
            f"{filename},{name},{before:.2f},{after:.2f}\n"
            for filename, (name, before, after) in report.items()
        ), encoding="ascii")
    print(f"Packed {EXPECTED_TRACKS} music cues and {EXPECTED_EFFECTS} effects into {args.destination}")


if __name__ == "__main__":
    main()
