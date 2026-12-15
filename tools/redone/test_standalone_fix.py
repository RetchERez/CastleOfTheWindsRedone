from hashlib import sha256
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))
sys.path.insert(0, str(WORK / 'enhanced_audio'))
from apply_diabloloot import apply_delta
from bps import apply_patch, make_patch
from build_standalone_fix_release import compose_delta
from make_patches import make_delta
from native_audio_setup import install_audio


def sample(seed, size=6000):
    return bytes(random.Random(seed).randrange(256) for _ in range(size))


class JoinedStepTests(unittest.TestCase):
    def test_joined_delta_equals_both_steps_in_turn(self):
        first = sample(1)
        second = first[:900] + sample(2, 700) + first[1500:4000] + first[200:900] + first[4000:]
        third = second[:300] + sample(3, 64) + second[340:5200] + sample(4, 2000) + second[2000:2600]
        joined = compose_delta(make_delta(first, second), make_delta(second, third))
        self.assertEqual(apply_delta(first, joined), third)


class BpsTests(unittest.TestCase):
    def test_patches_grow_and_shrink_a_file(self):
        small = sample(5, 3000)
        large = small[:1000] + sample(6, 2500) + small[1000:]
        for source, target in ((small, large), (large, small)):
            self.assertEqual(apply_patch(source, make_patch(source, target, b'')), target)
        with self.assertRaises(ValueError):
            apply_patch(large, make_patch(small, large, b''))


class AudioSetupTests(unittest.TestCase):
    """Setup logic on stand-in files: fixed game, game with audio, and two earlier builds."""

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        root = Path(self.scratch.name)
        self.payload = root / 'payload'
        (self.payload / 'AUDIOMOD').mkdir(parents=True)
        (self.payload / 'AUDIOMOD' / 'AUDIO.INI').write_bytes(b'[Audio]\r\nEnabled=1\r\n')
        (self.payload / 'AUDIOMOD' / 'REDONE.AUD').write_bytes(b'bank')
        (self.payload / 'COTAUD1.DLL').write_bytes(b'module')
        self.base = sample(10)                      # fixed game without audio
        self.target = self.base + sample(11, 500)   # fixed game with audio
        self.plain = self.base[:5000] + sample(12, 1000)           # earlier build without audio
        self.earlier = self.plain + sample(13, 400)                # earlier build with audio

        def describe(data):
            return {'sha256': sha256(data).hexdigest(), 'size': len(data)}

        def patch(name, source, target):
            data = make_patch(source, target, b'')
            (self.payload / name).write_bytes(data)
            return {'filename': name, 'sha256': sha256(data).hexdigest()}

        record = {'edition': 'test', 'chapter': 1, 'original': describe(self.base), 'patched': describe(self.target),
                  'apply': patch('apply.bps', self.base, self.target),
                  'restore': patch('restore.bps', self.target, self.base),
                  'updates': [{'game': describe(self.plain), 'audio': False, **patch('plain.bps', self.plain, self.target)},
                              {'game': describe(self.earlier), 'audio': True, **patch('audio.bps', self.earlier, self.target)}]}
        (self.payload / 'Checksums.json').write_text(json.dumps([record]), encoding='utf-8')
        self.folder = root / 'game'
        self.folder.mkdir()
        self.game = self.folder / 'CASTLE1.EXE'

    def tearDown(self):
        self.scratch.cleanup()

    def run_setup(self, start, remove=False):
        self.game.write_bytes(start)
        install_audio(self.folder, self.payload, remove=remove)
        return self.game.read_bytes()

    def test_install_reaches_the_fixed_game_with_audio_from_every_supported_build(self):
        for start in (self.base, self.plain, self.earlier, self.target):
            self.assertEqual(self.run_setup(start), self.target)
            self.assertEqual((self.folder / 'COTAUD1.DLL').read_bytes(), b'module')

    def test_remove_gives_the_fixed_game_and_keeps_settings(self):
        settings = self.folder / 'AUDIOMOD' / 'AUDIO.INI'
        self.run_setup(self.base)
        settings.write_bytes(b'[Audio]\r\nEnabled=0\r\n')
        for start in (self.target, self.earlier):
            (self.folder / 'COTAUD1.DLL').write_bytes(b'module')
            self.assertEqual(self.run_setup(start, remove=True), self.base)
            self.assertFalse((self.folder / 'COTAUD1.DLL').exists())
            self.assertEqual(settings.read_bytes(), b'[Audio]\r\nEnabled=0\r\n')

    def test_remove_leaves_a_build_without_audio_alone(self):
        for start in (self.base, self.plain):
            self.assertEqual(self.run_setup(start, remove=True), start)

    def test_refuses_an_unknown_game(self):
        with self.assertRaises(ValueError):
            self.run_setup(sample(20))


if __name__ == '__main__':
    unittest.main()
