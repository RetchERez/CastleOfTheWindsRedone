"""Setup v2.1: new install, another choice, audio off, and an older install. Needs private-inputs and a package:
    COTW_PACKAGE=dist/v14/package python -m unittest tools/redone/test_redone_install.py"""

import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from apply_diabloloot import digest
from compose import OPTIONS
import options as texts
import redone_install as setup

ZIP = Path(os.environ.get('COTW_ZIP', 'private-inputs/castl11a.zip'))
PACKAGE = Path(os.environ.get('COTW_PACKAGE', 'dist/v14/package'))
ONE, TWO = (setup.PARTS[n] for n in (1, 2))


class Texts(unittest.TestCase):
    def test_every_option_is_described_once(self):
        shown = [o for _, group in texts.GROUPS for o in group]
        self.assertEqual(sorted(shown), sorted(OPTIONS))
        self.assertEqual(set(texts.TEXTS), set(OPTIONS))


@unittest.skipUnless(ZIP.is_file() and PACKAGE.is_dir(), 'needs the original games and a package')
class Install(unittest.TestCase):
    def setUp(self):
        self.stage = TemporaryDirectory()
        self.addCleanup(self.stage.cleanup)
        self.target = Path(self.stage.name, 'Redone')

    def install(self, options, theme='classic', source=ZIP):
        return setup.install(source, self.target, options, theme, PACKAGE)

    def games(self):
        return [(self.target / f / f'CASTLE{n}.EXE').read_bytes() for n, f in setup.PARTS.items()]

    def test_no_fast_load_area(self):
        """Windows 3.1 crashed while starting Bows alone: the original's fast-load area no longer fits."""
        for option in OPTIONS:
            shutil.rmtree(self.target, ignore_errors=True)
            self.install({option})
            for game in self.games():
                ne = int.from_bytes(game[0x3C:0x40], 'little')
                self.assertEqual((game[ne + 0x37] & 8, game[ne + 0x38:ne + 0x3C]), (0, bytes(4)), option)

    def test_change_and_back(self):
        everything = set(OPTIONS)
        self.install(everything)
        first = self.games()
        self.assertTrue((self.target / ONE / 'COTAUD1.DLL').is_file())
        save, volumes = self.target / ONE / 'HERO.CWG', self.target / ONE / 'AUDIOMOD/AUDIO.INI'
        save.write_bytes(b'a save')
        volumes.write_bytes(b'[Audio]\r\nMusic=5\r\n')
        self.install(everything - {'enhanced-audio', 'wasd'}, 'dark', source=self.target)     # no ZIP needed again
        self.assertNotEqual(self.games(), first)
        self.assertFalse((self.target / ONE / 'COTAUD1.DLL').exists())
        self.assertFalse((self.target / TWO / 'AUDIOMOD/REDONE.AUD').exists())
        self.assertEqual(setup.installed_choice(self.target), (everything - {'enhanced-audio', 'wasd'}, 'dark'))
        self.install(everything, source=self.target)
        self.assertEqual(self.games(), first)
        self.assertEqual(save.read_bytes(), b'a save')
        self.assertEqual(volumes.read_bytes(), b'[Audio]\r\nMusic=5\r\n')
        self.assertFalse(list(self.target.rglob('*.new')))

    def test_needs_are_added(self):
        self.install({'side-quests'})
        self.assertEqual(setup.installed_choice(self.target)[0], {'side-quests', 'classes', 'bows'})

    def test_what_a_hero_loses(self):
        """The warning comes only with a save in the folder, and only for things a hero can own."""
        self.assertEqual(setup.lost(self.target, set()), [])
        self.install({'bows', 'wasd', 'more-spells'})
        self.assertEqual(setup.lost(self.target, set()), [])
        (self.target / TWO / 'HERO.CWG').write_bytes(b'a save')
        self.assertEqual(setup.lost(self.target, {'bows'}), ['more-spells'])
        self.assertEqual(setup.lost(self.target, {'bows', 'more-spells', 'darkness'}), [])

    def test_missing_texts(self):
        """A save can name a text of an option that is gone; every mix answers with "Unknown" (v2.0 crashed)."""
        for option in OPTIONS:
            shutil.rmtree(self.target, ignore_errors=True)
            self.install({option})
            for game in self.games():
                self.assertEqual(game.count(b'\xc7\x45\x00Un\xc7\x45\x02kn\xc7\x45\x04ow\xc7\x45\x06n\0'), 1, option)

    def test_older_install(self):
        for n, folder in setup.PARTS.items():
            (self.target / folder).mkdir(parents=True)
            (self.target / folder / f'CASTLE{n}.EXE').write_bytes(b'an older Redone')
            (self.target / folder / 'HERO.CWG').write_bytes(b'a save')
        self.install({'wasd'})
        kept = list((self.target / setup.SETUP).glob('Before*/CASTLE1.EXE'))
        self.assertEqual([k.read_bytes() for k in kept], [b'an older Redone'])
        self.assertEqual((self.target / TWO / 'HERO.CWG').read_bytes(), b'a save')

    def test_refusals(self):
        self.target.mkdir()
        (self.target / 'mine.txt').write_text('keep')
        with self.assertRaises(FileExistsError):
            self.install(set())
        self.assertEqual([p.name for p in self.target.iterdir()], ['mine.txt'])
        wrong = Path(self.stage.name, 'wrong')
        wrong.mkdir()
        with self.assertRaises(ValueError):
            setup.install(wrong, self.target / 'new', set(), 'classic', PACKAGE)
        self.assertFalse((self.target / 'new').exists())

    def test_running_game(self):
        self.install(set())
        before = self.games()
        path = self.target / ONE / 'CASTLE1.EXE'
        path.chmod(0o444)                           # what a file in use looks like to us
        try:
            with self.assertRaises(PermissionError):
                self.install({'wasd'}, source=self.target)
        finally:
            path.chmod(0o666)
        self.assertEqual(self.games(), before)


if __name__ == '__main__':
    unittest.main()
