from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from theme_install import digest, set_theme
from apply_diabloloot import apply_delta, install
from make_patches import make_delta


class LegacyTitleThemeTests(unittest.TestCase):
    def test_theme_changes_keep_the_redone_title_and_upgrade_old_backups(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            index = {'bases': {}, 'classic_upgrades': {}}

            def entry(name, data):
                (root / name).write_bytes(data)
                return {'patch': name, 'patch_sha256': digest(data), 'sha256': digest(data)}

            for chapter in (1, 2):
                old = f'old classic {chapter}'.encode()
                classic = f'redone classic {chapter}'.encode()
                dark = f'old dark {chapter}'.encode()
                (root / f'CASTLE{chapter}.EXE').write_bytes(dark)
                (root / f'CASTLE{chapter} Classic.bin').write_bytes(old)
                (root / f'CASTLE{chapter}.CWG').write_bytes(b'test save')
                index['classic_upgrades'][digest(old)] = entry(f'upgrade-{chapter}', classic)
                index['bases'][digest(old)] = {'dark': entry(f'old-dark-{chapter}', dark),
                                               'warm': entry(f'old-warm-{chapter}', old + b' warm')}
                index['bases'][digest(classic)] = {'warm': entry(f'new-warm-{chapter}', classic + b' warm')}
            (root / 'interface.json').write_text(json.dumps(index), encoding='utf-8')

            for theme, suffix in (('warm', b' warm'), ('classic', b'')):
                set_theme(root, theme, root, lambda original, patch: patch)
                for chapter in (1, 2):
                    classic = f'redone classic {chapter}'.encode()
                    self.assertEqual((root / f'CASTLE{chapter}.EXE').read_bytes(), classic + suffix)
                    self.assertEqual((root / f'CASTLE{chapter} Classic.bak').read_bytes(), classic)
                    self.assertFalse((root / f'CASTLE{chapter} Classic.bin').exists())
                    self.assertEqual((root / f'CASTLE{chapter}.CWG').read_bytes(), b'test save')


class BundledAudioThemeTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.assets = self.root / 'assets'
        self.assets.mkdir()
        self.originals = self.root / 'originals'
        self.originals.mkdir()
        self.target = self.root / 'installed'
        self.index = {'bases': {}, 'classic_upgrades': {}, 'compatible_variants': {}}
        audio_index = {'bases': {}, 'files': {}}
        edition = {'originals': {}, 'parts': []}
        for part in (1, 2):
            clean, plain, audio = (self.binary(part, data) for data in (b'clean', b'v11', b'audio'))
            executable, help_file = f'CASTLE{part}.EXE', f'CASTLE{part}.HLP'
            for name, contents in ((executable, clean), (help_file, b'help')):
                (self.originals / name).write_bytes(contents)
                edition['originals'][name] = {'size': len(contents), 'sha256': digest(contents)}
            entry = self.write_delta(f'install-{part}', clean, plain)
            edition['parts'].append({'executable': executable, 'help': help_file, 'folder': f'Part {part} - Test',
                                     'sha256': entry['sha256'], 'patch': entry['patch']})
            self.index['classic_upgrades'][digest(plain)] = self.write_delta(f'audio-{part}', plain, audio)
            self.index['bases'][digest(plain)] = dict(
                dark=self.write_delta(f'old-dark-{part}', plain, plain + b'dark'),
                warm=self.write_delta(f'old-warm-{part}', plain, plain + b'warm'))
            self.index['bases'][digest(audio)] = dict(
                dark=self.write_delta(f'dark-{part}', audio, audio + b'dark'),
                warm=self.write_delta(f'warm-{part}', audio, audio + b'warm'))
            self.index['compatible_variants'][digest(audio)] = [digest(self.binary(part, b'old audio dark'))]
            dll = f'COTAUD{part}.DLL'
            audio_index['bases'][digest(audio)] = dll
            audio_index['files'][dll] = digest(dll.encode())
        audio_index['files']['AUDIOMOD/AUDIO.INI'] = digest(b'default settings')
        for name in audio_index['files']:
            file = self.assets / 'native_audio' / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b'default settings' if name.endswith('.INI') else name.encode())
        for name, document in (('interface.json', self.index), ('audio_runtime.json', audio_index),
                               ('patches.json', {'editions': [edition]})):
            (self.assets / name).write_text(json.dumps(document), encoding='utf-8')

    @staticmethod
    def binary(part, data):
        return bytes([part]) * 32 + data.ljust(32, b'\0')

    def write_delta(self, name, original, target):
        patch = make_delta(original, target)
        filename = f'{name}.dlpatch'
        (self.assets / filename).write_bytes(patch)
        return {'patch': filename, 'patch_sha256': digest(patch), 'sha256': digest(target)}

    def check_installed(self, theme, settings):
        for part in (1, 2):
            directory = self.target / f'Part {part} - Test'
            expected = self.binary(part, b'audio')
            if theme != 'classic':
                expected += theme.encode()
            self.assertEqual((directory / f'CASTLE{part}.EXE').read_bytes(), expected)
            self.assertEqual((directory / f'COTAUD{part}.DLL').read_bytes(), f'COTAUD{part}.DLL'.encode())
            self.assertEqual((directory / 'AUDIOMOD/AUDIO.INI').read_bytes(), settings)
            self.assertEqual((directory / f'CASTLE{part} Classic.bak').read_bytes(), self.binary(part, b'audio'))

    def test_fresh_install_and_classic_restore_keep_enhanced_audio(self):
        install(self.originals, self.target, self.assets, 'warm')
        self.check_installed('warm', b'default settings')
        for settings in self.target.rglob('AUDIO.INI'):
            settings.write_bytes(b'user settings')
        for theme in ('dark', 'classic', 'warm'):
            set_theme(self.target, theme, self.assets, apply_delta)
            self.check_installed(theme, b'user settings')

    def test_prior_audio_game_with_plain_classic_backup_upgrades_in_place(self):
        for part in (1, 2):
            folder = self.target / f'Part {part} - Test'
            (folder / 'AUDIOMOD').mkdir(parents=True)
            (folder / f'CASTLE{part}.EXE').write_bytes(self.binary(part, b'old audio dark'))
            (folder / f'CASTLE{part} Classic.bin').write_bytes(self.binary(part, b'v11'))
            (folder / 'AUDIOMOD/AUDIO.INI').write_bytes(b'user settings')
        set_theme(self.target, 'warm', self.assets, apply_delta)
        self.check_installed('warm', b'user settings')
        self.assertFalse(list(self.target.rglob('*.bin')))

    def test_damaged_audio_asset_leaves_both_installed_chapters_unchanged(self):
        for part in (1, 2):
            folder = self.target / f'Part {part} - Test'
            folder.mkdir(parents=True)
            (folder / f'CASTLE{part}.EXE').write_bytes(self.binary(part, b'v11'))
        (self.assets / 'native_audio/COTAUD2.DLL').write_bytes(b'broken DLL')
        with self.assertRaises(ValueError):
            set_theme(self.target, 'dark', self.assets, apply_delta)
        for part in (1, 2):
            folder = self.target / f'Part {part} - Test'
            self.assertEqual(list(folder.iterdir()), [folder / f'CASTLE{part}.EXE'])
            self.assertEqual((folder / f'CASTLE{part}.EXE').read_bytes(), self.binary(part, b'v11'))
