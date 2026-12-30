"""Install any choice of Castle of the Winds: Redone, or change the choice of an installed game.

The package folder holds games.xz (differences from the original games), library.json (the code
of the new mods), audio/ (Enhanced Audio) and pictures/. The original games stay in the install
folder, so the choice can be changed later without the ZIP."""

from datetime import datetime
import json
import lzma
import os
from pathlib import Path
import shutil
import struct
import tempfile
import time

from apply_diabloloot import apply_delta, collect_game_files, digest
from assembler import Library
from compose import OPTIONS, THEMES, base_name, complete, compose
from options import KEEP

VERSION = 'v2.2'
SETUP = 'Redone Setup'                          # folder with the original games and the choice
CHOICE = 'choice.json'
PARTS = {1: 'Part 1 - A Question of Vengeance', 2: "Part 2 - Lifthransir's Bane"}
ORIGINALS = {
    'CASTLE1.EXE': (833456, 'e90d202717882449196cc087bc2231d2c94a17a553c4b5dfa4c91ed4c718c3b0'),
    'CASTLE1.HLP': (102768, '7bef4e38deff968cafe1fc3a4de45946abb09b0422e627c88d06c10abd733183'),
    'CASTLE2.EXE': (978784, 'a056ac0947c967a26e6c5ece67893b7f6562611ef08736f87ab1d96c2d05da2e'),
    'CASTLE2.HLP': (133215, 'fddb3b2e9d3612902d8d2cf6b3c1e9e64a9091cfa4e459dfedb0c4389b4281a2'),
}


def installed_choice(folder):
    """What a v2.x folder has now: (options, theme), or None."""
    try:
        found = json.loads((Path(folder) / SETUP / CHOICE).read_text(encoding='utf-8'))
        return {o for o in found['options'] if o in OPTIONS}, found['theme'] if found['theme'] in THEMES else 'classic'
    except (OSError, ValueError, KeyError, TypeError):
        return None


def lost(folder, options):
    """Options that go away and may have given a hero in this folder gear, spells or skills."""
    found = installed_choice(folder)
    if not found or not any(any((Path(folder) / part).glob('*.CWG')) for part in PARTS.values()):
        return []
    return [name for name in KEEP if name in found[0] and name not in options]


def older_install(folder):
    """A folder that v1.x Setup made."""
    return all((Path(folder) / name / f'CASTLE{part}.EXE').is_file() for part, name in PARTS.items())


def read_originals(source):
    source = Path(source)
    if installed_choice(source):
        source = source / SETUP
    try:
        files = collect_game_files(source, {name: {size} for name, (size, _) in ORIGINALS.items()})
    except ValueError as problem:
        if str(problem).startswith('Missing') or not source.is_dir():
            raise
        raise ValueError('These are not the original games. Choose the original ZIP (castl11a.zip)') from None
    if any(digest(data) != ORIGINALS[name][1] for name, data in files.items()):
        raise ValueError('These game files do not match the original v1.1A. Choose the original ZIP (castl11a.zip)')
    return files


def read_games(package):
    """{name: difference from the original game}"""
    data = lzma.decompress((package / 'games.xz').read_bytes())
    size, = struct.unpack_from('<I', data)
    index = json.loads(data[4:4 + size])
    return {name: data[4 + size + at:4 + size + at + length] for name, (at, length) in index.items()}


def build(originals, options, theme, package, progress=lambda text: None):
    """{folder: {file name: contents}} of a complete install."""
    options = complete(options)
    if theme not in THEMES:
        raise ValueError(f'Unknown theme: {theme}')
    progress('Reading the package…')
    games = read_games(package)
    library = Library(json.loads((package / 'library.json').read_bytes()))
    result = {}
    for part, folder in PARTS.items():
        progress(f'Building Part {"One" if part == 1 else "Two"}…')
        game = apply_delta(originals[f'CASTLE{part}.EXE'], games[base_name(part, options, theme)])
        result[folder] = {f'CASTLE{part}.EXE': compose(game, options, library), f'CASTLE{part}.HLP': originals[f'CASTLE{part}.HLP']}
        if 'enhanced-audio' in options:
            audio = package / 'audio'
            result[folder][f'COTAUD{part}.DLL'] = (audio / f'COTAUD{part}.DLL').read_bytes()
            for path in sorted((audio / 'AUDIOMOD').iterdir()):
                result[folder][f'AUDIOMOD/{path.name}'] = path.read_bytes()
    return result


def write(path, data):
    """Replace a file at once, never leaving half of it."""
    if path.is_file() and path.stat().st_size == len(data) and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.new')
    temporary.write_bytes(data)
    for delay in (0, .1, .3, .8, 1.5):              # a virus scanner can hold a fresh file for a moment
        time.sleep(delay)
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            if delay == 1.5:
                temporary.unlink(missing_ok=True)
                raise PermissionError(f'{path.name} is in use. Close the game and try again')


def in_use(target):
    """A game that is running keeps its file open."""
    for part, folder in PARTS.items():
        path = target / folder / f'CASTLE{part}.EXE'
        if path.is_file():
            try:
                with path.open('r+b'):
                    pass
            except PermissionError:
                return path.name
    return None


def install(source, target, options, theme, package, progress=lambda text: None):
    """A new install, or a new choice for an existing one. Saves and audio settings stay as they are."""
    source, target, package = Path(source), Path(target), Path(package)
    options = complete(options)
    again = installed_choice(target) is not None
    older = not again and older_install(target)
    if target.exists() and not (again or older) and (not target.is_dir() or any(target.iterdir())):
        raise FileExistsError('That folder is not empty. Choose a new folder, or a folder with an installed Redone')
    originals = read_originals(source)
    if again and (name := in_use(target)) or older and (name := in_use(target)):
        raise PermissionError(f'{name} is in use. Close the game and try again')
    files = build(originals, options, theme, package, progress)
    progress('Writing the files…')
    target.mkdir(parents=True, exist_ok=True)
    if older:
        stamp = datetime.now().strftime('%Y-%m-%d %H%M%S')
        for part, folder in PARTS.items():
            for name in (f'CASTLE{part}.EXE', f'CASTLE{part} Classic.bak'):
                path = target / folder / name
                if path.is_file():
                    keep = target / SETUP / f'Before {VERSION} {stamp}'
                    keep.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, keep / name)
            (target / folder / f'CASTLE{part} Classic.bak').unlink(missing_ok=True)
        (target / 'Interface Theme.txt').unlink(missing_ok=True)
    for name, data in originals.items():
        write(target / SETUP / name, data)
    for part, folder in PARTS.items():
        for name, data in files[folder].items():
            path = target / folder / name
            if name == 'AUDIOMOD/AUDIO.INI' and path.is_file():
                continue                            # the player's own volumes
            write(path, data)
        if 'enhanced-audio' not in options:         # only what Setup put there; the volumes stay
            for name in (f'COTAUD{part}.DLL', *(f'AUDIOMOD/{p.name}' for p in (package / 'audio/AUDIOMOD').iterdir() if p.name != 'AUDIO.INI')):
                (target / folder / name).unlink(missing_ok=True)
    write(target / SETUP / CHOICE, (json.dumps(
        {'version': VERSION, 'options': [o for o in OPTIONS if o in options], 'theme': theme}, indent=1) + '\n').encode())
    return target
