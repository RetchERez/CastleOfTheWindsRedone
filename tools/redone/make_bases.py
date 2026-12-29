"""Every combination of the older mods, themes and Enhanced Audio, for the v2.0 installer.

    python make_bases.py castl11a.zip <folder with the v1.3 ZIPs> <output> --nasm ...

Names: <part>-<mods>-<theme>-<audio>.EXE with mods as four 0/1 digits in the order
Diablo Loot, More Monsters, More Equipment, Graphics Overhaul."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import json
import struct
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE / 'enhanced_audio/native')]
import build
from build_standalone_fix_release import Builds, published_steps
from apply_diabloloot import apply_delta, digest
from container_fix import Image, apply_container_fix
from color_resources import _read_resources, repack_resources
from ne_patch import unused_space, widen

MODS = ('diablo-loot', 'more-monsters', 'more-equipment', 'graphics-overhaul')
THEMES = ('classic', 'warm', 'dark')


def fixed(data):
    try:
        return apply_container_fix(data)[0]
    except ValueError:
        return data


def published(vanilla, releases):
    """{(part, mods, theme): game} for the combinations v1.3 offers."""
    store = Builds(vanilla, sorted(releases.glob('*-v1.3-*.zip'))).store
    steps = {m: [] for m in MODS}
    for m in MODS:
        for path in releases.glob(f'*redone-{m}-v1.3-portable.zip'):
            with ZipFile(path) as archive:
                steps[m] += [(a, b) for a, b, _, _ in published_steps(archive)]
    games = {}
    for part, game in build.GAMES.items():
        todo = [(game.digest, (0, 0, 0, 0))]
        while todo:
            identity, mods = todo.pop()
            if (part, mods, 'classic') in games:
                continue
            games[part, mods, 'classic'] = store[identity]
            for i, m in enumerate(MODS):
                if not mods[i]:
                    todo += [(b, mods[:i] + (1,) + mods[i + 1:]) for a, b in steps[m] if a == identity and b in store]
    path, = releases.glob('*redone-enhanced-interface-v1.3-portable.zip')
    with ZipFile(path) as archive:
        index = json.loads(archive.read('interface.json'))
        for (part, mods, _), data in list(games.items()):
            upgrade = index['classic_upgrades'].get(digest(data))
            if upgrade:
                data = apply_delta(data, archive.read(upgrade['patch']))
            games[part, mods, 'classic'] = data
            for theme, entry in index['bases'][digest(data)].items():
                games[part, mods, theme] = apply_delta(data, archive.read(entry['patch']))
    return games


def packed(image, number):
    """A segment as it lies in the file: its bytes and fixups, its size, flags and memory."""
    start, size, flags = image.segment(number)
    end = start + size
    if flags & 0x0100:
        end += 2 + 8 * struct.unpack_from('<H', image.data, end)[0]
    entry = struct.unpack_from('<4H', image.data, image.table + 8 * (number - 1))
    return bytes(image.data[start:end]), entry


def take_segment(executable, number, source):
    """Replace one segment by the same segment of another build."""
    image = Image(executable)
    room = len(packed(image, number)[0])
    contents, (_, size, flags, memory) = packed(Image(source), number)
    result = bytearray(executable)
    if len(contents) <= room:
        at = image.segment(number)[0]
        result[at:at + room] = contents + bytes(room - len(contents))
    else:
        result.extend(bytes(-len(result) % (1 << image.shift)))
        at = len(result)
        if at >> image.shift > 0xFFFF:
            try:
                at = unused_space(executable, len(contents))
            except ValueError:
                return take_segment(widen(executable), number, source)
            result = bytearray(executable)
        result[at:at + len(contents)] = contents
    struct.pack_into('<4H', result, image.table + 8 * (number - 1), at >> image.shift, size, flags, memory)
    return bytes(result)


def resources(executable):
    """{(type, id): (place in the file, contents)}"""
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    word = lambda at: struct.unpack_from('<H', executable, at)[0]
    types, _ = _read_resources(executable, ne + word(ne + 0x24), ne + word(ne + 0x26))
    return {(kind, identity): (item.offset, item.body)
            for kind, (_, records) in types.items() for identity, item in records.items()}


TEXTURES = {1: 21, 2: 18}                              # the segment that draws the map
MONSTER_SEGMENTS = {1: (11, 13, 19, 20), 2: (8, 10, 16, 17)}


def add_graphics(games, part, mods, theme):
    """Graphics Overhaul on a combination: its map code, and every picture it changed in the full game."""
    data = games[part, mods, theme]
    data = take_segment(data, TEXTURES[part], games[part, (0, 0, 0, 1), theme])
    old, new = (resources(games[part, (1, 1, 1, n), theme]) for n in (0, 1))
    plain = lambda body: body.rstrip(b'\0')

    def edit(types):
        for kind, (_, records) in types.items():
            for identity, item in records.items():
                key = kind, identity
                if key in old and plain(old[key][1]) != plain(new[key][1]):
                    if plain(item.body) != plain(old[key][1]):
                        raise ValueError(f'A picture differs between builds: {key}')
                    records[identity] = replace(item, body=new[key][1])
    return repack_resources(widen(data, 0), part, 0, edit)


def complete(games):
    """Add the combinations v1.3 did not offer, put together from the parts it did."""
    for part, game in build.GAMES.items():
        for theme in THEMES:
            for graphics in (0, 1):
                full = games[part, (1, 1, 1, graphics), theme]
                games[part, (0, 1, 1, graphics), theme] = build.remove_loot(full, game)
                data = full
                for number in MONSTER_SEGMENTS[part]:
                    data = take_segment(data, number, games[part, (0, 0, 1, graphics), theme])
                games[part, (1, 0, 1, graphics), theme] = data
            for mods in ((1, 0, 0), (1, 1, 0)):
                games[part, (*mods, 1), theme] = add_graphics(games, part, (*mods, 0), theme)
    return games


def check(games):
    """The same steps must give the combinations v1.3 published."""
    same = lambda a, b: ([packed(Image(a), n)[0] for n in range(1, Image(a).count + 1)]
                         == [packed(Image(b), n)[0] for n in range(1, Image(b).count + 1)],
                         {k: v[1].rstrip(b'\0') for k, v in resources(a).items()}
                         == {k: v[1].rstrip(b'\0') for k, v in resources(b).items()})
    for part in (1, 2):
        for theme in THEMES:
            for mods in ((0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1)):
                print(part, theme, mods, 'graphics', same(add_graphics(games, part, (*mods, 0), theme), games[part, (*mods, 1), theme]))


def write(job):
    """The games of one part and theme, silent and with Enhanced Audio."""
    import native_patch
    args, part, theme, games = job
    known, assemble = {}, native_patch.assemble

    def once(*key):
        key = tuple(tuple(k) if isinstance(k, list) else k for k in key)
        if key not in known:
            known[key] = assemble(*key)
        return known[key]
    native_patch.assemble = once
    for (_, mods, _), data in games.items():
        name = f'{part}-{"".join(map(str, mods))}-{theme}'
        silent = args.output / f'{name}-0.EXE'
        silent.write_bytes(data)
        with TemporaryDirectory() as folder:
            source = Path(folder, 'game.exe')
            for change in (None, 0, 1):             # tidy or widen the file only if there is no room
                source.write_bytes(data if change is None else widen(data, change))
                native_patch.SUPPORTED[part].add(digest(source.read_bytes()))
                try:
                    heard = native_patch.patch(source, part, list(args.nasm))
                    break
                except ValueError as problem:
                    if change == 1:
                        raise ValueError(f'{name}: {problem}')
        (args.output / f'{name}-1.EXE').write_bytes(heard)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('vanilla', type=Path)
    parser.add_argument('releases', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--nasm', type=str.split, default=['nasm'])
    parser.add_argument('--check', action='store_true', help='rebuild known combinations instead')
    args = parser.parse_args()
    build.assembler_command = lambda: list(args.nasm)
    args.output.mkdir(parents=True, exist_ok=True)
    games = {key: fixed(data) for key, data in published(args.vanilla, args.releases).items()}
    print('published', len(games))
    if args.check:
        return check(games)
    complete(games)
    jobs = [(args, part, theme, {k: v for k, v in games.items() if k[0] == part and k[2] == theme})
            for part in (1, 2) for theme in THEMES]
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(write, jobs))
    print('written', 2 * len(games))


if __name__ == '__main__':
    main()
