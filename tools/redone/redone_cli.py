"""Install Castle of the Winds: Redone v2.3 without the Windows Setup. Needs Python 3 only.

    python apply_redone.py castl11a.zip Redone                         the recommended choice
    python apply_redone.py castl11a.zip Redone --add darkness --theme dark
    python apply_redone.py castl11a.zip Redone --only bows classes
    python apply_redone.py Redone Redone --leave-out wasd              change an installed game"""

import argparse
from pathlib import Path
import sys
from zipfile import BadZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'code'))
from compose import OPTIONS, THEMES, complete
from options import OFF, TEXTS
import redone_install as core


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog='options:\n' + '\n'.join(f'  {o:18} {TEXTS[o][1]}' for o in OPTIONS))
    parser.add_argument('source', type=Path, help='castl11a.zip, the original game folder, or an installed Redone v2')
    parser.add_argument('folder', type=Path, help='a new folder, or an installed Redone')
    for name in ('only', 'add', 'leave-out'):
        parser.add_argument('--' + name, nargs='+', choices=OPTIONS, metavar='OPTION')
    parser.add_argument('--theme', choices=THEMES)
    args = parser.parse_args()
    before = core.installed_choice(args.folder)
    options = set(args.only) if args.only else before[0] if before else set(OPTIONS) - OFF
    options |= set(args.add or ())
    out = set(args.leave_out or ())
    options = {o for o in options if not complete({o}) & out}
    if lost := core.lost(args.folder, complete(options)):
        print(f'Note: a hero with things from {", ".join(lost)} loses them, or sees them as "Unknown"')
    try:
        core.install(args.source, args.folder, options, args.theme or (before[1] if before else 'classic'), HERE / 'package', print)
    except (OSError, ValueError, RuntimeError, BadZipFile) as error:
        parser.exit(1, f'{error}\n')
    print(f'Both games are ready in {args.folder.resolve()}')


if __name__ == '__main__':
    main()
