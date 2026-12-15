"""Build the standalone Enhanced Audio Setup and its release ZIP from a staged payload."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCE = Path(__file__).resolve().parent
VERSION = '1.3'
ARCHIVE = f'castle-of-the-winds-redone-enhanced-audio-v{VERSION}.zip'
SETUP = 'Enhanced Audio Setup'
STAMP = (2026, 12, 14, 0, 0, 0)


def readme(records):
    lines = [
        f'Castle of the Winds I & II: Redone - Enhanced Audio v{VERSION}',
        'By RetchERezzed',
        '',
        'New in v1.3: saving no longer stops with "Can\'t write to save file" after you',
        'pick up a spare belt. The music and sound effects are the same as in v1.2.',
        '',
        'Install',
        '',
        '1. Extract this ZIP. Close Castle of the Winds before running Setup.',
        '2. Open Enhanced Audio Setup.exe and select Install Enhanced Audio.',
        '3. Choose the extracted original Win16 v1.1A game folder or a supported Redone folder.',
        '4. Use your usual game executable or collection shortcut in a Win16 runtime.',
        '',
        'To update a folder that has Enhanced Audio v1.2, select Install Enhanced Audio',
        'and choose that folder again. Saved games and AUDIO.INI are kept.',
        '',
        'All-in-One v1.3 includes Enhanced Audio. Its Setup also manages themes.',
        'Enhanced Audio uses a complete offline score and sound effects bank.',
        '',
        'To change the theme of a standalone Warm Stone or Dark Slate folder later,',
        'remove Enhanced Audio, change the theme with Enhanced Interface Setup,',
        'then install Enhanced Audio again.',
        '',
        'Audio settings',
        '',
        r'Close the game and edit AUDIOMOD\AUDIO.INI beside the chapter executable.',
        'Music, Effects, and Ambience are independent percentages from 0 to 100.',
        'Set DungeonMusic or Footsteps to 1 to enable either option.',
        'Set Enabled to 0 to use the original game sound again.',
        r'See AUDIOMOD\CREDITS.TXT for music and effects attribution.',
        '',
        'Uninstall',
        '',
        'Close the game. Open Setup again, select Remove Enhanced Audio, and choose the same folder.',
        'Setup returns the game to its v1.3 build without Enhanced Audio, which keeps the',
        'save fix, and keeps saved games and AUDIO.INI.',
        '',
        'Supported executable CRC32 checksums',
        '',
        'The redone editions are the full standalone stack or All-in-One in each theme.',
        'Setup also accepts the earlier builds in the last two columns and updates them.',
        '',
        'Edition          Part  Without audio  With audio  Earlier      Earlier with audio',
    ]
    for row in records:
        earlier = {update['audio']: update['game']['crc32'] for update in row['updates']}
        lines.append(f"{row['edition']:15s}  {row['chapter']:4d}  {row['original']['crc32']:13s}  "
                     f"{row['patched']['crc32']:10s}  {earlier[False]:11s}  {earlier[True]}")
    lines.extend(('', 'Original Castle of the Winds executables are supplied by the player.', ''))
    return '\r\n'.join(lines).encode('utf-8')


def build_setup(payload, destination):
    """Freeze native_audio_setup.py with the payload folder inside."""
    with TemporaryDirectory(prefix='cotw-audio-setup-') as temporary:
        stage = Path(temporary)
        major, minor = VERSION.split('.')
        version_file = stage / 'version.txt'
        version_file.write_text(f"""
VSVersionInfo(
  ffi=FixedFileInfo(filevers=({major}, {minor}, 0, 0), prodvers=({major}, {minor}, 0, 0),
                    mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'RetchERezzed'),
    StringStruct('FileDescription', 'Castle of the Winds Redone Enhanced Audio Setup'),
    StringStruct('FileVersion', '{VERSION}'),
    StringStruct('OriginalFilename', '{SETUP}.exe'),
    StringStruct('ProductName', 'Castle of the Winds I & II: Redone'),
    StringStruct('ProductVersion', '{VERSION}')
  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
""".strip(), encoding='utf-8')
        subprocess.run([
            sys.executable, '-m', 'PyInstaller', '--onefile', '--windowed', '--noupx',
            '--name', SETUP, '--icon', str(SOURCE / 'redone.ico'), '--version-file', str(version_file),
            '--paths', str(SOURCE), '--add-data', f'{payload}:NativeAudio',
            '--distpath', str(destination), '--workpath', str(stage / 'work'), '--specpath', str(stage),
            str(SOURCE / 'enhanced_audio' / 'native_audio_setup.py'),
        ], check=True)
    return destination / f'{SETUP}.exe'


def package(payload, setup, output, licenses=SOURCE / 'enhanced_audio' / 'licenses'):
    records = json.loads((payload / 'Checksums.json').read_text(encoding='utf-8'))
    entries = {
        'README.txt': readme(records),
        setup.name: setup.read_bytes(),
        'Executable Checksums.json': (payload / 'Checksums.json').read_bytes(),
    }
    for path in licenses.glob('*.txt'):
        entries[f'Licenses/{path.name}'] = path.read_bytes()
    entries['SHA256SUMS.txt'] = ''.join(
        f'{sha256(data).hexdigest()}  {name}\n' for name, data in sorted(entries.items())).encode('utf-8')
    output.mkdir(parents=True, exist_ok=True)
    result = output / ARCHIVE
    with ZipFile(result, mode='x') as archive:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name, date_time=STAMP)
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    with ZipFile(result) as archive:
        if archive.testzip() or set(archive.namelist()) != entries.keys():
            raise ValueError('Enhanced Audio ZIP integrity check failed')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('payload', type=Path, help='NativeAudio folder from build_standalone_fix_release.py')
    parser.add_argument('output', type=Path, help='folder for the release ZIP')
    parser.add_argument('--work', type=Path, help='folder for the Setup executable; default is beside the payload')
    args = parser.parse_args()
    if sys.platform != 'win32' or sys.maxsize <= 2**32:
        parser.error('Build the Windows setup on 64-bit Windows')
    payload = args.payload.resolve()
    setup = build_setup(payload, (args.work or payload.parent).resolve())
    print(package(payload, setup, args.output.resolve()))
