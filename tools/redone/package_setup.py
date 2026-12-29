"""Build the v2.0 package folder that Setup uses.

    python package_setup.py castl11a.zip <bases> library.json <audio build> <audio INI folder> <pictures> <package>"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import lzma
from pathlib import Path
import shutil
import struct
import sys

from apply_diabloloot import apply_delta
from make_patches import make_delta
from redone_install import read_originals

HERE = Path(__file__).resolve().parent


def difference(job):
    path, original = job
    data = path.read_bytes()
    delta = make_delta(original, data)
    if apply_delta(original, delta) != data:
        raise ValueError(f'{path.name} does not come back')
    return path.stem, delta


def pack_games(originals, bases, target):
    """All games in one block: they are nearly the same, so together they stay small."""
    jobs = [(path, originals[f'CASTLE{path.name[0]}.EXE']) for path in sorted(bases.glob('*.EXE'))]
    if len(jobs) != 192:
        raise ValueError(f'Expected 192 games, found {len(jobs)}')
    with ProcessPoolExecutor(4) as pool:
        deltas = list(pool.map(difference, jobs, chunksize=4))
    index, at = {}, 0
    for name, delta in deltas:
        index[name] = at, len(delta)
        at += len(delta)
    head = json.dumps(index).encode()
    data = struct.pack('<I', len(head)) + head + b''.join(d for _, d in deltas)
    packed = lzma.compress(data, format=lzma.FORMAT_XZ, filters=[{'id': lzma.FILTER_LZMA2, 'preset': 6, 'dict_size': 1 << 26}])
    target.write_bytes(packed)
    return len(data), len(packed)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ('vanilla', 'bases', 'library', 'audio', 'settings', 'pictures', 'package'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    package = args.package
    (package / 'audio/AUDIOMOD').mkdir(parents=True, exist_ok=True)
    print('games', pack_games(read_originals(args.vanilla), args.bases, package / 'games.xz'))
    shutil.copyfile(args.library, package / 'library.json')
    for part in (1, 2):
        shutil.copyfile(args.audio / f'COTAUD{part}.DLL', package / f'audio/COTAUD{part}.DLL')
    for source, name in ((args.audio / '../REDONE.AUD', 'REDONE.AUD'), (args.settings / 'AUDIO.INI', 'AUDIO.INI'),
                         (args.settings / 'WAVONLY.ON', 'WAVONLY.ON'), (HERE / 'enhanced_audio/licenses/Audio Credits.txt', 'Audio Credits.txt')):
        shutil.copyfile(source, package / 'audio/AUDIOMOD' / name)
    if args.pictures.is_dir():
        shutil.copytree(args.pictures, package / 'pictures', dirs_exist_ok=True)
    shutil.copyfile(HERE / 'redone.ico', package / 'redone.ico')
    licenses = package / 'Licenses'
    licenses.mkdir(exist_ok=True)
    shutil.copyfile(Path(sys.base_prefix) / 'LICENSE.txt', licenses / 'Python and Tcl Tk.txt')
    print('package', sum(p.stat().st_size for p in package.rglob('*') if p.is_file()))


if __name__ == '__main__':
    main()
