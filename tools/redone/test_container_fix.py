from pathlib import Path
import os
import struct
import sys
import tempfile
import unittest

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK))
from ne_research import Executable
from ne_patch import relocate_segment
from container_fix import Image, apply_container_fix, heap_wrappers, save_fixes

VANILLA = Path(os.environ.get('COTW_VANILLA', 'private-inputs'))
HAVE_GAMES = all((VANILLA / f'CASTLE{part}.EXE').is_file() for part in (1, 2))
NEED_GAMES = 'Set COTW_VANILLA to a directory containing both clean Win16 executables'


def listing(code, origin):
    from capstone import CS_ARCH_X86, CS_MODE_16, Cs
    return [(i.address, i.mnemonic, i.op_str) for i in Cs(CS_ARCH_X86, CS_MODE_16).disasm(code, origin)]


class PayloadTests(unittest.TestCase):
    def test_heap_wrappers_decode_to_the_documented_listing(self):
        code, labels, selectors, imports = heap_wrappers(0x2000)
        lines = listing(code, 0x2000)
        self.assertEqual(lines[-1][1:], ('ret', '4'))
        self.assertEqual(code[labels['alloc'] - 0x2000 - 3:labels['alloc'] - 0x2000], bytes.fromhex('ca0600'))
        self.assertEqual(selectors, {})
        self.assertEqual(sorted(ordinal for _, ordinal in imports.values()), [5, 6, 8, 9, 10])
        for position in imports:
            self.assertEqual(code[position - 0x2001:position - 0x2001 + 5], b'\x9a\xff\xff\0\0')
        # Every jump lands on an instruction boundary inside the payload.
        starts = {address for address, _, _ in lines}
        for _, mnemonic, operand in lines:
            if mnemonic.startswith('j') or mnemonic == 'call':
                self.assertIn(int(operand, 16), starts)

    def test_save_fixes_return_to_the_expected_game_offsets(self):
        code, labels, selectors, imports = save_fixes(0x3000, 0x18a0, 0x1a09, 0x2421, (14, 0x66))
        lines = listing(code, 0x3000)
        targets = [int(operand, 16) for _, mnemonic, operand in lines if mnemonic == 'jmp']
        self.assertEqual(targets, [0x18a6, 0x18a4, 0x1a10, 0x1a0e, 0x2427])
        self.assertEqual(sorted(selectors.values()), [14, 14])
        self.assertEqual(imports, {})
        for position in selectors:
            self.assertEqual(code[position - 0x3000 - 3:position - 0x3000 + 2], b'\x9a\x66\x00\xff\xff')


@unittest.skipUnless(HAVE_GAMES, NEED_GAMES)
class ContainerFixTests(unittest.TestCase):
    def patched(self, part, tmp):
        source = Executable(VANILLA / f'CASTLE{part}.EXE')
        result, report = apply_container_fix(source.data)
        path = Path(tmp) / 'fixed.exe'
        path.write_bytes(result)
        return source, Executable(path), report

    def test_every_game_reallocation_goes_through_the_wrapper(self):
        for part in (1, 2):
            with self.subTest(part=part), tempfile.TemporaryDirectory() as tmp:
                source, fixed, report = self.patched(part, tmp)
                allocator, runtime = report['allocator'], report['runtime']
                before = [call for call in source.calls() if call[2] == ('KERNEL', 6)]
                after = [call for call in fixed.calls() if call[2] == ('KERNEL', 6)]
                self.assertEqual(len([call for call in before if call[0] != runtime]), report['realloc_calls'])
                # Only the C runtime and the wrapper itself still call KERNEL directly.
                self.assertEqual({call[0] for call in after}, {runtime, allocator})
                self.assertEqual(len([call for call in after if call[0] == allocator]), 1)
                wrapper = len(source.segments[allocator].data)
                moved = [call for call in fixed.calls() if call[2] == (allocator, wrapper)]
                self.assertEqual(len(moved), report['realloc_calls'])
                self.assertEqual(len([call for call in fixed.calls() if call[2] == ('KERNEL', 5)
                                      and call[0] == allocator]), 1)

    def test_only_code_in_the_patched_segments_changes(self):
        for part in (1, 2):
            with self.subTest(part=part), tempfile.TemporaryDirectory() as tmp:
                source, fixed, report = self.patched(part, tmp)
                self.assertEqual(list(source.resources()), list(fixed.resources()))
                for number, before in source.segments.items():
                    after = fixed.segments[number].data
                    if number in (report['allocator'], report['save']):
                        self.assertGreater(len(after), len(before.data))
                    else:
                        self.assertEqual(len(after), len(before.data))
                    changed = [i for i in range(len(before.data)) if before.data[i] != after[i]]
                    # Call operands and the three redirects only.
                    self.assertLessEqual(len(changed), 40, number)

    def test_refuses_an_executable_that_already_has_the_fix(self):
        fixed, _ = apply_container_fix((VANILLA / 'CASTLE1.EXE').read_bytes())
        with self.assertRaises(ValueError):
            apply_container_fix(fixed)

    def test_reuses_space_left_by_an_earlier_segment_copy(self):
        source = Executable(VANILLA / 'CASTLE2.EXE')
        code = [number for number in Image(source.data).code_segments()]
        large = max(code, key=lambda number: len(source.segments[number].data))
        small = min(code, key=lambda number: len(source.segments[number].data))
        first = relocate_segment(source.data, large, source.segments[large].data + b'\x90', {})
        shift = struct.unpack_from('<H', source.ne, 0x32)[0]
        padded = first.ljust(0x10000 << shift, b'\0')
        with self.assertRaisesRegex(ValueError, 'sector'):
            relocate_segment(padded, small, source.segments[small].data + b'\x90', {})
        result = relocate_segment(padded, small, source.segments[small].data + b'\x90', {}, reuse=True)
        self.assertEqual(len(result), len(padded))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'reused.exe'
            path.write_bytes(result)
            moved = Executable(path)
        self.assertEqual(moved.segments[small].data, source.segments[small].data + b'\x90')
        self.assertLess(moved.segments[small].file_offset, len(source.data))
        self.assertEqual(list(source.resources()), list(moved.resources()))
        for number in source.segments.keys() - {large, small}:
            self.assertEqual(source.segments[number], moved.segments[number])


if __name__ == '__main__':
    unittest.main()
