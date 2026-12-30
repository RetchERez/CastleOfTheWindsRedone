"""Consistent walls: brick in the fortress and castle, rock in the mine, also past the map edge and in the map window."""

import random
import re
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


PEAKS = (((15, 11, 13),), ((9, 2, 9), (22, 19, 8)), ((21, 7, 7), (9, 18, 10)), ((8, 13, 6), (24, 2, 5), (22, 24, 5)))


def slope(kind):
    """32 x 32 pixels of gray mountains: peaks (x, top, height) lit from the left. Nothing touches the border, so all of them join."""
    r = random.Random(7 + kind)
    face = [[7] * 32 for _ in range(32)]
    for cx, top, high in PEAKS[kind]:
        left = right = ridge = cx
        for i in range(high):
            y = top + i
            for x in range(left, right + 1):
                if x == left:
                    face[y][x] = 0 if i % 4 == 3 else 8
                elif x == right:
                    face[y][x] = 0
                elif x > ridge:                          # the side in the shade: strokes that run down the slope
                    face[y][x] = 0 if (x - ridge + i // 2) % 3 == 0 and i > 1 else 7
                elif x == ridge or i < 3:
                    face[y][x] = 8
                else:
                    face[y][x] = 8 if (x + i) % 4 == 0 and i < high - 2 else 7
            left = max(2, left - r.choice((1, 1, 1, 0)))
            right = min(29, right + r.choice((1, 1, 1, 2)))
            ridge = min(right, max(left, ridge + r.choice((-1, 0, 0, 1))))
    return face


def picture(body, materials, number):
    """Pixels of an outdoor picture of Graphics Overhaul: 4, 5 road and 6, 7 grass."""
    at = struct.unpack_from('<H', body, materials + 2 * number)[0] + 104
    return [[body[at + 16 * (31 - y) + x // 2] >> (0 if x % 2 else 4) & 15 for x in range(32)] for y in range(32)]


def mountain_edges(executable, slopes, grounds):
    """The squares where mountains meet grass, road and snow get the same textures as their neighbors."""
    result, found = bytearray(executable), {}
    for entry, start, _, _ in resource_entries(executable):
        found.setdefault(struct.unpack_from('<H', executable, entry + 6)[0] & 0x7FFF, []).append(start)
    road, grass = grounds
    for number in (*range(39, 55),):
        starts = [s for s in found.get(number, []) if executable[s:s + 12] == DIB]
        if len(starts) != 1:
            raise ValueError(f'Could not identify mountain edge {number}')
        at, rock = starts[0] + 104, slopes[number % 4]
        for y in range(32):
            for x in range(32):
                shift, place = 0 if x % 2 else 4, at + 16 * (31 - y) + x // 2
                old = result[place] >> shift & 15
                new = {7: rock, 3: road, 2: grass}[old][y][x] if old in (7, 3, 2) else old
                result[place] = result[place] & ~(15 << shift) | new << shift
    return bytes(result)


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

    terrain = struct.unpack('<H', re.search(rb'\x2e\x8a\x87(..)\x25\x7f\x00', bytes(body), re.S)[1])[0]

    header = bytes(body[first:first + 104])
    face = rock()
    art = b''.join(tile(face, c, r, header) for r in (0, 1) for c in (0, 1))
    art += b''.join(bitmaps(executable, 19, 26))
    art += strip([art[0:616], art[616:1232]], [art[1232:1848], art[1848:2464]])
    slopes = [slope(seed) for seed in range(4)]
    art += b''.join(tile(s, 0, 0, header) for s in slopes)
    executable = mountain_edges(executable, slopes, [picture(bytes(body), materials, n) for n in (4, 6)])
    begin, end = CAVES[part]
    constants = {
        'ORIGIN': len(body), 'DISCOVERED_RUN_RETURN': known, 'OUTSIDE_RUN_RETURN': outside,
        'ROW_FILL_SITE': row, 'ROW_FILL_RETURN': row + 16, 'CELL_FILL_SITE': cell, 'CELL_FILL_RETURN': cell + 14,
        'DIAGONAL_SITE': diagonal, 'DIAGONAL_RETURN': diagonal + len(pattern) + 2,
        'SCROLL_ROW': scroll, 'BRUSHES': brushes, 'DEVICE_COLORS': colors, 'LEVEL': 0x96,
        'UNSEEN': unseen, 'WIDTH': width, 'HEIGHT': width - 2, 'MAP': grid,
        'CAVE_FIRST': begin, 'CAVE_END': end, 'MATERIALS': materials, 'TERRAIN': terrain, 'WHITE': brushes - 0x1C,
        'cave': len(body) + 1024, 'diagonals': len(body) + 4096, 'strips': len(body) + 8192, 'slopes': len(body) + 16384,
    }
    size = len(assemble(constants, nasm))
    constants['cave'] = len(body) + size
    constants['diagonals'] = constants['cave'] + 4 * 616
    constants['strips'] = constants['diagonals'] + 8 * 512
    constants['slopes'] = constants['strips'] + 104 + 16384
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
