"""Write Win16 New Executable code segments without changing resources."""

import struct


def _word(buffer, offset):
    return struct.unpack_from('<H', buffer, offset)[0]


def relocate_segment(executable, number, contents, selectors, imports=None, reuse=False):
    """Append a replacement code segment and re-point its original table entry.

    Selector offsets refer to new far pointers in the appended code. An
    isolated selector fixup has a 0xffff chain tail in the on-disk bytes.
    With reuse, the segment goes into unused space left by earlier
    replacements when the file has grown past the reach of the sector field.
    """
    if executable[:2] != b'MZ':
        raise ValueError('Expected a DOS executable header')
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    if executable[ne:ne + 2] != b'NE':
        raise ValueError('Expected a Windows NE executable')
    count = _word(executable, ne + 0x1C)
    if not 1 <= number <= count:
        raise ValueError(f'Invalid segment number {number}')

    entry = ne + _word(executable, ne + 0x22) + 8 * (number - 1)
    sector, disk_size, flags, allocated = struct.unpack_from('<HHHH', executable, entry)
    if not sector or flags & 0x0009:
        raise ValueError('Expected an ordinary file-backed code segment')
    shift = _word(executable, ne + 0x32)
    old_start = sector << shift
    old_size = disk_size or 0x10000
    new_size = len(contents)
    if not old_size <= new_size <= 0x10000:
        raise ValueError('Replacement must retain the original segment and fit in 64 KiB')

    fixup_records = bytearray()
    if flags & 0x0100:
        records = old_start + old_size
        current_count = _word(executable, records)
        first = records + 2
        fixup_records.extend(executable[first:first + 8 * current_count])
        if len(fixup_records) != 8 * current_count:
            raise ValueError('Truncated original fixup table')
    for offset, target in sorted(selectors.items()):
        if not old_size <= offset <= new_size - 2 or not 1 <= target <= count:
            raise ValueError(f'Invalid new selector fixup {offset:#x} -> {target}')
        if contents[offset:offset + 2] != b'\xff\xff':
            raise ValueError(f'Selector fixup {offset:#x} must end its chain')
        fixup_records.extend(struct.pack('<BBHHH', 2, 0, offset, target, 0))
    module_count = _word(executable, ne + 0x1E)
    for offset, (module, ordinal) in sorted((imports or {}).items()):
        if not old_size <= offset <= new_size - 4 or not 1 <= module <= module_count or not 1 <= ordinal <= 0xFFFF:
            raise ValueError(f'Invalid new import fixup {offset:#x} -> {module}.{ordinal}')
        if contents[offset:offset + 4] != b'\xff\xff\0\0':
            raise ValueError(f'Import fixup {offset:#x} must use a single far-pointer chain entry')
        fixup_records.extend(struct.pack('<BBHHH', 3, 1, offset, module, ordinal))
    if fixup_records:
        flags |= 0x0100

    alignment = 1 << shift
    pad = (-len(executable)) % alignment
    new_sector = (len(executable) + pad) >> shift
    new_allocated = max(allocated or 0x10000, new_size)
    image = bytes(contents)
    if flags & 0x0100:
        image += struct.pack('<H', len(fixup_records) // 8) + bytes(fixup_records)

    if new_sector > 0xFFFF and reuse:
        try:
            start = unused_space(executable, len(image))
        except ValueError:
            try:
                executable = release_space(executable, len(image))
                start = unused_space(executable, len(image))
            except ValueError:
                return relocate_segment(widen(executable), number, contents, selectors, imports, reuse)
    result = bytearray(executable)
    if new_sector > 0xFFFF and reuse:
        result[start:start + len(image)] = image
        new_sector = start >> shift
    elif new_sector > 0xFFFF:
        raise ValueError('Appended segment would overflow the NE file sector field')
    else:
        result.extend(b'\0' * pad)
        result.extend(image)
    struct.pack_into('<HHHH', result, entry, new_sector, new_size & 0xFFFF, flags, new_allocated & 0xFFFF)
    return bytes(result)


def widen(executable, more=1):
    """Lay the file out again with larger units, so segments can lie anywhere in twice as many bytes.

    With more=0 the units stay as they are: this only drops space no longer used and puts the
    resources back in one row."""
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    shift = _word(executable, ne + 0x32) + more
    if shift > 6:
        raise ValueError('The program file is too large')
    old = shift - more
    table = ne + _word(executable, ne + 0x22)
    entries = [table + 8 * n for n in range(_word(executable, ne + 0x1C)) if _word(executable, table + 8 * n)]
    resources = resource_entries(executable)
    names = struct.unpack_from('<I', executable, ne + 0x2C)[0]
    head = max(ne + _word(executable, ne + 0x04) + _word(executable, ne + 0x06),
               names + _word(executable, ne + 0x20))
    first = min([_word(executable, e) << old for e in entries] + [start for _, start, _, _ in resources])
    if head > first:
        raise ValueError('Unexpected file layout')
    result = bytearray(executable[:first])

    def place(start, end, unit):
        result.extend(bytes(-len(result) % (1 << unit)))
        at = len(result)
        result.extend(executable[start:end])
        return at
    for entry in entries:
        sector, size, flags, _ = struct.unpack_from('<HHHH', executable, entry)
        start = sector << old
        end = start + (size or 0x10000)
        if flags & 0x0100:
            end += 2 + 8 * _word(executable, end)
        struct.pack_into('<H', result, entry, place(start, end, shift) >> shift)
    unit = _word(executable, ne + _word(executable, ne + 0x24))
    placed = {}
    for entry, start, end, _ in resources:
        if (start, end) not in placed:
            placed[start, end] = place(start, end, unit) >> unit
        if placed[start, end] > 0xFFFF:
            raise ValueError('The program file is too large')
        struct.pack_into('<H', result, entry, placed[start, end])
    result.extend(bytes(-len(result) % (1 << max(unit, shift))))
    struct.pack_into('<H', result, ne + 0x32, shift)
    result[ne + 0x37] &= 0xF7                         # the fast-load area described the old layout
    struct.pack_into('<HH', result, ne + 0x38, 0, 0)
    return bytes(result)


def used_ranges(executable):
    """File ranges an NE image still refers to: headers, segments, fixups and resources."""
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    shift = _word(executable, ne + 0x32)
    ranges = [(0, ne + _word(executable, ne + 0x04) + _word(executable, ne + 0x06))]
    names = struct.unpack_from('<I', executable, ne + 0x2C)[0]
    ranges.append((names, names + _word(executable, ne + 0x20)))
    fast_load = _word(executable, ne + 0x38) << shift
    ranges.append((fast_load, fast_load + (_word(executable, ne + 0x3A) << shift)))
    table = ne + _word(executable, ne + 0x22)
    for index in range(_word(executable, ne + 0x1C)):
        sector, size, flags, _ = struct.unpack_from('<HHHH', executable, table + 8 * index)
        if sector:
            end = (sector << shift) + (size or 0x10000)
            if flags & 0x0100:
                end += 2 + 8 * _word(executable, end)
            ranges.append((sector << shift, end))
    ranges.extend((start, end) for _, start, end, _ in resource_entries(executable))
    return sorted(ranges)


def resource_entries(executable):
    """List (table entry offset, file start, file end, flags) for every resource."""
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    resources = ne + _word(executable, ne + 0x24)
    entries = []
    if resources != ne + _word(executable, ne + 0x26):
        unit = _word(executable, resources)
        cursor = resources + 2
        while _word(executable, cursor):
            count = _word(executable, cursor + 2)
            cursor += 8
            for _ in range(count):
                offset, length, flags = struct.unpack_from('<HHH', executable, cursor)
                entries.append((cursor, offset << unit, (offset + length) << unit, flags))
                cursor += 12
    return entries


def release_space(executable, size):
    """Move load-on-call resources to the end of the file so a segment of `size` bytes fits.

    Resources have their own, wider offset unit, so they can sit past the last
    sector a segment entry can address. The smallest run of neighbouring
    resources that frees enough room is copied to the end and its table entries
    are pointed there. Preloaded resources and the fast-load area stay put.
    """
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    shift = _word(executable, ne + 0x32)
    alignment = 1 << shift
    unit = 1 << _word(executable, ne + _word(executable, ne + 0x24))
    fast_load = _word(executable, ne + 0x38) << shift
    fast_end = fast_load + (_word(executable, ne + 0x3A) << shift)
    movable = {(start, end): [] for _, start, end, flags in resource_entries(executable)
               if not flags & 0x0040 and (end <= fast_load or start >= fast_end)}
    for entry, start, end, _ in resource_entries(executable):
        if (start, end) in movable:
            movable[start, end].append(entry)
    ranges = sorted(set(used_ranges(executable)))
    best = None
    for first, span in enumerate(ranges):
        if span not in movable:
            continue
        before = max((end for _, end in ranges[:first]), default=0)
        hole = before + (-before) % alignment
        if hole >> shift > 0xFFFF:
            break
        moved = 0
        for last in range(first, len(ranges)):
            if ranges[last] not in movable:
                break
            moved += ranges[last][1] - ranges[last][0]
            limit = ranges[last + 1][0] if last + 1 < len(ranges) else len(executable)
            if limit - hole >= size:
                if best is None or moved < best[0]:
                    best = (moved, first, last)
                break
    if best is None:
        raise ValueError('No resources can be moved to make room for another segment copy')
    result = bytearray(executable)
    for start, end in ranges[best[1]:best[2] + 1]:
        result.extend(b'\0' * ((-len(result)) % unit))
        if len(result) // unit > 0xFFFF:
            raise ValueError('A moved resource would overflow the resource offset field')
        for entry in movable[start, end]:
            struct.pack_into('<H', result, entry, len(result) // unit)
        result.extend(executable[start:end])
    return bytes(result)


def unused_space(executable, size):
    """Smallest sector-aligned hole that holds `size` bytes and a segment entry can address."""
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    alignment = 1 << _word(executable, ne + 0x32)
    holes = []
    cursor = 0
    for start, end in used_ranges(executable):
        first = cursor + (-cursor) % alignment
        if start - first >= size and (first + size - 1) // alignment <= 0xFFFF:
            holes.append((start - first, first))
        cursor = max(cursor, end)
    if not holes:
        raise ValueError('No unused space is left for another segment copy')
    return min(holes)[1]


def drop_fast_load(executable):
    """Windows reads the fast-load area in one go, by the layout the linker made. Parts that moved or grew crash
    the loader (seen on Windows 3.1 with Bows alone), so a changed game must not claim to have one."""
    result = bytearray(executable)
    ne = struct.unpack_from('<I', result, 0x3C)[0]
    result[ne + 0x37] &= 0xF7
    struct.pack_into('<HH', result, ne + 0x38, 0, 0)
    return bytes(result)
