"""Write and apply BPS patches for the standalone packages."""

from struct import pack, unpack_from
from zlib import crc32

from apply_diabloloot import LITERAL
from make_patches import make_delta


def number(value):
    if value < 0:
        raise ValueError('Negative BPS integer')
    result = bytearray()
    while value >= 128:
        result.append(value & 127)
        value = (value >> 7) - 1
    result.append(value | 128)
    return result


def signed(value):
    return number(2 * abs(value) | (value < 0))


def make_patch(old, new, metadata):
    # The shared forward-delta builder requires a nonshrinking target. A
    # restore patch may shrink. Index only the source prefix in that case.
    # Every copy remains valid against the full original BPS source.
    delta = make_delta(old[:len(new)], new)
    range_count = unpack_from('<I', delta, 12)[0]
    result = bytearray(b'BPS1') + number(len(old)) + number(len(new)) + number(len(metadata))
    result.extend(metadata)
    index = 16
    source_cursor = written = 0
    for _ in range(range_count):
        source, length = unpack_from('<II', delta, index)
        index += 8
        operation = (length - 1) << 2
        if source == LITERAL:
            result.extend(number(operation | 1))
            result.extend(delta[index:index + length])
            index += length
        elif source == written:
            result.extend(number(operation))
        else:
            result.extend(number(operation | 2))
            result.extend(signed(source - source_cursor))
            source_cursor = source + length
        written += length
    assert index == len(delta) and written == len(new)
    result.extend(pack('<II', crc32(old), crc32(new)))
    result.extend(pack('<I', crc32(result)))
    return bytes(result)


def apply_patch(source, patch):
    if patch[:4] != b'BPS1' or len(patch) < 19:
        raise ValueError('Invalid BPS header')
    before, after, expected = unpack_from('<III', patch, len(patch) - 12)
    body_end = len(patch) - 12
    if before != crc32(source) or expected != crc32(patch[:-4]):
        raise ValueError('BPS input or patch checksum does not match')
    pos = 4

    def read_integer():
        nonlocal pos
        value, power = 0, 1
        for _ in range(10):
            if pos >= body_end:
                raise ValueError('Truncated BPS integer')
            digit = patch[pos]
            pos += 1
            value += (digit & 127) * power
            if digit & 128:
                return value
            power <<= 7
            value += power
        raise ValueError('Overlong BPS integer')

    source_size, target_size, metadata_size = (read_integer() for _ in range(3))
    if source_size != len(source) or target_size > 4_000_000:
        raise ValueError('Unexpected BPS source or target size')
    pos += metadata_size
    source_cursor = target_cursor = 0
    target = bytearray()
    while pos < body_end:
        action = read_integer()
        mode, count = action & 3, (action >> 2) + 1
        if count + len(target) > target_size:
            raise ValueError('BPS action would overrun target')
        if mode == 0:
            start = len(target)
            if start + count > len(source):
                raise ValueError('BPS source read would overrun input')
            target.extend(source[start:start + count])
        elif mode == 1:
            if pos + count > body_end:
                raise ValueError('Truncated BPS literal')
            target.extend(patch[pos:pos + count])
            pos += count
        else:
            encoded = read_integer()
            displacement = -(encoded >> 1) if encoded & 1 else encoded >> 1
            if mode == 2:
                source_cursor += displacement
                if source_cursor < 0 or source_cursor + count > len(source):
                    raise ValueError('BPS source copy would overrun input')
                target.extend(source[source_cursor:source_cursor + count])
                source_cursor += count
            else:
                target_cursor += displacement
                if not 0 <= target_cursor < len(target):
                    raise ValueError('BPS target copy is outside its written range')
                for _ in range(count):
                    target.append(target[target_cursor])
                    target_cursor += 1
    if pos != body_end or len(target) != target_size or crc32(target) != after:
        raise ValueError('BPS target checksum does not match')
    return bytes(target)
