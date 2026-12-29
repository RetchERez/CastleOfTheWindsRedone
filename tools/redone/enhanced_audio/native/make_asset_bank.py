"""Write the Win16 music and effect indexes from the release manifest."""

import json
from pathlib import Path
import sys


def main():
    manifest_file = Path(__file__).resolve().parents[1] / "manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    stage = Path(sys.argv[1])
    headers = ["enum { TRACK_NONE,"]
    loops = ["0"]
    starts = ["0"]
    for track, info in manifest["music"].items():
        headers.append(f"    TRACK_{track.upper()},")
        loops.append(str(int(info["loop"])))
        starts.append(f"{2 * info.get('loop_start', 0)}UL")
    headers += ["    TRACK_COUNT", "};",
                "static const BYTE loop_track[] = {" + ", ".join(loops) + "};",
                "/* Where a song goes on when it reaches its end, in bytes. */",
                "static const DWORD loop_start[] = {" + ", ".join(starts) + "};"]

    headers.append("enum { CUE_NONE,")
    variants = [(0, 0)]
    index = 1
    for cue, files in manifest["sfx"].items():
        if not files:
            raise ValueError(f"No sound variants for {cue}")
        headers.append(f"    CUE_{cue.upper()},")
        variants.append((index, len(files)))
        index += len(files)
    headers += ["    CUE_COUNT", "};", "static const struct Variants variants[] = {"]
    headers.extend(f"    {{{first}, {count}}}," for first, count in variants)
    headers.append("};")
    (stage / "audio_bank.h").write_text("\n".join(headers) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
