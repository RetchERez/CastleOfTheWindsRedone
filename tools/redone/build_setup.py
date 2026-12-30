"""Build the two downloads of v2.3 from a finished package folder: Windows Setup and the portable ZIP.

    python build_setup.py <package> <output>       needs 64-bit Windows and PyInstaller for Setup"""

import argparse
from importlib import metadata
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from compose import OPTIONS, THEMES
from options import GROUPS, OFF, TEXTS
from redone_install import VERSION

HERE = Path(__file__).resolve().parent
NAME = f'castle-of-the-winds-redone-{VERSION}'
STAMP = (2026, 12, 29, 0, 0, 0)
DATA = {'monster_drops.json': HERE / 'monster_drops.json', 'roster.json': HERE / 'more_monsters/roster.json'}      # read by Monster Drops
TESTS = ('PIL', 'numpy', 'capstone', 'unicorn', 'unittest', 'pytest')


def modules():
    """The files of ours that Setup imports, found by asking Python.

    The tools that only we have are blocked, so a missing one shows here and not on the player's screen."""
    code = (f"import sys; sys.modules.update(dict.fromkeys({TESTS!r})); "
            "sys.dont_write_bytecode = True; sys.path[:0] = sys.argv[1:]; import setup_window, redone_install, options; "
            "print('\\n'.join(m.__file__ for m in list(sys.modules.values()) if getattr(m, '__file__', None)))")
    found = subprocess.run([sys.executable, '-c', code, str(HERE), str(HERE.parent)], check=True, capture_output=True, text=True).stdout
    return sorted({Path(line) for line in found.splitlines() if HERE.parent in Path(line).resolve().parents})


def check(package):
    names = {p.relative_to(package).as_posix() for p in package.rglob('*') if p.is_file()}
    wanted = {'games.xz', 'library.json', 'redone.ico', 'audio/COTAUD1.DLL', 'audio/COTAUD2.DLL', 'audio/AUDIOMOD/REDONE.AUD',
              *(f'pictures/{n}.png' for n in (*OPTIONS, *THEMES))}
    if wanted - names:
        raise ValueError(f'Missing in the package: {sorted(wanted - names)}')
    if bad := [n for n in names if n.lower().endswith(('.exe', '.hlp', '.cwg', '.env'))]:
        raise ValueError(f'These must not be published: {bad}')


def readme():
    lines = ['Castle of the Winds I & II: Redone', f'{VERSION} by RetchERezzed', '',
             'You need the original Win16 v1.1A archive (castl11a.zip) and Python 3.', '',
             'Install the recommended choice:', '    python apply_redone.py castl11a.zip Redone', '',
             'Choose for yourself:', '    python apply_redone.py castl11a.zip Redone --only bows classes',
             '    python apply_redone.py castl11a.zip Redone --add darkness --theme dark', '',
             'Change an installed game, your saves stay:', '    python apply_redone.py Redone Redone --leave-out wasd', '',
             f'Themes: {", ".join(THEMES)}', '']
    for title, names in GROUPS:
        lines += [title, *(f'    {n:18} {TEXTS[n][1]}{" (off unless you add it)" if n in OFF else ""}' for n in names), '']
    return '\r\n'.join(lines).encode()


def portable(package, output):
    path = output / f'{NAME}-portable.zip'
    entries = [('README.txt', readme()), ('apply_redone.py', (HERE / 'redone_cli.py').read_bytes())]
    entries += [(f'code/{p.name}', p.read_bytes()) for p in modules()]
    entries += [(f'code/{n}', path.read_bytes()) for n, path in DATA.items()]
    entries += [(f'package/{p.relative_to(package).as_posix()}', p.read_bytes()) for p in sorted(package.rglob('*'))
                if p.is_file() and p.parent.name != 'pictures' and p.suffix != '.ico']
    with ZipFile(path, 'w') as archive:
        for name, data in entries:
            info = ZipInfo(name, STAMP)
            info.compress_type = ZIP_STORED if name.endswith('.xz') else ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return path


def setup(package, output):
    major, minor = (int(n) for n in VERSION[1:].split('.'))
    name = f'{NAME}-windows-setup'
    with TemporaryDirectory(prefix='cotw-setup-') as stage:
        stage = Path(stage)
        shutil.copytree(package, stage / 'redone-package')
        distribution = metadata.distribution('pyinstaller')
        copying = next(entry for entry in distribution.files if entry.name == 'COPYING.txt')
        shutil.copyfile(distribution.locate_file(copying), stage / 'redone-package/Licenses/PyInstaller.txt')
        (stage / 'version.txt').write_text(f"""
VSVersionInfo(ffi=FixedFileInfo(filevers=({major}, {minor}, 0, 0), prodvers=({major}, {minor}, 0, 0), mask=0x3f, flags=0,
                                OS=0x40004, fileType=1, subtype=0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'RetchERezzed'), StringStruct('FileDescription', 'Castle of the Winds: Redone Setup'),
    StringStruct('FileVersion', '{VERSION[1:]}'), StringStruct('OriginalFilename', '{name}.exe'),
    StringStruct('ProductName', 'Castle of the Winds I & II: Redone'), StringStruct('ProductVersion', '{VERSION[1:]}')
  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])
""".strip(), encoding='utf-8')
        subprocess.run([sys.executable, '-m', 'PyInstaller', '--onefile', '--windowed', '--noupx', '--noconfirm', '--log-level', 'WARN',
                        '--name', name, '--icon', str(HERE / 'redone.ico'), '--version-file', str(stage / 'version.txt'),
                        '--add-data', f'{stage / "redone-package"}:redone-package', *(f'--add-data={path}:.' for path in DATA.values()),
                        '--paths', str(HERE), '--paths', str(HERE.parent), *(f'--exclude-module={m}' for m in TESTS),
                        '--distpath', str(output), '--workpath', str(stage / 'work'), '--specpath', str(stage), str(HERE / 'setup_window.py')],
                       check=True)
    return output / f'{name}.exe'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('package', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--portable-only', action='store_true')
    args = parser.parse_args()
    package, output = args.package.resolve(), args.output.resolve()
    check(package)
    modules()
    output.mkdir(parents=True, exist_ok=True)
    for path in (portable(package, output), *(() if args.portable_only else (setup(package, output),))):
        print(path.name, path.stat().st_size)


if __name__ == '__main__':
    main()
