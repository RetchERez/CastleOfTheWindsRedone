"""Verify the bridge against clean originals and the public All-in-One binaries."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import native_patch


class NativePatchTest(unittest.TestCase):
    def test_player_action_and_story_hooks(self):
        for chapter, expected in {
            1: {14: {1, 2, 3, 4, 5, 7, 8, 11}, 15: {0}, 17: {6}, 18: {0},
                20: {0, 1}, 21: {0}, 22: {0}, 23: {0}, 24: {0}, 25: {0x4cfc}},
            2: {14: {1, 2, 3, 4, 5, 7, 8, 11}, 15: {0}, 17: {6}, 18: {0},
                20: {0, 2}, 21: {0}, 22: {0}, 23: {0}, 24: {0}, 25: {0x4e02}},
        }.items():
            with self.subTest(chapter=chapter):
                for event, details in expected.items():
                    self.assertEqual({detail for _, _, _, code, detail in native_patch.EVENT_SITES[chapter]
                                      if code == event}, details)

    def check(self, source, part):
        original = native_patch.Executable(source)
        with TemporaryDirectory() as stage:
            destination = Path(stage, source.name)
            destination.write_bytes(native_patch.patch(source, part, ASSEMBLER))
            updated = native_patch.Executable(destination)
        self.assertEqual(list(original.resources()), list(updated.resources()))
        self.assertEqual(original.segments[original.dgroup].data, updated.segments[updated.dgroup].data)
        self.assertEqual(original.imports, updated.imports)
        self.assertFalse(updated.ne[0x37] & 0x08)
        self.assertEqual(updated.ne[0x38:0x3c], bytes(4))
        explicit = [(seg, offset) for seg, offset, target in original.calls() if target == ('USER', 104)]
        self.assertEqual(len(explicit), 5)
        for seg, offset in explicit:
            fixup_kind, target = updated.segments[seg].relocations[offset + 1]
            self.assertEqual(fixup_kind, 3)
            self.assertEqual(target[0], seg)
            self.assertGreaterEqual(target[1], len(original.segments[seg].data))
        self.assertEqual(updated.segments[3].data[0x9c], 0xe9)
        self.assertNotEqual(updated.segments[3].data.find(f'COTAUD{part}.DLL\0'.encode()), -1)
        startup_imports = {target for segment, _, target in updated.calls() if segment == 3}
        self.assertTrue({('KERNEL', 49), ('KERNEL', 85), ('KERNEL', 95)} <= startup_imports)
        self.assertEqual(updated.segments[1].relocations[0x2f8][1][0], 1)
        self.assertTrue(any(seg == 1 and target == ('KERNEL', 96)
                            for seg, _, target in updated.calls()))
        for where, site, *_ in native_patch.EVENT_SITES[part]:
            self.assertEqual(updated.segments[where].data[site], 0xe9)

    def test_both_editions_in_both_chapters(self):
        for part in (1, 2):
            name = f'CASTLE{part}.EXE'
            for source in (ORIGINAL / name, next(ALL_IN_ONE.glob(f'Part {part} -*/{name}'))):
                with self.subTest(source=source):
                    self.check(source, part)

    def test_chapter_mismatch_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Chapter 2'):
            native_patch.patch(ORIGINAL / 'CASTLE1.EXE', 2, ASSEMBLER)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('all_in_one', type=Path)
    parser.add_argument('assembler')
    args = parser.parse_args()
    ORIGINAL, ALL_IN_ONE, ASSEMBLER = args.original, args.all_in_one, args.assembler
    unittest.main(argv=[__file__], verbosity=2)
