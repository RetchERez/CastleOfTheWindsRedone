"""Compose an All-in-One v1.2 package from the v1.1 patches and Win16 Audio build."""

import argparse
import json
from pathlib import Path
from shutil import copyfile, copytree
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from zlib import crc32

from apply_diabloloot import apply_delta, digest, read_install_source
from make_patches import make_delta
from theme_install import NATIVE_AUDIO_INDEX, THEME_INDEX, THEME_NAMES, theme_output

SOURCE = Path(__file__).resolve().parent
EDITION = 'all-in-one-full'
VERSION = 'v1.2'


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8', newline='\n')


def write_patch(package, name, original, result):
    filename = f'{name}.dlpatch'
    delta = make_delta(original, result)
    (package / filename).write_bytes(delta)
    return {'patch': filename, 'patch_sha256': digest(delta), 'sha256': digest(result)}


def previous_audio_variants(prior, variant_data, chapter):
    if prior is None:
        return {}
    from bps import apply_patch

    result = {}
    by_digest = {digest(data): theme for theme, data in variant_data.items()}
    for record in json.loads((prior / 'Checksums.json').read_bytes()):
        if record['chapter'] != chapter or record['original']['sha256'] not in by_digest:
            continue
        theme = by_digest[record['original']['sha256']]
        entry = record['apply']
        delta = (prior / entry['filename']).read_bytes()
        if digest(delta) != entry['sha256']:
            raise ValueError(f'Prior Audio patch failed its checksum for Part {chapter} {theme}')
        candidate = apply_patch(variant_data[theme], delta)
        if digest(candidate) != record['patched']['sha256']:
            raise ValueError(f'Prior Audio executable failed its checksum for Part {chapter} {theme}')
        result[theme] = candidate
    return result


def write_audio_runtime(package, audio, native_build, licenses):
    assets = {name: native_build / name for name in audio['bases'].values()}
    bank = native_build / 'AUDIOMOD'
    runtime = [bank / name for name in ('AUDIO.INI', 'WAVONLY.ON', 'REDONE.AUD')]
    if not all(path.is_file() for path in runtime):
        raise ValueError('Build the combined Enhanced Audio bank before staging All-in-One')
    for path in (*runtime, licenses / 'Audio Credits.txt'):
        assets[f'AUDIOMOD/{path.name}'] = path
    audio['files'] = {}
    for relative, source in sorted(assets.items()):
        target = package / 'native_audio' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        data = source.read_bytes()
        target.write_bytes(data)
        audio['files'][relative] = digest(data)
    write_json(package / NATIVE_AUDIO_INDEX, audio)


def stage_package(previous, vanilla, native_source, native_build, licenses, output, nasm,
                  previous_audio=None, bps_source=None):
    sys.path.insert(0, str(native_source))
    if bps_source is not None:
        sys.path.insert(0, str(bps_source))
    from native_patch import patch

    originals, edition = read_install_source(vanilla, previous)
    package = output / 'patches' / EDITION
    copytree(previous, package)
    manifest = json.loads((package / 'patches.json').read_bytes())
    manifest['version'] = VERSION
    index = json.loads((package / THEME_INDEX).read_bytes())
    upgrades = index.setdefault('classic_upgrades', {})
    index['compatible_variants'] = compatible = {}
    audio = {'bases': {}, 'files': {}}
    checksums = {}
    assembler = ['wsl', '-d', 'Ubuntu', '--', nasm] if sys.platform == 'win32' and nasm.startswith('/') else [nasm]

    with TemporaryDirectory(prefix='cotw-audio-compose-') as temporary:
        temporary = Path(temporary)
        for part in edition['parts']:
            name = part['executable']
            chapter = int(Path(name).stem[-1])
            classic = apply_delta(originals[name], (package / part['patch']).read_bytes())
            if digest(classic) != part['sha256']:
                raise ValueError(f'{name} failed its v1.1 Classic integrity check')
            variants = {theme: theme_output(classic, theme, package, apply_delta, index) for theme in THEME_NAMES}
            composed = {}
            for theme, data in variants.items():
                source = temporary / name
                source.write_bytes(data)
                composed[theme] = patch(source, chapter, assembler)

            with_audio = composed['classic']
            audio_identity = digest(with_audio)
            prefix = f'CASTLE{chapter}-enhanced-audio'
            upgrades[digest(classic)] = write_patch(package, prefix + '-classic', classic, with_audio)
            index['bases'][audio_identity] = {
                theme: write_patch(package, f'{prefix}-{theme}', with_audio, data)
                for theme, data in composed.items() if theme != 'classic'
            }

            earlier = previous_audio_variants(previous_audio, variants, chapter)
            older_classic = earlier.get('classic')
            if older_classic is not None and older_classic != with_audio:
                older_identity = digest(older_classic)
                index['bases'][older_identity] = {}
                upgrades[older_identity] = write_patch(package, prefix + '-upgrade', older_classic, with_audio)
            compatible[audio_identity] = sorted({digest(data) for data in (*variants.values(), *earlier.values())})
            audio['bases'][audio_identity] = f'COTAUD{chapter}.DLL'
            checksums[name] = {theme: {'sha256': digest(data), 'crc32': f'{crc32(data):08X}'}
                               for theme, data in composed.items()}

    write_audio_runtime(package, audio, native_build, licenses)
    for path, contents in (('patches.json', manifest), (THEME_INDEX, index)):
        write_json(package / path, contents)
    for source, destination in (('apply_diabloloot.py', 'apply_redone.py'), ('theme_install.py', 'theme_install.py')):
        copyfile(SOURCE / source, package / destination)
    write_json(output / 'Composed Executables.json', checksums)
    return package, checksums


def write_portable(previous_zip, package, checksums, output):
    output.mkdir(exist_ok=True)
    destination = output / f'castle-of-the-winds-redone-{EDITION}-{VERSION}-portable.zip'
    readme = """Castle of the Winds I & II: Redone
All-in-One v1.2
By RetchERezzed

Includes the complete offline Enhanced Audio score and effects. Choose Classic,
Warm Stone, or Dark Slate.
Classic restores the original interface styling with Enhanced Audio.

In Windows Setup, choose the original registered Win16 v1.1A archive (castl11a.zip)
or a supported Redone game folder, pick a theme, and install both chapters.
Launch the chapter you want from your usual Win16 runtime.

To update an existing All-in-One install, close both chapters, reopen Setup,
select Change the theme in an existing installation, choose the installed folder,
and apply your preferred theme. This updates Enhanced Audio in place and keeps
your saves and existing audio settings. Keep the Classic.bak files with the games.

Portable commands (Python 3)
    python apply_redone.py castl11a.zip ./Redone --theme classic
    python apply_redone.py ./Redone --change-theme --theme dark

Each chapter has its own AUDIOMOD/AUDIO.INI for music, effects, and ambience.
Dungeon music and footsteps are optional and default to off. See
AUDIOMOD/Audio Credits.txt for the Enhanced Audio credits.

Executable CRC32 checksums
"""
    for name, themes in checksums.items():
        readme += '\n' + name + '  ' + ', '.join(f'{THEME_NAMES[theme]} {themes[theme]["crc32"]}'
                                                    for theme in ('classic', 'warm', 'dark'))
    readme += '\n\nSee interface.json for SHA-256 hashes.\n'

    def write_entry(archive, name, data):
        info = ZipInfo(name, (2026, 12, 3, 0, 0, 0))
        info.compress_type = ZIP_DEFLATED
        archive.writestr(info, data)

    with ZipFile(previous_zip) as previous, ZipFile(destination, 'x') as archive:
        write_entry(archive, 'README.txt', readme.encode('utf-8'))
        write_entry(archive, 'Audio Credits.txt', (package / 'native_audio/AUDIOMOD/Audio Credits.txt').read_bytes())
        for item in sorted(package.rglob('*')):
            if item.is_file():
                write_entry(archive, item.relative_to(package).as_posix(), item.read_bytes())
        for name in sorted(previous.namelist()):
            if name.startswith('Source/') and not name.endswith('/') and name != 'Source/' + Path(__file__).name:
                current = SOURCE / name.removeprefix('Source/')
                write_entry(archive, name, current.read_bytes() if current.is_file() else previous.read(name))
        write_entry(archive, 'Source/' + Path(__file__).name, Path(__file__).read_bytes())
    with ZipFile(destination) as archive:
        if archive.testzip() or len(set(archive.namelist())) != len(archive.namelist()):
            raise ValueError('The portable archive failed verification')
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('previous', 'previous_zip', 'vanilla', 'native_source', 'native_build', 'licenses', 'output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--nasm', default='nasm')
    parser.add_argument('--previous-audio', type=Path)
    parser.add_argument('--bps-source', type=Path)
    args = parser.parse_args()
    if bool(args.previous_audio) != bool(args.bps_source):
        parser.error('Supply both --previous-audio and --bps-source to include prior Audio upgrades')
    args.output.mkdir(parents=True, exist_ok=False)
    package, checksums = stage_package(
        args.previous, args.vanilla, args.native_source.resolve(), args.native_build, args.licenses,
        args.output, args.nasm, args.previous_audio, args.bps_source)
    portable = write_portable(args.previous_zip, package, checksums, args.output / 'assets')
    print(f'Staged both chapters in Classic, Warm Stone and Dark Slate\n{portable}')


if __name__ == '__main__':
    main()
