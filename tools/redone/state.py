"""Room for what the Redone mods remember about a hero, kept in every save.

The first 128 bytes of a save are a header the game fills with zeroes after its
36 used bytes. The state lives there, so saves keep their layout: older games
ignore it, older saves simply have none, and Part Two reads it from a
hero that comes from Part One."""

import re
import struct

import assembler
from container_fix import Image, redirect
from ne_patch import relocate_segment

MARKER = b'State 1\0'
SAVED, TOTAL = 0x5C, 0xC0          # bytes saved, bytes in memory
CLASSES, QUESTS = 0x00, 0x20       # where the mods keep their part


def pattern(text):
    return re.compile(b''.join(b'(..)' if t == '@@' else b'.' if t == '??' else re.escape(bytes.fromhex(t))
                               for t in text.split()), re.S)


def find(image, text, what, segment=None):
    """The one place with these bytes: (segment, offset, words at @@)."""
    hits = [(n, m) for n in ([segment] if segment else image.code_segments()) for m in pattern(text).finditer(image.body(n))]
    if len(hits) != 1:
        raise ValueError(f'Could not identify {what} ({len(hits)})')
    (number, match), = hits
    return number, match.start(), [struct.unpack('<H', g)[0] for g in match.groups()]


def assemble(source, piece, constants, nasm, includes=None):
    return assembler.assemble(source, constants, nasm, piece, includes)


# Part I and Part II: where the game keeps the map of the level and its size.
FIXED = {'MAP': (0xCE2, 0xCF2), 'ROWS': (0x480, 0x388), 'COLUMNS': (0x482, 0x38A)}


def install(executable, source, piece, segment, constants, hooks, calls, nasm, imports=(), extra=0, includes=None):
    """Add one piece to its segment and return the words at its start.

    hooks: (place, bytes there now) or None for a label only; calls: the segments of its far calls;
    imports: (module, ordinal) of its Windows calls."""
    image = Image(executable)
    part = 0 if image.count == 32 else 1
    for name, right in FIXED.items():
        if constants.get(name, right[part]) != right[part]:     # read from bytes another mod had changed
            raise ValueError(f'{source} {piece}: wrong address for {name}')
    body = bytearray(image.body(segment))
    code = assemble(source, piece, {'ORIGIN': len(body), **constants}, nasm, includes)
    words = struct.unpack_from(f'<{len(hooks) + len(calls) + len(imports) + extra}H', code)
    for hook, label in zip(hooks, words):
        if hook:
            redirect(body, hook[0], bytes.fromhex(hook[1]) if isinstance(hook[1], str) else hook[1], label)
    selectors = dict(zip(words[len(hooks):], calls))
    windows = dict(zip(words[len(hooks) + len(calls):], imports))
    return relocate_segment(bytes(executable), segment, bytes(body) + code, selectors, imports=windows, reuse=True), words


def grow_data(executable, size):
    """A larger data segment; the stack and the heap follow it."""
    data = bytearray(executable)
    ne = struct.unpack_from('<I', data, 0x3C)[0]
    word = lambda at: struct.unpack_from('<H', data, at)[0]
    number = word(ne + 0x0E)
    entry = ne + word(ne + 0x22) + 8 * (number - 1)
    allocated = word(entry + 6)
    if word(ne + 0x1A) != number or word(ne + 0x18) or allocated & 1 or allocated < word(entry + 2) or not word(entry + 4) & 1:
        raise ValueError('Unexpected data segment')
    if allocated + size + word(ne + 0x10) + word(ne + 0x12) > 0xF000:
        raise ValueError('The data segment is too large')
    struct.pack_into('<H', data, entry + 6, allocated + size)
    return bytes(data), allocated


def installed(executable):
    """Address and hook places when the state is already there, else None."""
    image = Image(executable)
    for n in image.code_segments():
        body = image.body(n)
        at = body.find(MARKER)
        if at >= 0:
            state, loaded, other, new = struct.unpack_from('<4H', body, at + len(MARKER))
            return {'state': state, 'loaded': (n, loaded), 'new': (other, new)}
    return None


def add_state(executable, nasm=('nasm',)):
    """Give the game its state once; any number of mods may ask for it."""
    known = installed(executable)
    if known:
        return executable, known
    image = Image(executable)
    saver, write, _ = find(image, '2b c0 50 50 50 57 9a ?? ?? ?? ?? 83 c4 08 57 b8 01 00 50 b9 80 00 51 8d 8e', 'writing a save')
    body = image.body(saver)
    write_header = struct.unpack_from('<h', body, write + 25)[0]
    _, read, (frame,) = find(image, 'ff 76 f2 b8 01 00 50 b9 80 00 51 8d 8e @@ 51 9a', 'reading a save', saver)
    read_header = frame - 0x10000
    _, icon, (flag, _) = find(image, '80 3e @@ 00 74 ?? b8 @@ 50 8d 86 ?? ?? 50 9a', "the hero's icon in a save", saver)
    if write < 0 or icon < read:
        raise ValueError('Unexpected save code')
    part = 1 if image.count == 32 else 2
    if part == 1:
        builder, coins, _ = find(image, 'b8 dc 05 99 52 50 2b c0 50 9a', 'the first coins')
        first, bank = 'b8dc05', 0
    else:
        builder, coins, (bank, _) = find(image, 'c7 06 @@ f8 24 c7 06 @@ 01 00 b8', 'the first coins')
        first = image.body(builder)[coins:coins + 6]
    executable, state = grow_data(executable, TOTAL)
    common = {'STATE': state, 'PART': part, 'BANK': bank}
    executable, words = install(executable, 'state', 'SAVE', saver,
                                {**common, 'WRITE_HEADER': write_header, 'READ_HEADER': read_header, 'ICON_FLAG': flag,
                                 'WRITE_RETURN': write + 5, 'READ_RETURN': icon + 5},
                                [(write, '2bc05050 50'.replace(' ', '')), (icon, body[icon:icon + 5])], [], nasm, extra=1)
    loaded = words[2]
    executable, words = install(executable, 'state', 'NEW', builder, {**common, 'NEW_RETURN': coins + (3 if part == 1 else 6)},
                                [(coins, first)], [], nasm, extra=1)
    body = Image(executable).body(saver)
    info = {'state': state, 'loaded': (saver, loaded), 'new': (builder, words[1])}
    executable = relocate_segment(executable, saver, body + MARKER + struct.pack('<4H', state, loaded, builder, words[1]), {}, reuse=True)
    return executable, info
