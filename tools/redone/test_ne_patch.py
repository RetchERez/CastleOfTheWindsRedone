from pathlib import Path
import os
import struct
import sys
import tempfile
import unittest

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK))
from ne_research import Executable
from ne_patch import relocate_segment, release_space, resource_entries, unused_space

VANILLA = Path(os.environ.get('COTW_VANILLA', 'private-inputs'))

@unittest.skipUnless(all((VANILLA / f'CASTLE{part}.EXE').is_file() for part in (1, 2)),
                     'Set COTW_VANILLA to a directory containing both clean Win16 executables')
class RelocationTests(unittest.TestCase):
    def test_added_import_resolves_to_the_original_kernel_module(self):
        source = Executable(VANILLA / 'CASTLE1.EXE')
        with tempfile.TemporaryDirectory() as tmp:
            segment = source.segments[18]
            start = len(segment.data)
            binary = relocate_segment(source.data, 18, segment.data + b'\x9a\xff\xff\0\0\xcb',
                                      {}, {start + 1: (1, 5)})
            path = Path(tmp) / 'import.exe'
            path.write_bytes(binary)
            patched = Executable(path)
            self.assertIn((18, start, ('KERNEL', 5)), patched.calls())

    def test_expanded_segment_preserves_loader_fixups_and_other_segments(self):
        for part, number, target in ((1, 20, 12), (2, 17, 9)):
            with self.subTest(part=part), tempfile.TemporaryDirectory() as tmp:
                source = Executable(VANILLA / f'CASTLE{part}.EXE')
                before = source.segments[number]
                # A new far call uses a selector relocation at operand byte 3.
                patch_pos = len(before.data)
                expanded = before.data + bytes.fromhex('9a1403ffffcb')
                result = relocate_segment(source.data, number, expanded, {patch_pos + 3: target})
                result_path = Path(tmp) / 'patched.exe'
                result_path.write_bytes(result)
                patched = Executable(result_path)
                after = patched.segments[number]
                self.assertEqual(after.data, expanded)
                self.assertGreaterEqual(after.allocation, len(expanded))
                self.assertGreaterEqual(after.file_offset, len(source.data))
                self.assertEqual(after.relocations, {**before.relocations, patch_pos + 3: (2, (target, 0))})
                self.assertIn((number, patch_pos, (target, 0x314)), patched.calls())
                self.assertEqual(list(source.resources()), list(patched.resources()))
                for other in source.segments.keys() - {number}:
                    self.assertEqual(source.segments[other], patched.segments[other])

    def test_refuses_a_segment_base_that_overflows_the_file_sector_field(self):
        source = Executable(VANILLA / 'CASTLE2.EXE')
        alignment = struct.unpack_from('<H', source.ne, 0x32)[0]
        padded = source.data.ljust(0x10000 << alignment, b'\0')
        with self.assertRaisesRegex(ValueError, 'sector'):
            relocate_segment(padded, 17, source.segments[17].data, {})


def small_image(resource_flags=(0x1C10, 0x1C10)):
    """A file with one segment and two resources packed up to the last byte a segment entry can address."""
    ne = 0x40
    image = bytearray(0x10000)
    image[:2] = b'MZ'
    struct.pack_into('<I', image, 0x3C, ne)
    image[ne:ne + 2] = b'NE'
    segments, resources = 0x40, 0x48
    names = resources + 2 + 8 + 24 + 2
    struct.pack_into('<HH', image, ne + 0x04, names, 0)             # entry table
    struct.pack_into('<H', image, ne + 0x1C, 1)                     # one segment
    struct.pack_into('<HHHH', image, ne + 0x22, segments, resources, names, names)
    struct.pack_into('<I', image, ne + 0x2C, ne + names)            # non-resident names
    struct.pack_into('<H', image, ne + 0x32, 0)                     # segments are addressed in bytes
    struct.pack_into('<HHHH', image, ne + segments, 0x200, 0x100, 0, 0x100)
    table = ne + resources
    struct.pack_into('<HHHI', image, table, 4, 0x8002, 2, 0)
    for index, (start, end) in enumerate(((0x300, 0x8000), (0x8000, 0x10000))):
        struct.pack_into('<HHHHHH', image, table + 10 + 12 * index, start >> 4, (end - start) >> 4,
                         resource_flags[index], 0x8001 + index, 0, 0)
        image[start:end] = bytes((index + 1) * 16 + value % 13 for value in range(end - start))
    image[0x200:0x300] = bytes(range(256))
    return bytes(image)


class ReleaseSpaceTests(unittest.TestCase):
    def read(self, image):
        return [image[start:end] for _, start, end, _ in resource_entries(image)]

    def test_moves_a_resource_to_the_end_when_no_space_is_left(self):
        image = small_image()
        contents = image[0x200:0x300] + b'\x90' * 0x100
        with self.assertRaisesRegex(ValueError, 'sector'):
            relocate_segment(image, 1, contents, {})
        with self.assertRaisesRegex(ValueError, 'No unused space'):
            unused_space(image, len(contents))
        result = relocate_segment(image, 1, contents, {}, reuse=True)
        sector, size = struct.unpack_from('<HH', result, 0x40 + 0x40)
        self.assertEqual(result[sector:sector + size], contents)
        self.assertEqual(self.read(result), self.read(image))
        moved = [entry for entry, before in zip(resource_entries(result), resource_entries(image)) if entry != before]
        self.assertEqual(len(moved), 1)
        self.assertGreaterEqual(moved[0][1], len(image))

    def test_leaves_preloaded_resources_in_place(self):
        image = small_image((0x1C50, 0x1C10))
        result = release_space(image, 0x400)
        self.assertEqual(resource_entries(result)[0], resource_entries(image)[0])
        self.assertGreaterEqual(resource_entries(result)[1][1], len(image))
        with self.assertRaisesRegex(ValueError, 'No resources can be moved'):
            release_space(small_image((0x1C50, 0x1C50)), 0x400)


if __name__ == '__main__':
    unittest.main()
