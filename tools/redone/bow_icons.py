"""Pictures for the bows and the arrows, in the size, colours and outline of the game's own weapons."""

from dataclasses import replace
from struct import pack, pack_into

from color_resources import RT_GROUP_ICON, RT_ICON, _word, repack_resources
from ne_patch import resource_entries, widen

ICONS = 0x0A00
# the game's sixteen colours; '.' is see-through
COLORS = dict(zip('kRGYBMCd.rgybmcw', (0, 1, 2, 3, 4, 5, 6, 7, None, 9, 10, 11, 12, 13, 14, 15)))
COLORS['s'] = 8


def bow(top, bottom, reach, wood, edge, grip, tips=None):
    """An upright bow: a two pixel limb with a dark outline, a straight string."""
    grid = [['.'] * 32 for _ in range(32)]
    middle, half = (top + bottom) / 2, (bottom - top) / 2
    left = 16 - reach // 2 - 1
    limb = {}
    for y in range(top, bottom + 1):
        part = (y - middle) / half
        limb[y] = left + round(reach * (1 - part * part) ** .6)
    previous = None
    for y, x in limb.items():
        ends = sorted((x, previous if previous is not None else x))
        for c in range(ends[0], ends[1] + 1):
            grid[y][c] = grid[y][c + 1] = wood
        previous = x
    for y in range(top, bottom + 1):
        if grid[y][left] == '.':
            grid[y][left] = 's'
    for y in range(round(middle) - 2, round(middle) + 3):
        grid[y][limb[y]] = grid[y][limb[y] + 1] = grip
    if tips:
        for y in (top, top + 1, bottom - 1, bottom):
            for c in range(32):
                if grid[y][c] == wood:
                    grid[y][c] = tips
    solid = {(x, y) for y in range(32) for x in range(32) if grid[y][x] in (wood, grip, tips)}
    for x, y in solid:                                   # outline, on the outside only
        for a, b in ((x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= a < 32 and 0 <= b < 32 and grid[b][a] == '.' and a > left:
                grid[b][a] = edge
    return grid


def bundle():
    """Three arrows, points up, tied together: the red shafts of the game's own arrows."""
    grid = [['.'] * 32 for _ in range(32)]
    def put(x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            grid[y][x] = c
    for shift in (-1, 1, 0):
        for y in range(4, 28):
            x = 16 + round(shift * abs(y - 17) * .55)
            put(x, y, 'R')
            put(x + 1, y, 'r')
            if y >= 22:
                put(x - 1, y, 'k')
                put(x + 2, y, 'k')
                if y % 2:
                    put(x - 2, y, 'y')
                    put(x + 3, y, 'y')
        x = 16 + round(shift * 13 * .55)
        for row, cells in enumerate(((0, 'k'), (0, 'kk'), (-1, 'kdsk'), (-1, 'kdsk'))):
            for i, c in enumerate(cells[1]):
                put(x + cells[0] + i, 1 + row, c)
    for y in (16, 17, 18):
        for x in range(14, 20):
            put(x, y, 'y' if y == 17 else 'k')
    return grid


def torch(burning):
    """One torch, or with a flame: the brown, red and yellow of the game's own fire."""
    grid = [['.'] * 32 for _ in range(32)]
    for step in range(18):                               # the stick, from the lower left up to the right
        x, y = 7 + step * 10 // 18, 29 - step
        for c, color in enumerate('kYyYk' if step % 6 != 5 else 'kYYYk'):
            grid[y][x + c] = color
    for y, (left, cells) in enumerate(('kkkkkkk', 'kRsRsRk', 'ksRsRsk', 'kkkkkkk')[i] and (16, ('kkkkkkk', 'kRsRsRk', 'ksRsRsk', 'kkkkkkk')[i]) for i in range(4)):
        for i, c in enumerate(cells):
            grid[9 + y][left + i - 1] = c
    if burning:
        flame = ('.....r......', '.....rr.....', '..r..ryr....', '..rr.ryyr...', '..ryrryyr.r.', '.ryyyyyyrrr.', '.ryywwyyyyr.', '.ryywwwyyyr.', '..ryywwyyr..')
        for y, line in enumerate(flame):
            for x, c in enumerate(line):
                if c != '.':
                    grid[y][12 + x] = c
    return grid


PICTURES = (bow(5, 26, 9, 'Y', 'k', 'R'), bow(1, 30, 11, 'R', 'k', 'Y'),
            bow(1, 30, 11, 'c', 'B', 'y', 'y'), bundle(), torch(False), torch(True))


def drawings(grid, mono, color):
    """The two versions the game keeps of every picture, with the headers of its own ones."""
    if len(mono) != 304 or len(color) != 744:
        raise ValueError('Unexpected icon size')
    mask, light, pixels = bytearray(128), bytearray(128), bytearray(512)
    for y in range(32):
        for x in range(32):
            at = 32 * (31 - y) + x
            value = COLORS[grid[y][x]] if grid[y][x] != '.' else None
            if value is None:
                mask[at // 8] |= 0x80 >> (at % 8)
                continue
            pixels[at // 2] |= value << (0 if at % 2 else 4)
            if value in (7, 8, 11, 14, 15):
                light[at // 8] |= 0x80 >> (at % 8)
    return mono[:48] + bytes(light) + bytes(mask), color[:104] + bytes(pixels) + bytes(mask)


def add_bow_icons(executable, part):
    return add_icons(executable, part, ICONS, PICTURES)


def add_icons(executable, part, first, pictures, count=0):
    def insert(types):
        groups, images = types[RT_GROUP_ICON][1], types[RT_ICON][1]
        source = groups[0x8000 | 0x4D]                   # the game's sword
        if _word(source.body, 4) != 2:
            raise ValueError('Unexpected icon group')
        old = [images[0x8000 | _word(source.body, at)] for at in (18, 32)]
        for number, grid in enumerate(pictures(types) if callable(pictures) else pictures):
            descriptor = bytearray(source.body)
            for variant, body in enumerate(drawings(grid, old[0].body[:304], old[1].body[:744])):
                image = first + 2 * number + variant
                if 0x8000 | image in images:
                    raise ValueError('These pictures are already there')
                images[0x8000 | image] = replace(old[variant], offset=-1, identity=0x8000 | image, body=body)
                pack_into('<H', descriptor, (18, 32)[variant], image)
            group = 0x8000 | first + number
            if group in groups:
                raise ValueError('These pictures are already there')
            groups[group] = replace(source, offset=-1, identity=group, body=bytes(descriptor))
    spans = sorted({(start, end) for _, start, end, _ in resource_entries(executable)})
    if any(a[1] != b[0] for a, b in zip(spans, spans[1:])):  # texts of other mods lie elsewhere
        executable = widen(executable, 0)
    return repack_resources(executable, part, 3 * (count or len(pictures)), insert)
