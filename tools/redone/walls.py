"""Consistent walls: brick in the fortress and castle, rock in the mine, also past the map edge and in the map window."""

import random
import struct

import assembler
from container_fix import Image, unique
from ne_patch import relocate_segment, resource_entries

MARKER = b'Walls 2.0\0'
DIB = struct.pack('<Iii', 40, 32, 32)
CAVES = {1: (2, 7), 2: (0, 0)}      # the mine is entries 2-6 of Part I's level list; Part II has no caves


def rock(seed=11, size=64, cells=34):
    """A seamless 64 x 64 dark stone face with black cracks."""
    r = random.Random(seed)
    points = []
    while len(points) < cells:
        p = (r.random() * size, r.random() * size)
        if all(min(abs(p[0] - q[0]), size - abs(p[0] - q[0])) ** 2 +
               (1.5 * min(abs(p[1] - q[1]), size - abs(p[1] - q[1]))) ** 2 > 105 for q in points):
            points.append(p)

    def owner(x, y):
        def far(p):
            dx, dy = abs(x % size - p[0]), abs(y % size - p[1])
            return min(dx, size - dx) ** 2 + (1.5 * min(dy, size - dy)) ** 2
        return min(range(cells), key=lambda i: far(points[i]))

    own = [[owner(x, y) for x in range(size)] for y in range(size)]
    face = [[0 if own[y][x] != own[y][(x + 1) % size] or own[y][x] != own[(y + 1) % size][x] else 7
             for x in range(size)] for y in range(size)]
    for px, py in points:            # a few short chips so large walls do not look flat
        if r.random() < 0.6:
            x, y = int(px + r.randint(-3, 2)), int(py + r.randint(-2, 2))
            for k in range(r.randint(2, 4)):
                face[(y + (k > 1)) % size][(x + k) % size] = 0
    return face


def tile(face, column, row, header):
    out = bytearray(header)
    for y in range(31, -1, -1):
        line = face[32 * row + y][32 * column:32 * column + 32]
        out += bytes(line[x] << 4 | line[x + 1] for x in range(0, 32, 2))
    return bytes(out)


def strip(upper, lower):
    """The rock as one picture of 512 x 64 pixels, bottom line first."""
    header = bytearray(upper[0][:104])
    struct.pack_into('<2i', header, 4, 512, 64)
    struct.pack_into('<I', header, 20, 16384)
    return bytes(header) + b''.join(tiles[n % 2][104 + 16 * row:120 + 16 * row]
                                    for tiles in (lower, upper) for row in range(32) for n in range(16))


def bitmaps(executable, first, last):
    """RT_BITMAP bodies by number."""
    found = {}
    for entry, start, _, _ in resource_entries(executable):
        found.setdefault(struct.unpack_from('<H', executable, entry + 6)[0] & 0x7FFF, []).append(start)
    result = []
    for number in range(first, last + 1):
        starts = [s for s in found.get(number, []) if executable[s:s + 12] == DIB]
        if len(starts) != 1:
            raise ValueError(f'Could not identify diagonal wall picture {number}')
        body = executable[starts[0] + 104:starts[0] + 616]
        result.append(bytes((1 if v >> 4 in (7, 8) else v >> 4) << 4 | (1 if v & 15 in (7, 8) else v & 15) for v in body))
    return result


def assemble(constants, nasm):
    return assembler.assemble('walls', constants, nasm)


def apply_walls(executable, nasm=('nasm',)):
    image = Image(executable)
    if any(MARKER in image.body(n) for n in image.code_segments()):
        raise ValueError('The wall fix is already installed')
    hits = [n for n in image.code_segments() if b'\x69\x46\xf6\xc9\x61' in image.body(n)]
    if len(hits) != 1:
        raise ValueError('The wall fix needs Graphics Overhaul')
    painter, = hits
    body = bytearray(image.body(painter))
    old = body.rfind(b'\x81\x7e\x02', 0, body.find(b'\x69\x46\xf6\xc9\x61'))
    known = struct.unpack_from('<H', body, old + 3)[0]
    part = {0x805: 1, 0x83B: 2}[known]
    first = body.find(DIB, old)
    materials = first - 20
    if struct.unpack_from('<H', body, materials)[0] != first:
        raise ValueError('Unexpected wall pictures')

    # jmp sites left by Graphics Overhaul, then the call that draws a diagonal wall
    def jumps_to(target):
        found = [p for p in range(0x700, 0xC00) if body[p] == 0xE9 and
                 (p + 3 + struct.unpack_from('<h', body, p + 1)[0]) & 0xFFFF == target]
        if len(found) != 1:
            raise ValueError('Could not identify a wall drawing call')
        return found[0]
    row = jumps_to(old)
    cell = jumps_to(old + body[old:old + 0x60].index(bytes.fromhex('538b5e0e')))
    pattern = bytes.fromhex('ff760cff7608ff7606500ee8')
    diagonal = unique(bytes(body), pattern, 'the diagonal wall drawing')
    outside = unique(bytes(body), bytes.fromhex('ff76f6ff76eaff76e40ee8'), 'the area outside the map') + 13
    scroll = struct.unpack_from('<H', body, body.index(b'\x03\x1e', old) + 2)[0]
    brushes = struct.unpack_from('<H', body, body.index(b'\x3b\x1e', old) + 2)[0] - 2
    colors = struct.unpack_from('<H', body, body.index(b'\x83\x3e', old) + 2)[0]

    unseen = struct.unpack_from('<H', body, outside - 0x75 + bytes(body[outside - 0x75:outside]).index(b'\xff\x36') + 2)[0]
    width = struct.unpack_from('<H', body, unique(bytes(body), bytes.fromhex('1bc923c10306'), 'the map width') + 6)[0]
    grid = body.index(bytes.fromhex('f6470102'), outside - 0xB0)
    grid = struct.unpack_from('<H', body, body.rindex(b'\x05', 0, grid - 8) + 1)[0]

    header = bytes(body[first:first + 104])
    face = rock()
    art = b''.join(tile(face, c, r, header) for r in (0, 1) for c in (0, 1))
    art += b''.join(bitmaps(executable, 19, 26))
    art += strip([art[0:616], art[616:1232]], [art[1232:1848], art[1848:2464]])
    begin, end = CAVES[part]
    constants = {
        'ORIGIN': len(body), 'DISCOVERED_RUN_RETURN': known, 'OUTSIDE_RUN_RETURN': outside,
        'ROW_FILL_SITE': row, 'ROW_FILL_RETURN': row + 16, 'CELL_FILL_SITE': cell, 'CELL_FILL_RETURN': cell + 14,
        'DIAGONAL_SITE': diagonal, 'DIAGONAL_RETURN': diagonal + len(pattern) + 2,
        'SCROLL_ROW': scroll, 'BRUSHES': brushes, 'DEVICE_COLORS': colors, 'LEVEL': 0x96,
        'UNSEEN': unseen, 'WIDTH': width, 'HEIGHT': width - 2, 'MAP': grid,
        'CAVE_FIRST': begin, 'CAVE_END': end, 'MATERIALS': materials, 'cave': len(body) + 1024, 'diagonals': len(body) + 4096, 'strips': len(body) + 8192,
    }
    size = len(assemble(constants, nasm))
    constants['cave'] = len(body) + size
    constants['diagonals'] = constants['cave'] + 4 * 616
    constants['strips'] = constants['diagonals'] + 8 * 512
    code = assemble(constants, nasm)
    if len(code) != size:
        raise ValueError('The wall code changed size between passes')
    entries = struct.unpack_from('<24H', code)
    for site, expected, target in ((row, b'\xe9', entries[0]), (cell, b'\xe9', entries[1]),
                                   (diagonal, b'\xff\x76\x0c', entries[2])):
        if not body[site:].startswith(expected):
            raise ValueError('Unexpected code at a wall drawing call')
        body[site:site + 3] = b'\xe9' + struct.pack('<H', (target - site - 3) & 0xFFFF)
    gdi = module_index(executable, b'GDI')
    user = module_index(executable, b'USER')
    calls = ((gdi, 439), (gdi, 104), (gdi, 439), (gdi, 81), (gdi, 439), (gdi, 48), (gdi, 60),
             (gdi, 9), (gdi, 1), (user, 81), (gdi, 1), (gdi, 9), (gdi, 69), (gdi, 69),
             (gdi, 30), (gdi, 99), (gdi, 3), (gdi, 11), (gdi, 13), (gdi, 39), (user, 81))
    imports = dict(zip(entries[3:], calls))
    result = relocate_segment(bytes(executable), painter, bytes(body) + code + art + MARKER, {}, imports, reuse=True)
    return result, {'part': part, 'segment': painter, 'size': len(code) + len(art) + len(MARKER), 'sites': constants}


def module_index(executable, name):
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    table, names = (ne + struct.unpack_from('<H', executable, ne + at)[0] for at in (0x28, 0x2A))
    for index in range(struct.unpack_from('<H', executable, ne + 0x1E)[0]):
        at = names + struct.unpack_from('<H', executable, table + 2 * index)[0]
        if executable[at + 1:at + 1 + executable[at]] == name:
            return index + 1
    raise ValueError('The game does not import ' + name.decode())
