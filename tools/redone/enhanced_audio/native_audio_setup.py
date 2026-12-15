"""Install or remove the in-process Win16 Enhanced Audio module."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bps import apply_patch


def digest(data):
    return sha256(data).hexdigest()


def selected_games(root):
    results = {}
    for directory in (root, *root.glob("*"), *root.glob("*/*"), *root.glob("*/*/*")):
        if not directory.is_dir():
            continue
        for chapter in (1, 2):
            game = directory / f"CASTLE{chapter}.EXE"
            if game.is_file():
                if chapter in results:
                    raise ValueError(f"Multiple Part {chapter} installations found. Choose the game folder directly.")
                results[chapter] = game
    if not results:
        raise ValueError("Choose the extracted Castle of the Winds or Redone folder with CASTLE1.EXE or CASTLE2.EXE.")
    return results


def write_changes(root, changes):
    """Stage complete files before moving any of the requested paths."""
    before = {path: path.read_bytes() if path.is_file() else None for path in changes}
    changes = {path: data for path, data in changes.items() if data != before[path]}
    if not changes:
        return
    with TemporaryDirectory(prefix="redone-audio-", dir=root) as scratch:
        scratch = Path(scratch)
        written = []
        staged = {}
        originals = {}
        for index, (path, data) in enumerate(changes.items()):
            if data is not None:
                staged[path] = scratch / f"{index}.new"
                staged[path].write_bytes(data)
            if before[path] is not None:
                originals[path] = scratch / f"{index}.bak"
                originals[path].write_bytes(before[path])
        try:
            for path, data in changes.items():
                if data is None:
                    path.unlink()
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    staged[path].replace(path)
                written.append(path)
        except OSError:
            for path in reversed(written):
                if path in originals:
                    originals[path].replace(path)
                else:
                    path.unlink()
            raise


def install_audio(root, payload, remove=False):
    root = root.resolve()
    games = selected_games(root)
    records = json.loads((payload / "Checksums.json").read_text(encoding="utf-8"))
    shared = {file.name: file.read_bytes() for file in (payload / "AUDIOMOD").iterdir() if file.is_file()}
    changes = {}
    for chapter, game in games.items():
        data = game.read_bytes()
        checksum = digest(data)
        record = next((row for row in records if row["chapter"] == chapter and checksum in (
            row["original"]["sha256"], row["patched"]["sha256"],
            *(update["game"]["sha256"] for update in row.get("updates", ())))), None)
        if record is None:
            raise ValueError(f"Part {chapter} has an unsupported executable. Use the original v1.1A or a supported Redone installation.")
        dll = payload / f"COTAUD{chapter}.DLL"
        assets = {game.parent / dll.name: dll.read_bytes()}
        assets.update({game.parent / "AUDIOMOD" / name: item for name, item in shared.items()})
        if remove:
            for path, contents in assets.items():
                if path.name != "AUDIO.INI" and path.is_file() and path.read_bytes() == contents:
                    changes[path] = None
        else:
            for path, contents in assets.items():
                if path.is_file() and path.name == "AUDIO.INI":
                    continue
                changes[path] = contents

        # An earlier build first comes up to the current game with audio. When
        # removing, one that never had audio is left as it is.
        update = next((item for item in record.get("updates", ()) if item["game"]["sha256"] == checksum), None)
        if update is not None and remove and not update["audio"]:
            continue
        steps = []
        if update is not None:
            steps.append((update, "patched"))
        if remove:
            if update is not None or checksum == record["patched"]["sha256"]:
                steps.append((record["restore"], "original"))
        elif update is None and checksum != record["patched"]["sha256"]:
            steps.append((record["apply"], "patched"))
        result = data
        for entry, side in steps:
            delta = (payload / entry["filename"]).read_bytes()
            if digest(delta) != entry["sha256"]:
                raise ValueError(f"Part {chapter} patch data failed its checksum.")
            result = apply_patch(result, delta)
            if digest(result) != record[side]["sha256"]:
                raise ValueError(f"Part {chapter} output failed its checksum.")
        if steps:
            changes[game] = result
    write_changes(root, changes)
    return sorted(games)


def setup_window(payload):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    app = tk.Tk()
    app.title("Castle of the Winds Redone · Enhanced Audio Setup")
    app.resizable(False, False)
    panel = ttk.Frame(app, padding=18)
    panel.grid()
    ttk.Label(panel, text="Enhanced Audio", font=("Segoe UI", 14, "bold")).grid(sticky="w")
    ttk.Label(panel, text="Choose your extracted game or Redone folder. Close the games before continuing.",
              wraplength=390).grid(pady=(6, 14), sticky="w")

    def perform(remove=False):
        selected = filedialog.askdirectory(parent=app, title="Choose the Castle of the Winds game folder")
        if not selected:
            return
        try:
            chapters = install_audio(Path(selected), payload, remove)
        except (OSError, ValueError) as error:
            messagebox.showerror("Enhanced Audio Setup", str(error), parent=app)
            return
        part_names = " and ".join(f"Part {'I' if chapter == 1 else 'II'}" for chapter in chapters)
        status = f"Enhanced Audio removed from {part_names}." if remove else (
            f"Enhanced Audio installed for {part_names}. Play from your usual game shortcut."
        )
        messagebox.showinfo("Enhanced Audio Setup", status, parent=app)

    ttk.Button(panel, text="Install Enhanced Audio", command=perform).grid(sticky="ew", pady=3)
    ttk.Button(panel, text="Remove Enhanced Audio", command=lambda: perform(True)).grid(sticky="ew", pady=3)
    app.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--install", type=Path)
    actions.add_argument("--uninstall", type=Path)
    default = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "NativeAudio"
    parser.add_argument("--payload", type=Path, default=default, help=argparse.SUPPRESS)
    args = parser.parse_args()
    source = args.install or args.uninstall
    if source is None:
        setup_window(args.payload)
        return 0
    try:
        install_audio(source, args.payload, remove=args.uninstall is not None)
    except (OSError, ValueError) as error:
        if sys.stderr is not None:
            print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
