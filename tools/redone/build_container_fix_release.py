"""Compose All-in-One v1.3 from the published v1.2 package and the container fix.

v1.3 keeps every v1.2 patch and adds one more verified step to the upgrade
chain in interface.json: the v1.2 game of each chapter becomes the fixed game.
A new install and "Change the theme in an existing installation" both follow
that chain, so an existing v1.2 folder is updated in place.
"""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from zlib import crc32

from apply_diabloloot import apply_delta, digest, read_install_source
from container_fix import apply_container_fix
from make_patches import make_delta
from theme_install import NATIVE_AUDIO_INDEX, THEME_INDEX, THEME_NAMES, resolve_classic, theme_output

SOURCE = Path(__file__).resolve().parent
EDITION = 'all-in-one-full'
PREVIOUS = 'v1.2'
VERSION = 'v1.3'
STAMP = (2026, 12, 14, 0, 0, 0)
ADDED_SOURCES = ('container_fix.py', 'test_container_fix.py', Path(__file__).name)

README = """Castle of the Winds I & II: Redone
All-in-One v1.3
By RetchERezzed

Includes the complete offline Enhanced Audio score and effects. Choose Classic,
Warm Stone, or Dark Slate.
Classic restores the original interface styling with Enhanced Audio.

New in v1.3: saving no longer stops with "Can't write to save file" after you
pick up a spare belt. Saves made with v1.2 load as before.

In Windows Setup, choose the original registered Win16 v1.1A archive (castl11a.zip)
or a supported Redone game folder, pick a theme, and install both chapters.
Launch the chapter you want from your usual Win16 runtime.

To update an existing All-in-One install, close both chapters, reopen Setup,
select Change the theme in an existing installation, choose the installed folder,
and apply your preferred theme. This updates both games in place and keeps
your saves and existing audio settings. Keep the Classic.bak files with the games.

Portable commands (Python 3)
    python apply_redone.py castl11a.zip ./Redone --theme classic
    python apply_redone.py ./Redone --change-theme --theme dark

Each chapter has its own AUDIOMOD/AUDIO.INI for music, effects, and ambience.
Dungeon music and footsteps are optional and default to off. See
AUDIOMOD/Audio Credits.txt for the Enhanced Audio credits.

Executable CRC32 checksums
"""


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8', newline='\n')


def write_patch(package, name, original, result):
    filename = f'{name}.dlpatch'
    delta = make_delta(original, result)
    (package / filename).write_bytes(delta)
    return {'crc32': f'{crc32(result):08X}', 'patch': filename, 'patch_sha256': digest(delta),
            'sha256': digest(result)}


def stage_package(previous_zip, vanilla, output):
    package = output / 'patches' / EDITION
    package.mkdir(parents=True)
    with ZipFile(previous_zip) as archive:
        for info in archive.infolist():
            name = info.filename
            if info.is_dir() or name.startswith('Source/') or name in ('README.txt', 'Audio Credits.txt'):
                continue
            if name.startswith(('/', '\\')) or '..' in Path(name).parts:
                raise ValueError(f'Unexpected archive member {name}')
            target = package / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(info))

    manifest = json.loads((package / 'patches.json').read_bytes())
    if manifest.get('version') != PREVIOUS:
        raise ValueError(f'Expected the {PREVIOUS} package')
    manifest['version'] = VERSION
    index = json.loads((package / THEME_INDEX).read_bytes())
    audio = json.loads((package / NATIVE_AUDIO_INDEX).read_bytes())
    originals, edition = read_install_source(vanilla, package)
    checksums = {}
    for part in edition['parts']:
        name = part['executable']
        chapter = int(Path(name).stem[-1])
        start = apply_delta(originals[name], (package / part['patch']).read_bytes())
        if digest(start) != part['sha256']:
            raise ValueError(f'{name} failed its integrity check')
        classic, _ = resolve_classic(start, index, package, apply_delta)
        identity = digest(classic)
        if identity not in audio['bases'] or identity in index['classic_upgrades']:
            raise ValueError(f'{name} is not the {PREVIOUS} game')
        fixed = {theme: apply_container_fix(theme_output(classic, theme, package, apply_delta, index))[0]
                 for theme in THEME_NAMES}
        prefix = f'CASTLE{chapter}-container-fix'
        upgrade = write_patch(package, prefix + '-classic', classic, fixed['classic'])
        fixed_identity = upgrade['sha256']
        index['classic_upgrades'][identity] = {key: upgrade[key] for key in ('patch', 'patch_sha256', 'sha256')}
        index['bases'][fixed_identity] = {theme: write_patch(package, f'{prefix}-{theme}', fixed['classic'], data)
                                          for theme, data in fixed.items() if theme != 'classic'}
        audio['bases'][fixed_identity] = audio['bases'][identity]
        checksums[name] = {theme: {'sha256': digest(data), 'crc32': f'{crc32(data):08X}'}
                           for theme, data in fixed.items()}

    for path, contents in (('patches.json', manifest), (THEME_INDEX, index), (NATIVE_AUDIO_INDEX, audio)):
        write_json(package / path, contents)
    for source, destination in (('apply_diabloloot.py', 'apply_redone.py'), ('theme_install.py', 'theme_install.py')):
        (package / destination).write_bytes((SOURCE / source).read_bytes())
    write_json(output / 'Composed Executables.json', checksums)
    return package, checksums


def write_portable(previous_zip, package, checksums, output):
    output.mkdir(exist_ok=True)
    destination = output / f'castle-of-the-winds-redone-{EDITION}-{VERSION}-portable.zip'
    readme = README
    for name, themes in checksums.items():
        readme += '\n' + name + '  ' + ', '.join(f'{THEME_NAMES[theme]} {themes[theme]["crc32"]}'
                                                    for theme in ('classic', 'warm', 'dark'))
    readme += '\n\nSee interface.json for SHA-256 hashes.\n'

    def write_entry(archive, name, data):
        info = ZipInfo(name, STAMP)
        info.compress_type = ZIP_DEFLATED
        archive.writestr(info, data)

    with ZipFile(previous_zip) as previous, ZipFile(destination, 'x') as archive:
        write_entry(archive, 'README.txt', readme.encode('utf-8'))
        write_entry(archive, 'Audio Credits.txt', (package / 'native_audio/AUDIOMOD/Audio Credits.txt').read_bytes())
        for item in sorted(package.rglob('*')):
            if item.is_file():
                write_entry(archive, item.relative_to(package).as_posix(), item.read_bytes())
        added = {'Source/' + str(name) for name in ADDED_SOURCES}
        for name in sorted(previous.namelist()):
            if name.startswith('Source/') and not name.endswith('/') and name not in added:
                current = SOURCE / name.removeprefix('Source/')
                write_entry(archive, name, current.read_bytes() if current.is_file() else previous.read(name))
        for name in sorted(added):
            write_entry(archive, name, (SOURCE / name.removeprefix('Source/')).read_bytes())
    with ZipFile(destination) as archive:
        if archive.testzip() or len(set(archive.namelist())) != len(archive.namelist()):
            raise ValueError('The portable archive failed verification')
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('previous_zip', type=Path, help=f'the published All-in-One {PREVIOUS} portable ZIP')
    parser.add_argument('vanilla', type=Path, help='castl11a.zip or its extracted folder')
    parser.add_argument('output', type=Path, help='a new folder for the staged release')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    package, checksums = stage_package(args.previous_zip, args.vanilla, args.output)
    portable = write_portable(args.previous_zip, package, checksums, args.output / 'assets')
    print(f'Staged both chapters in Classic, Warm Stone and Dark Slate\n{portable}')


if __name__ == '__main__':
    main()
