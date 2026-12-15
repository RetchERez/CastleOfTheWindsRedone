"""Compose the standalone v1.3 packages from the published packages and the container fix.

Every standalone package keeps its supported inputs. Its outputs become the
same games with the container fix, so each mod can be installed on its own or
stacked as before. A v1.3 package also accepts the fixed output of the previous
mod, and the unfixed output of its own v1.1 release to update an install.

Enhanced Interface gets one more verified step per game in interface.json, so
"Change the theme in an existing installation" updates a v1.1 folder in place.
Enhanced Audio installs the fixed game with audio and removes back to the
fixed game without it.
"""

import argparse
import json
from pathlib import Path
import re
import struct
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from zlib import crc32

from apply_diabloloot import LITERAL, MAGIC, apply_delta, digest
from bps import apply_patch, make_patch
from container_fix import apply_container_fix
from make_patches import make_delta
from theme_install import THEME_INDEX, THEME_NAMES

SOURCE = Path(__file__).resolve().parent
PREVIOUS = 'v1.1'
VERSION = 'v1.3'
STAMP = (2026, 12, 14, 0, 0, 0)
PACKAGES = {
    'diablo-loot': 'Diablo Loot',
    'more-monsters': 'More Monsters',
    'more-equipment': 'More Equipment',
    'graphics-overhaul': 'Graphics Overhaul',
    'enhanced-interface': 'Enhanced Interface',
}
BPS_PACKAGES = ('graphics-overhaul', 'more-equipment')
ADDED_SOURCES = ('container_fix.py', 'ne_patch.py', 'bps.py', Path(__file__).name)
GAMES = ('CASTLE1.EXE', 'CASTLE2.EXE')
AUDIO_EDITIONS = {'original': 'original', 'aio-v11-classic': 'redone-classic',
                  'aio-v11-warm': 'redone-warm', 'aio-v11-dark': 'redone-dark'}

NEW = """New in v1.3: saving no longer stops with "Can't write to save file" after you
pick up a spare belt. Saves from earlier versions load as before.
"""
UPDATE_COPY = """
To update an earlier install of this mod, choose its folder as the source and
a new destination, then copy your CWG saves into the matching chapter folder.
"""
UPDATE_THEME = """
To update an earlier Enhanced Interface install, close both games, select Change
the theme in an existing installation, choose the folder and apply your theme.
"""


def name_of(name, suffix, version=VERSION):
    return f'castle-of-the-winds-redone-{name}-{version}-{suffix}'


def checksum(data):
    return f'{crc32(data):08X}'


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8', newline='\n')


def write_archive(destination, entries):
    with ZipFile(destination, 'x') as archive:
        for name, data in entries:
            info = ZipInfo(name, STAMP)
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    with ZipFile(destination) as archive:
        names = archive.namelist()
        if archive.testzip() or len(set(names)) != len(names):
            raise ValueError(f'{destination.name} failed verification')
        for name in names:
            if Path(name).suffix.casefold() in ('.exe', '.hlp', '.cwg'):
                raise ValueError(f'{destination.name} must not carry {name}')
    return destination


def published_steps(archive):
    """Yield (source sha256, result sha256, apply) for each verified step in a published ZIP."""
    names = set(archive.namelist())
    if 'patches.json' in names:
        for edition in json.loads(archive.read('patches.json')).get('editions', ()):
            for part in edition['parts']:
                patch = archive.read(part['patch'])
                yield edition['originals'][part['executable']]['sha256'], part['sha256'], patch, apply_delta
    if THEME_INDEX in names:
        index = json.loads(archive.read(THEME_INDEX))
        entries = [(identity, entry) for identity, themes in index['bases'].items() for entry in themes.values()]
        entries += list(index.get('classic_upgrades', {}).items())
        for identity, entry in entries:
            yield identity, entry['sha256'], archive.read(entry['patch']), apply_delta
    if 'Checksums.json' in names:
        for record in json.loads(archive.read('Checksums.json')):
            if 'apply_patch' in record:
                yield (record['input_sha256'], record['output_sha256'], archive.read(record['apply_patch']),
                       apply_patch)


class Builds:
    """Every game build the published packages produce from the original games."""

    def __init__(self, vanilla, archives):
        self.store = {}
        with ZipFile(vanilla) as archive:
            for info in archive.infolist():
                if Path(info.filename.replace('\\', '/')).name.upper() in GAMES:
                    data = archive.read(info)
                    self.store[digest(data)] = data
        if len(self.store) != 2:
            raise ValueError('Expected both original games in the archive')
        self.original = set(self.store)
        steps = []
        for path in archives:
            with ZipFile(path) as archive:
                steps.extend(published_steps(archive))
        pending = True
        while pending:
            pending = False
            for source, result, patch, apply in steps:
                if source in self.store and result not in self.store:
                    try:
                        data = apply(self.store[source], patch)
                    except ValueError:
                        continue
                    if digest(data) == result:
                        self.store[result] = data
                        pending = True
        self._fixed = {}

    def fixed(self, identity):
        if identity not in self._fixed:
            self._fixed[identity] = apply_container_fix(self.store[identity])[0]
        return self._fixed[identity]


def delta_ranges(patch):
    """List (source offset or None, data or length) for each range of a delta."""
    size, count = struct.unpack_from('<II', patch, 8)
    ranges = []
    cursor = 16
    for _ in range(count):
        source, length = struct.unpack_from('<II', patch, cursor)
        cursor += 8
        if source == LITERAL:
            ranges.append((None, patch[cursor:cursor + length]))
            cursor += length
        else:
            ranges.append((source, length))
    return size, ranges


def compose_delta(first, second):
    """Return one delta that gives the result of applying `first` and then `second`.

    Used for an input that cannot be rebuilt here: its published step is joined
    with the fix step without needing the input itself.
    """
    _, steps = delta_ranges(first)
    middle = []
    position = 0
    for source, value in steps:
        length = len(value) if source is None else value
        middle.append((position, length, source, value))
        position += length
    size, ranges = delta_ranges(second)
    output = []
    for source, value in ranges:
        if source is None:
            output.append((None, bytes(value)))
            continue
        start, end = source, source + value
        for position, length, origin, data in middle:
            low, high = max(start, position), min(end, position + length)
            if low < high:
                if origin is None:
                    output.append((None, bytes(data[low - position:high - position])))
                else:
                    output.append((origin + low - position, high - low))
    patch = bytearray(MAGIC + struct.pack('<II', size, len(output)))
    for source, value in output:
        if source is None:
            patch += struct.pack('<II', LITERAL, len(value)) + value
        else:
            patch += struct.pack('<II', source, value)
    return bytes(patch)


def game_pair(edition, key='originals'):
    if key == 'originals':
        return tuple(edition['originals'][name]['sha256'] for name in GAMES)
    return tuple(part['sha256'] for part in edition['parts'])


def stage_package(name, previous, builds, produced, output):
    """Write the v1.3 package folder for one standalone mod and return its checksums."""
    package = output / 'patches' / name
    package.mkdir(parents=True)
    with ZipFile(previous) as archive:
        members = set(archive.namelist())
        editions = json.loads(archive.read('patches.json'))['editions']
        index = json.loads(archive.read(THEME_INDEX)) if THEME_INDEX in members else None
        if index:
            entries = [entry for themes in index['bases'].values() for entry in themes.values()]
            for entry in [*entries, *index['classic_upgrades'].values()]:
                patch = archive.read(entry['patch'])
                if digest(patch) != entry['patch_sha256']:
                    raise ValueError(f'{entry["patch"]} is damaged in the published package')
                (package / entry['patch']).write_bytes(patch)
        legacy = {part['patch']: archive.read(part['patch']) for edition in editions for part in edition['parts']}

    def write_patch(stem, original, result):
        filename = f'{stem}.dlpatch'
        delta = make_delta(original, result)
        (package / filename).write_bytes(delta)
        return {'crc32': checksum(result), 'patch': filename, 'patch_sha256': digest(delta),
                'sha256': digest(result)}

    def edition_for(template, sources, results):
        edition = {'originals': dict(template['originals']), 'parts': []}
        for part, source, result in zip(template['parts'], sources, results):
            executable = part['executable']
            edition['originals'][executable] = {'size': len(source), 'sha256': digest(source)}
            patch = write_patch(f'{Path(executable).stem}-from-{digest(source)[:16]}', source, result)
            edition['parts'].append({**part, 'sha256': patch['sha256'], 'patch': patch['patch']})
        return edition

    accepted = {game_pair(edition) for edition in editions}
    staged = []
    kept = []
    for edition in editions:
        inputs, outputs = game_pair(edition), game_pair(edition, 'parts')
        results = [builds.fixed(identity) for identity in outputs]
        if not all(identity in builds.store for identity in inputs):
            # This input cannot be rebuilt from published files, so its published
            # step is joined with the fix step instead of being made from the input.
            joined = {'originals': edition['originals'], 'parts': []}
            for part, identity, result in zip(edition['parts'], outputs, results):
                patch = compose_delta(legacy[part['patch']], make_delta(builds.store[identity], result))
                filename = f'{Path(part["executable"]).stem}-from-{edition["originals"][part["executable"]]["sha256"][:16]}.dlpatch'
                (package / filename).write_bytes(patch)
                joined['parts'].append({**part, 'sha256': digest(result), 'patch': filename})
            staged.append(joined)
            kept.append(inputs)
            continue
        sources = [builds.store[identity] for identity in inputs]
        staged.append(edition_for(edition, sources, results))
        for part, source, result in zip(edition['parts'], sources, results):
            joined = compose_delta(legacy[part['patch']], make_delta(builds.store[part['sha256']], result))
            if apply_delta(source, joined) != result:
                raise ValueError('A joined step did not reproduce the fixed game')
        if inputs in produced or set(inputs) == builds.original:
            staged.append(edition_for(edition, [builds.fixed(identity) for identity in inputs], results))
    for edition in editions:
        outputs = game_pair(edition, 'parts')
        if outputs not in accepted:
            accepted.add(outputs)
            staged.append(edition_for(edition, [builds.store[identity] for identity in outputs],
                                      [builds.fixed(identity) for identity in outputs]))
    seen = [game_pair(edition) for edition in staged]
    if len(seen) != len(set(seen)):
        raise ValueError(f'{name} has two editions for one input')

    checksums = {}
    aliases = {}
    if index:
        for identity in index['bases']:
            final = identity
            while final in index['classic_upgrades']:
                final = index['classic_upgrades'][final]['sha256']
            aliases[identity] = final
        finals = [identity for identity in index['bases'] if identity not in index['classic_upgrades']]
        for identity in finals:
            classic = builds.fixed(identity)
            upgrade = write_patch(f'fix-{identity[:16]}-classic', builds.store[identity], classic)
            index['classic_upgrades'][identity] = {key: upgrade[key] for key in ('patch', 'patch_sha256', 'sha256')}
            themes = {theme: builds.fixed(entry['sha256']) for theme, entry in index['bases'][identity].items()}
            index['bases'][upgrade['sha256']] = {
                theme: write_patch(f'fix-{identity[:16]}-{theme}', classic, data) for theme, data in themes.items()}
            checksums[identity] = {'classic': checksum(classic),
                                   **{theme: checksum(data) for theme, data in themes.items()}}
        for edition in staged:
            if not set(game_pair(edition, 'parts')) <= index['bases'].keys():
                raise ValueError('Enhanced Interface must install a final Classic game')
        write_json(package / THEME_INDEX, index)
    else:
        for edition in editions:
            for identity in game_pair(edition, 'parts'):
                checksums[identity] = {'classic': checksum(builds.fixed(identity))}
    write_json(package / 'patches.json', {'version': VERSION, 'editions': staged})
    for source, destination in (('apply_diabloloot.py', 'apply_redone.py'), ('theme_install.py', 'theme_install.py')):
        (package / destination).write_bytes((SOURCE / source).read_bytes())
    return package, checksums, kept, aliases


def readme_for(name, text, builds, checksums, aliases):
    title = PACKAGES[name]
    if f'{title} {PREVIOUS}' not in text:
        raise ValueError(f'Unexpected README in the published {title} package')
    text = text.replace(f'{title} {PREVIOUS}', f'{title} {VERSION}').replace(f'this {PREVIOUS} Setup', f'this {VERSION} Setup')
    by_crc = {checksum(builds.store[identity]): final for identity, final in aliases.items()}
    listed = set()
    lines = []
    for line in text.splitlines():
        found = re.search(r'^(.*): Classic ([0-9A-F]{8}), Warm Stone [0-9A-F]{8}, Dark Slate [0-9A-F]{8}$', line)
        if found:
            # One row for each game this package installs. Earlier builds are still accepted.
            identity = by_crc.get(found[2])
            if identity and identity not in listed:
                listed.add(identity)
                row = checksums[identity]
                lines.append(f'{found[1]}: Classic {row["classic"]}, Warm Stone {row["warm"]}, Dark Slate {row["dark"]}')
            continue
        lines.append(line.replace('Classic.bin', 'Classic.bak'))
    text = '\n'.join(lines).rstrip('\n') + '\n'
    marker = 'By RetchERezzed\n'
    if marker not in text:
        raise ValueError(f'Unexpected README in the published {title} package')
    note = NEW + (UPDATE_THEME if name == 'enhanced-interface' else UPDATE_COPY)
    return text.replace(marker, marker + '\n' + note, 1)


def write_portable(name, previous, package, builds, checksums, aliases, assets):
    with ZipFile(previous) as archive:
        entries = [('README.txt', readme_for(name, archive.read('README.txt').decode('utf-8'), builds,
                                             checksums, aliases).encode('utf-8'))]
        entries += [(item.relative_to(package).as_posix(), item.read_bytes())
                    for item in sorted(package.rglob('*')) if item.is_file()]
        added = {'Source/' + str(item) for item in ADDED_SOURCES}
        for member in sorted(archive.namelist()):
            if member.startswith('Source/') and not member.endswith('/') and member not in added:
                current = SOURCE / member.removeprefix('Source/')
                entries.append((member, current.read_bytes() if current.is_file() else archive.read(member)))
        entries += [(member, (SOURCE / member.removeprefix('Source/')).read_bytes()) for member in sorted(added)]
    return write_archive(assets / name_of(name, 'portable.zip'), entries)


def write_bps(name, previous, builds, assets):
    """Rebuild a BPS package so its Apply patches produce the fixed games."""
    title = PACKAGES[name]
    with ZipFile(previous) as archive:
        records = json.loads(archive.read('Checksums.json'))
        readme = archive.read('README.txt').decode('cp1252')
    entries = {}
    for record in records:
        original = builds.store[record['input_sha256']]
        before = record['output_crc32']
        fixed = builds.fixed(record['output_sha256'])
        details = {'project': title, 'version': VERSION[1:], 'author': record['author'],
                   'game_part': record['game_part'], 'input_sha256': digest(original), 'output_sha256': digest(fixed)}
        metadata = json.dumps(details, sort_keys=True).encode('utf-8')
        for key, source, target in (('apply', original, fixed), ('restore', fixed, original)):
            patch = make_patch(source, target, metadata)
            if apply_patch(source, patch) != target:
                raise ValueError(f'{record[key + "_patch"]} did not reproduce its target')
            entries[record[key + '_patch']] = patch
            record[key + '_sha256'] = digest(patch)
        record.update(version=VERSION[1:], output_crc32=checksum(fixed), output_sha256=digest(fixed))
        if readme.count(f'after {before}') != 1:
            raise ValueError(f'Unexpected README in the published {title} BPS package')
        readme = readme.replace(f'after {before}', f'after {record["output_crc32"]}')
    heading = f'{title} {PREVIOUS}\nBy RetchERezzed\n'
    readme = readme.replace('\r\n', '\n')
    if heading not in readme:
        raise ValueError(f'Unexpected README in the published {title} BPS package')
    readme = readme.replace(heading, f'{title} {VERSION}\nBy RetchERezzed\n\n' + NEW, 1)
    entries['Checksums.json'] = (json.dumps(records, indent=2) + '\n').encode('utf-8')
    entries['README.txt'] = readme.replace('\n', '\r\n').encode('cp1252')
    return write_archive(assets / name_of(name, 'bps.zip'), sorted(entries.items()))


def stage_audio(previous, builds, output):
    """Write the Enhanced Audio Setup payload for the fixed games."""
    payload = output / 'audio' / 'NativeAudio'
    (payload / 'AUDIOMOD').mkdir(parents=True)
    rows = json.loads((previous / 'Checksums.json').read_text(encoding='utf-8'))
    for item in [*previous.glob('COTAUD?.DLL'), *(previous / 'AUDIOMOD').iterdir()]:
        (payload / item.relative_to(previous)).write_bytes(item.read_bytes())

    def describe(data):
        return {'sha256': digest(data), 'crc32': checksum(data), 'size': len(data)}

    def write_patch(filename, source, target):
        patch = make_patch(source, target, b'')
        if apply_patch(source, patch) != target:
            raise ValueError(f'{filename} did not reproduce its target')
        (payload / filename).write_bytes(patch)
        return {'filename': filename, **describe(patch)}

    records = []
    for row in rows:
        plain = builds.store[row['original']['sha256']]
        patch = (previous / row['apply']['filename']).read_bytes()
        if digest(patch) != row['apply']['sha256']:
            raise ValueError(f'{row["apply"]["filename"]} is damaged')
        with_audio = apply_patch(plain, patch)
        if digest(with_audio) != row['patched']['sha256']:
            raise ValueError('The published Enhanced Audio step failed its check')
        builds.store[digest(with_audio)] = with_audio
        base, target = builds.fixed(digest(plain)), builds.fixed(digest(with_audio))
        stem = f'{AUDIO_EDITIONS[row["edition"]]}-part-{row["chapter"]}'
        records.append({
            'edition': AUDIO_EDITIONS[row['edition']], 'chapter': row['chapter'],
            'original': describe(base), 'patched': describe(target),
            'apply': write_patch(f'{stem}-apply.bps', base, target),
            'restore': write_patch(f'{stem}-restore.bps', target, base),
            # Earlier builds that Setup brings up to the fixed game with audio.
            'updates': [
                {'game': describe(plain), 'audio': False,
                 **write_patch(f'{stem}-from-{PREVIOUS}.bps', plain, target)},
                {'game': describe(with_audio), 'audio': True,
                 **write_patch(f'{stem}-from-v1.2-audio.bps', with_audio, target)},
            ],
        })
    (payload / 'Checksums.json').write_text(json.dumps(records, indent=1) + '\n', encoding='utf-8', newline='\n')
    return payload, records


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('previous', type=Path, help=f'folder with the published {PREVIOUS} standalone ZIP files')
    parser.add_argument('vanilla', type=Path, help='castl11a.zip')
    parser.add_argument('output', type=Path, help='a new folder for the staged packages')
    parser.add_argument('--history', type=Path, action='append', default=[],
                        help='other published ZIP files or folders of them, used to rebuild earlier inputs')
    parser.add_argument('--audio', type=Path, help='the published Enhanced Audio v1.2 Setup payload folder')
    args = parser.parse_args()

    archives = sorted(args.previous.glob('*.zip'))
    for item in args.history:
        archives += sorted(item.rglob('*.zip')) if item.is_dir() else [item]
    builds = Builds(args.vanilla, archives)
    args.output.mkdir(parents=True, exist_ok=False)
    assets = args.output / 'assets'
    assets.mkdir()

    published = {name: args.previous / name_of(name, 'portable.zip', PREVIOUS) for name in PACKAGES}
    produced = set()
    for path in published.values():
        with ZipFile(path) as archive:
            produced.update(game_pair(edition, 'parts') for edition in json.loads(archive.read('patches.json'))['editions'])
    report = {}
    for name, path in published.items():
        package, checksums, kept, aliases = stage_package(name, path, builds, produced, args.output)
        portable = write_portable(name, path, package, builds, checksums, aliases, assets)
        report[name] = {'editions': len(json.loads((package / 'patches.json').read_bytes())['editions']),
                        'inputs_with_joined_steps': [list(pair) for pair in kept], 'portable': portable.name}
    for name in BPS_PACKAGES:
        report[name]['bps'] = write_bps(name, args.previous / name_of(name, 'bps.zip', PREVIOUS), builds, assets).name
    if args.audio:
        _, records = stage_audio(args.audio, builds, args.output)
        report['enhanced-audio'] = {f'{row["edition"]} part {row["chapter"]}': row['patched']['sha256'] for row in records}
    report['fixed'] = {identity: digest(data) for identity, data in sorted(builds._fixed.items())}
    write_json(args.output / 'Standalone Builds.json', report)
    print(f'Staged {len(PACKAGES)} standalone packages with {len(builds._fixed)} fixed games in {args.output}')


if __name__ == '__main__':
    main()
