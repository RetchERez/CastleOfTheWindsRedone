"""New texts for the game's own text lookup, by number. Several mods can each add their own."""

import struct

from container_fix import Image
from ne_patch import relocate_segment

# the text lookup: mov di,[bp+8] / cmp di,300 / jb
LOOKUP = bytes.fromhex('81ff2c0172248bdfd1e3')
FIRST = 0x7000


def add_texts(executable, first, texts):
    """Text numbers first, first + 1, ... from FIRST up; the game finds them like its own."""
    if first < FIRST or not texts:
        raise ValueError('Text numbers of mods start at 0x7000')
    image = Image(executable)
    found = [n for n in image.code_segments() if image.body(n).count(LOOKUP) == 1]
    if len(found) != 1:
        raise ValueError('Could not identify the text lookup')
    segment, = found
    body = bytearray(image.body(segment))
    known = body.index(LOOKUP)
    site, start = known - 3, len(body)
    if body[site:site + 3] == bytes.fromhex('8b7e08'):
        before = known
    elif body[site] == 0xE9:                       # another mod's texts come after these
        before = (known + struct.unpack_from('<h', body, site + 1)[0]) & 0xFFFF
    else:
        raise ValueError('Unexpected text lookup code')
    done = body.index(bytes.fromhex('8bc65e5f4d4d8be51f5d4dca0400'), known)
    code = bytearray()
    code += bytes.fromhex('8b7e08')                                  # mov di,[bp+8]
    code += b'\x81\xff' + struct.pack('<H', first)                   # cmp di,first
    code += b'\x72\x06'                                              # jb  other
    code += b'\x81\xff' + struct.pack('<H', first + len(texts))      # cmp di,end
    code += b'\x72\x03'                                              # jb  mine
    code += b'\xe9' + struct.pack('<H', (before - (start + len(code) + 3)) & 0xFFFF)
    code += b'\x81\xef' + struct.pack('<H', first) + b'\xd1\xe7'     # sub di,first / shl di,1
    pointer = len(code) + 3
    code += b'\x2e\x8b\xb5\0\0'                                      # mov si,cs:[di+table]
    code += bytes.fromhex('8b7e06 1e07 fc 33c9 2eac aa 41 0ac0 75f8 8bf1')
    # mov di,[bp+6] / push ds / pop es / cld / xor cx,cx / next: lodsb cs / stosb / inc cx / or al,al / jnz / mov si,cx
    code += b'\xe9' + struct.pack('<H', (done - (start + len(code) + 3)) & 0xFFFF)
    if len(code) % 2:
        code += b'\x90'
    struct.pack_into('<H', code, pointer, start + len(code))
    at = start + len(code) + 2 * len(texts)
    table, words = b'', b''
    for text in texts:
        table += struct.pack('<H', at + len(words))
        words += text.encode('cp1252') + b'\0'
    if start + len(code) + len(table) + len(words) > 0xFF00:
        raise ValueError('The text segment is full')
    body[site:site + 3] = b'\xe9' + struct.pack('<H', (start - known) & 0xFFFF)
    return relocate_segment(bytes(executable), segment, bytes(body) + bytes(code) + table + words, {}, reuse=True)



def guard_texts(executable, count):
    """Call this after all mods. A text number the game does not have reads as "Unknown"; count is the size of its table.

    A save can still hold numbers of a mod after its option was removed. The lookup would read past
    the table and copy whatever is there, sometimes over the stack (seen with a spell of More Spells)."""
    image = Image(executable)
    segment, = [n for n in image.code_segments() if image.body(n).count(LOOKUP) == 1]
    body = bytearray(image.body(segment))
    site, start = body.index(LOOKUP) + 6, len(body)                  # mov bx,di / shl bx,1: numbers from 300 up
    done = body.index(bytes.fromhex('8bc65e5f4d4d8be51f5d4dca0400'), site)
    code = bytearray(b'\x81\xff' + struct.pack('<H', count) + b'\x73\x07')               # cmp di,count / jae missing
    code += bytes.fromhex('8bdfd1e3')
    code += b'\xe9' + struct.pack('<H', (site + 4 - (start + len(code) + 3)) & 0xFFFF)
    code += bytes.fromhex('8b7e06')                                                      # missing: mov di,[bp+6]
    text = b'Unknown\0'
    for n in range(0, len(text), 2):
        code += b'\xc7\x45' + bytes((n,)) + text[n:n + 2]                                # mov word [di+n],text
    code += b'\xbe' + struct.pack('<H', len(text))                                       # mov si,length with the 0
    code += b'\xe9' + struct.pack('<H', (done - (start + len(code) + 3)) & 0xFFFF)
    if len(code) % 2:
        code += b'\x90'
    body[site:site + 4] = b'\xe9' + struct.pack('<H', (start - site - 3) & 0xFFFF) + b'\x90'
    return relocate_segment(bytes(executable), segment, bytes(body) + bytes(code), {}, reuse=True)
