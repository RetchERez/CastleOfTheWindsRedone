"""Attach numeric Win16 events to the game's native multimedia module."""

from argparse import ArgumentParser
from hashlib import sha256
import os
from pathlib import Path
import struct
from subprocess import run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[2]
sys.path[:0] = [str(TOOLS / 'redone'), str(TOOLS)]
from build import redirect
from ne_patch import relocate_segment
from ne_research import Executable, word

SUPPORTED = {
    1: {
        'e90d202717882449196cc087bc2231d2c94a17a553c4b5dfa4c91ed4c718c3b0',
        'd1966843fe93644f81f2d9fbee6268c6e90dd025c638646e3651316a2145a5b5',
        '69c27427a596178868b67ab922cbd834210756b97c3b4f7f166da86335e5a046',
        '6f06d975ae2a2893612e38e4a82d8206f5f97ec8f0326299a256471008a65abd',
        '7378a3eec4b9dbae6c84a7d0ef37adc28610fbb55e6a5ff7f32a7ea35d8406b0',
        'fdab92519dfcdf14116f963757d4f30c78f1d664f0668526d433d450fd44d9b1',
        '8bb4721a1a42788dc10e0a5e00288140e36e0d5c0195524e71bf928be34ed2e9',
        'c0490a82567cfa74793968d527781c3f56e0ebe167e31b4302fc88ac1fa2b580',
        'eecf929842df68487d79e5952285302947b9afa9b3feca5bfdebc28621ecca1f',
        'b61cc8c3841a2d55b9581ab010c8c7288b524822c31af6269dd67d5a96f8ed0a',
    },
    2: {
        'a056ac0947c967a26e6c5ece67893b7f6562611ef08736f87ab1d96c2d05da2e',
        'ebbc6b68e54c01b6e2829125bdcdfa2f3f2ed5aeb8e7f91d53af8fda8ac2dee7',
        '1561a217ac0fb3abddf4aaccff716c9c7a84de21add2ef6f94e11b26435ea4e9',
        '4f9023b2c672bce637b8802f1dc6f41f7373a64ed43859f3bf82b1e3450ad046',
        '727408389534ae8f51e3462930fd054c0f2faceefe30f05d8f88f67ebb3d9e43',
        '2573e4619e873827259b3251c710fa4f8e6fcd0ec7a5e06f31c4f9e66f947b0e',
        'afe013bc6c7df2c73e9e43c325c5c66236b7507238157d32ac03cb6a35e5cd6a',
        '9fa3796e51d3a969626f131b5418ebacdd58cd55366d20091da3ecdb254a23b5',
        'ad16a4398c6bdaf907f083514d62796ee62c482b72b4d0dd118d1823af6153ff',
        '70d744eff88d7c6982295197a0d6446a22bcde2aed43daad8a3c847c93fb54a0',
    },
}
TITLE_SITE = 0x9c
STARTUP_ARGUMENTS = {1: 0x8d8, 2: 0x8e4}
INSTANCE_HANDLES = {1: 0x866, 2: 0x872}

# Segment, native instruction boundary, exact displaced bytes, relay event,
# event argument (a source address, frame offset, or fixed detail, depending on
# the event). Each supported executable is checked before redirecting.
EVENT_SITES = {
    1: ((11, 0x657, '5e5f4d4d', 3, 0x96),
        (23, 0x1687, '8dbee6fe', 4, 0x96),
        (22, 0x312, '8bc6d1e6', 5, 0),
        (22, 0x485, 'c7062a030000', 5, 0x830),
        (9, 0x2f3, 'f6440108', 6, 0x96),
        (13, 0x0f, '8b7e08', 7, 0),
        (9, 0x1277, '80640af7', 12, 0),
        (9, 0x1538, '837c0200', 8, 0),
        (10, 0x10fd, '50b80100', 13, 12),
        (10, 0x11b2, '50b80100', 13, 8),
        (12, 0x1523, 'b8040050', 10, 0x4cfc),
        (12, 0x1615, 'b8040050', 10, 0x4cfc),
        (17, 0x130e, 'b8040050', 10, 0x4cfc),
        (17, 0x1712, 'b8040050', 10, 0x4cfc),
        (19, 0x26a7, 'b8040050', 10, 0x4cfc),
        (18, 0x1d9a, '800eb74e01', 11, 0),
        (9, 0x1c6, 'ff76f6ff76f4', 14, 1),
        (9, 0x8df, '5657b80100', 14, 1),
        (9, 0xa79, '56ff7606', 14, 2),
        (9, 0xb98, 'ff7608ff7606', 22, 0),
        (9, 0xbe, 'c746f23200', 14, 3),
        (8, 0xbea, '568d86f0fe', 14, 4),
        (8, 0xc60, '568d86f0fe', 14, 7),
        (8, 0xcbe, '568d86f0fe', 14, 7),
        (8, 0xd35, '568d86f0fe', 14, 7),
        (5, 0x132d, '8b1e8c4d', 14, 5),
        (5, 0x16eb, '8b1e8c4d', 14, 5),
        (5, 0x170d, '837ee800', 17, 6),
        (5, 0x16d8, '8b46d00b46ce', 18, 0),
        (6, 0x311, '57b80200', 21, 0),
        (12, 0x1459, '2bc050', 14, 11),
        (14, 0x1716, 'ff76f6', 23, 0),
        (18, 0x218b, '807efb05', 24, 0),
        (19, 0x26a1, '3936fc4c', 25, 0x4cfc),
        (9, 0x12d1, 'b8dd0250', 14, 8),
        (9, 0x12e2, '0bc07446', 15, 0),
        (18, 0x1c21, '8b4e088b5606', 20, 1),
        (18, 0x1d88, '3d0f00', 20, 0)),
    2: ((8, 0x997, '5e5f4d4d', 3, 0x96),
        (20, 0x17d3, '8dbee4fe', 4, 0x96),
        (19, 0x312, '8bc6d1e6', 5, 0),
        (19, 0x485, 'c70638020000', 5, 0x74e),
        (6, 0x316, 'f6440108', 6, 0x96),
        (10, 0x0f, '8b7e08', 7, 0),
        (6, 0x129b, '80640af7', 12, 0),
        (6, 0x155c, '837c0200', 8, 0),
        (7, 0x103d, '50b80100', 13, 12),
        (7, 0x10f2, '50b80100', 13, 8),
        (9, 0x1521, 'b8040050', 10, 0x4e02),
        (9, 0x1613, 'b8040050', 10, 0x4e02),
        (14, 0x1214, 'b8040050', 10, 0x4e02),
        (14, 0x1618, 'b8040050', 10, 0x4e02),
        (16, 0x4867, 'b8040050', 10, 0x4e02),
        (15, 0x1e77, '800e204e02', 11, 0),
        (6, 0x1c6, 'ff76f6ff76f4', 14, 1),
        (6, 0x903, '5657b80100', 14, 1),
        (6, 0xa9d, '56ff7606', 14, 2),
        (6, 0xbbc, 'ff7608ff7606', 22, 0),
        (6, 0xbe, 'c746f23200', 14, 3),
        (5, 0xbea, '568d86f0fe', 14, 4),
        (5, 0xc60, '568d86f0fe', 14, 7),
        (5, 0xcbe, '568d86f0fe', 14, 7),
        (5, 0xd35, '568d86f0fe', 14, 7),
        (26, 0x132b, '8b1e924e', 14, 5),
        (26, 0x16e9, '8b1e924e', 14, 5),
        (26, 0x170b, '837ee800', 17, 6),
        (26, 0x16d6, '8b46d00b46ce', 18, 0),
        (27, 0x311, '57b80200', 21, 0),
        (9, 0x1457, '2bc050', 14, 11),
        (11, 0x172c, 'ff76f6', 23, 0),
        (15, 0x2239, '807efb05', 24, 0),
        (16, 0x4861, '3936024e', 25, 0x4e02),
        (6, 0x12f5, 'b8dd0250', 14, 8),
        (6, 0x1306, '0bc07446', 15, 0),
        (15, 0x1cf1, '8b4e088b5606', 20, 2),
        (15, 0x1e58, '3d1a00', 20, 0)),
}

# Event 15 displaces the native hit test and its relative miss branch.
# The bridge reassembles the original target from the source displacement.


def assemble(chapter, origin, mode, assembler, site=0, original=b'', event=0, field=0):
    with TemporaryDirectory(dir=HERE) as stage:
        destination = Path(stage) / 'bridge.bin'
        options = {'ORIGIN': origin, 'CHAPTER': chapter, 'MODE': mode,
                   'TITLE_SITE': TITLE_SITE, 'STARTUP_ARGUMENT': STARTUP_ARGUMENTS[chapter],
                   'INSTANCE_HANDLE': INSTANCE_HANDLES[chapter],
                   'SITE': site, 'OVERWRITTEN_SIZE': len(original),
                   'OVERWRITTEN': ','.join(map(str, original)) or '0',
                   'EVENT': event, 'FIELD': field,
                   'BRANCH_TARGET': site + 4 + (original[3] if event == 15 else 0)}
        command = [*assembler, '-f', 'bin', '-w+error']
        command += [f'-D{name}={value}' for name, value in options.items()]
        run([*command, '-o', destination.relative_to(HERE).as_posix(), 'bridge.asm'], cwd=HERE, check=True)
        data = destination.read_bytes()
    targets = [('USER', 50), ('USER', 110)]
    if mode == 1:
        targets += [('KERNEL', ordinal) for ordinal in (47, 49, 85, 81, 95)]
    elif mode == 2:
        targets.append(('USER', 104))
    elif mode == 4:
        targets = [('USER', 6), ('KERNEL', 47), ('KERNEL', 96)]
    entry, *fixups = struct.unpack_from('<' + 'H' * (1 + len(targets)), data)
    return data, entry, dict(zip(fixups, targets, strict=True))


def trailing_resources(exe):
    data = exe.data
    shift = word(data, exe.resource_table)
    cursor = exe.resource_table + 2
    resources = []
    while word(data, cursor):
        count = word(data, cursor + 2)
        cursor += 8
        for offset in range(cursor, cursor + 12 * count, 12):
            start, blocks = struct.unpack_from('<HH', data, offset)
            resources.append((start << shift, (start + blocks) << shift, offset))
        cursor += 12 * count
    resources.sort()
    if not resources:
        raise ValueError('No original NE resources were found')
    first = resources[0][0]
    if resources[-1][1] != len(data) or any(a[1] != b[0] for a, b in zip(resources, resources[1:])):
        raise ValueError('Large executable must have a contiguous trailing resource block')
    for segment in exe.segments.values():
        end = segment.file_offset + len(segment.data)
        if segment.flags & 0x0100:
            end += 2 + 8 * word(data, end)
        if end > first:
            raise ValueError('Executable segment overlaps the trailing resources')
    header = struct.unpack_from('<I', data, 0x3c)[0]
    nonresident_end = struct.unpack_from('<I', data, header + 0x2c)[0] + word(exe.ne, 0x20)
    fastload_end = (word(exe.ne, 0x38) + word(exe.ne, 0x3a)) << word(exe.ne, 0x32)
    if max(nonresident_end, fastload_end) > first:
        raise ValueError('Executable table overlaps the trailing resources')
    return first, shift, resources


def change_call_fixup(image, segment, module, ordinal, entry):
    table = segment.file_offset + len(segment.data)
    records = range(table + 2, table + 2 + 8 * word(image, table), 8)
    match, = [offset for offset in records
             if (image[offset:offset + 2] == b'\x03\x01'
                 and struct.unpack_from('<HH', image, offset + 4) == (module, ordinal))]
    image[match + 1] = 0
    struct.pack_into('<HH', image, match + 4, segment.index, entry)


def compact_relocated_segments(exe, image, selected, resource_start):
    """Reuse only abandoned segment bodies when the 16-bit NE sector range fills."""
    header = struct.unpack_from('<I', image, 0x3c)[0]
    table = header + word(exe.ne, 0x22)
    alignment = 1 << word(exe.ne, 0x32)
    result = bytearray(image[:resource_start])
    vacant = []
    relocated = []
    for number in sorted(selected):
        old = exe.segments[number]
        old_end = old.file_offset + len(old.data)
        if old.flags & 0x100:
            old_end += 2 + 8 * word(exe.data, old_end)
        vacant.append((old.file_offset, old_end))
        row = table + 8 * (number - 1)
        sector, length, flags = struct.unpack_from('<HHH', image, row)
        begin = sector * alignment
        end = begin + (length or 65536)
        if flags & 0x100:
            end += 2 + 8 * word(image, end)
        relocated.append((row, image[begin:end]))
    for row, data in sorted(relocated, key=lambda pair: len(pair[1]), reverse=True):
        for index, (begin, end) in enumerate(vacant):
            if begin + len(data) <= end:
                result[begin:begin + len(data)] = data
                vacant[index] = ((begin + len(data) + alignment - 1) & -alignment, end)
                break
        else:
            result.extend(bytes((-len(result)) % alignment))
            begin = len(result)
            result.extend(data)
        struct.pack_into('<H', result, row, begin // alignment)
    return result


def patch(source, chapter, assembler):
    exe = Executable(source)
    if sha256(exe.data).hexdigest() not in SUPPORTED[chapter]:
        raise ValueError(f'Chapter {chapter} requires an audited original or All-in-One executable')
    if isinstance(assembler, str):
        assembler = ['wsl', '-d', 'Ubuntu', '--', assembler] if os.name == 'nt' and assembler.startswith('/') else [assembler]
    module = exe.imports.index('USER')
    beeps = [(segment, offset) for segment, offset, target in exe.calls() if target == ('USER', 104)]
    if len(beeps) != 5 or len(set(number for number, _ in beeps)) != 5:
        raise ValueError('Native MessageBeep call sites do not match this chapter')
    quits = [(segment, offset) for segment, offset, target in exe.calls() if target == ('USER', 6)]
    if quits != [(1, 0x2f7)]:
        raise ValueError('Native PostQuitMessage call site does not match this chapter')
    alignment = 1 << word(exe.ne, 0x32)
    tail = None
    if (len(exe.data) + 70000 + alignment - 1) // alignment > 0xffff:
        tail = trailing_resources(exe)
    image = exe.data[:tail[0]] if tail else exe.data
    selected = {1, 3, *(number for number, _ in beeps), *(number for number, *_ in EVENT_SITES[chapter])}
    for number in sorted(selected):
        segment = exe.segments[number]
        code = bytearray(segment.data)
        imports = {}

        def append(mode, site=0, original=b'', event=0, field=0):
            payload, entry, targets = assemble(chapter,len(code),mode,assembler,site,original,event,field)
            code.extend(payload)
            imports.update({offset: (exe.imports.index(name), ordinal)
                            for offset, (name, ordinal) in targets.items()})
            return entry

        if number == 3:
            expected = struct.pack('<HH', 0x36ff, STARTUP_ARGUMENTS[chapter])
            redirect(code, TITLE_SITE, expected, append(1))
        if any(number == where for where, _ in beeps):
            existing = bytearray(image)
            change_call_fixup(existing, segment, module, 104, append(2))
            image = bytes(existing)
        if number == 1:
            existing = bytearray(image)
            change_call_fixup(existing, segment, module, 6, append(4))
            image = bytes(existing)
        for where, site, overwritten, event, field in EVENT_SITES[chapter]:
            if where == number:
                expected = bytes.fromhex(overwritten)
                if any(site <= offset < site+len(expected) for offset in segment.relocations):
                    raise ValueError('Audio event hook would overwrite a native relocation')
                redirect(code, site, expected, append(3,site,expected,event,field))
        image = relocate_segment(image, number, bytes(code), {}, imports)
    result = bytearray(image)
    if tail:
        start, resource_shift, records = tail
        room = (0xffff << resource_shift) - records[-1][0]
        if len(image) - start > room:
            result = compact_relocated_segments(exe, image, selected, start)
        result.extend(bytes((-len(result)) % (1 << resource_shift)))
        delta = (len(result) - start) >> resource_shift
        for _, _, record in records:
            struct.pack_into('<H', result, record, word(result, record) + delta)
        result.extend(exe.data[start:])
    # The original fast-load block no longer contains all preloaded code.
    # Let Windows 3.1 use the updated individual segment table instead.
    header = struct.unpack_from('<I', result, 0x3c)[0]
    result[header + 0x37] &= ~0x08
    struct.pack_into('<HH', result, header + 0x38, 0, 0)
    return bytes(result)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('chapter', type=int, choices=(1, 2))
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--assembler', default='nasm')
    args = parser.parse_args()
    payload = patch(args.source, args.chapter, args.assembler)
    with args.destination.open('xb') as output:
        output.write(payload)
    print(f'{args.destination.name} SHA-256 {sha256(payload).hexdigest()}')
