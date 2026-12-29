"""Pictures of the new people and of what they miss, in the size, colours and black outline of the game's own."""

from skill_icons import painter


def person(hair, coat, legs, *, trim=None, skirt=False, beard=None, hood=None, hat=None, helmet=False, long_hair=False,
           small=0, apron=None, belt='k', prop=None, skin='y', cape=None, patch=False, dither=None):
    grid, put, shape, line, ball, outline = painter()
    top = small                                     # a child starts lower
    head, neck = top + 5, top + 9
    waist, foot = top + 18 - small // 3, 30
    if cape:
        shape([(9, neck), (22, neck), (25, foot - 2), (6, foot - 2)], cape)
    if long_hair:
        shape([(11, head - 1), (21, head - 1), (22, neck + 5), (10, neck + 5)], hair)
    if skirt:
        shape([(12, waist - 1), (20, waist - 1), (24, foot - 1), (8, foot - 1)], legs)
        for x in (11, 18):
            for w in range(3):
                put(x + w, foot - 1, 'k')
    else:
        shape([(11, waist), (15, waist), (15, foot - 2), (11, foot - 2)], legs)
        shape([(17, waist), (21, waist), (21, foot - 2), (17, foot - 2)], legs)
        for x in (10, 17):
            for w in range(5):
                put(x + w, foot - 2, 'R')
                put(x + w, foot - 1, 'R')
    shape([(10, neck), (22, neck), (21, waist + 1), (11, waist + 1)], coat)          # the coat
    if dither:
        for y in range(neck, waist + 1):
            for x in range(10, 23):
                if grid[y][x] == coat and (x + y) % 2:
                    put(x, y, dither)
    line(9, neck + 1, 7, waist - 1, coat, 3)                                         # arms
    line(21, neck + 1, 23, waist - 1, coat, 3)
    for x in (7, 23):
        for w in range(3):
            put(x + w, waist, skin)
            put(x + w, waist + 1, skin)
    if apron:
        shape([(13, neck + 3), (19, neck + 3), (21, foot - 5), (11, foot - 5)], apron)
    if belt:
        for x in range(11, 21):
            put(x, waist, belt)
    if trim:
        for y in range(neck, waist):
            put(15, y, trim)
            put(16, y, trim)
    ball(16, head, 4, 4.6, skin)
    for y in range(head - 5, head - 1):                                              # hair
        for x in range(11, 21):
            if grid[y][x] == skin or ((x - 15.5) ** 2 / 20 + (y - head) ** 2 / 26 <= 1):
                put(x, y, hair)
    put(12, head - 1, hair)
    put(19, head - 1, hair)
    if beard:
        shape([(12, head + 1), (20, head + 1), (18, head + 7), (14, head + 7)], beard)
        for x in (15, 16):
            put(x, head + 2, 'k')
    if hood:
        for y in range(head - 5, neck + 2):
            for x in range(9, 23):
                d = (x - 15.5) ** 2 / 30 + (y - head) ** 2 / 34
                if .62 < d <= 1.05 or (d <= 1.05 and y < head - 2):
                    put(x, y, hood)
    if hat:
        for x in range(9, 23):
            put(x, head - 3, hat)
        shape([(12, head - 7), (20, head - 7), (20, head - 3), (12, head - 3)], hat)
    if helmet:
        shape([(12, head - 5), (20, head - 5), (21, head - 1), (11, head - 1)], 'd')
        for x in range(11, 21):
            put(x, head - 2, 's')
        put(15, head - 6, 'd')
        put(16, head - 6, 'd')
        for y in range(head - 1, head + 1):
            put(15, y, 's')
    outline()
    put(14, head, 'k')                                                               # eyes, mouth
    put(17, head, 'k')
    if patch:
        for x, y in ((16, head - 1), (17, head - 1), (18, head - 1), (16, head), (18, head), (17, head + 1), (19, head - 2)):
            put(x, y, 'k')
    if not beard:
        put(15, head + 2, 'R')
        put(16, head + 2, 'R')
    if prop:
        before = {(x, y) for y in range(32) for x in range(32) if grid[y][x] != '.'}
        prop(put, shape, line, ball)
        added = [(x, y) for y in range(32) for x in range(32) if grid[y][x] != '.' and (x, y) not in before]
        for x, y in added:
            for a, b in ((x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= a < 32 and 0 <= b < 32 and grid[b][a] == '.':
                    grid[b][a] = 'k'
    return grid


def staff(put, shape, line, ball):
    line(27, 4, 27, 29, 'Y')


def pick(put, shape, line, ball):
    line(27, 8, 27, 28, 'Y')
    line(23, 9, 27, 6, 's', 2)
    line(27, 6, 30, 9, 's', 1)


def spade(put, shape, line, ball):
    line(27, 6, 27, 22, 'Y')
    shape([(25, 22), (30, 22), (30, 27), (27, 30), (25, 27)], 'd')


def long_bow(put, shape, line, ball):
    for y in range(5, 28):
        put(26 + round(4 * (1 - ((y - 16) / 11) ** 2)), y, 'Y')
        put(26, y, 'd')


def hammer(put, shape, line, ball):
    line(26, 12, 26, 24, 'Y')
    shape([(23, 9), (30, 9), (30, 13), (23, 13)], 's')


def spear(put, shape, line, ball):
    line(27, 5, 27, 29, 'Y')
    for y, w in ((1, 0), (2, 0), (3, 1), (4, 1)):
        for x in range(27 - w, 28 + w):
            put(x, y, 'w')


def bundle(put, shape, line, ball):
    ball(5, 12, 4, 6, 'Y')
    for y in (9, 13):
        for x in range(2, 8):
            put(x, y, 'R')


def harp(put, shape, line, ball):
    line(24, 13, 30, 10, 'Y', 2)
    line(29, 10, 27, 23, 'Y', 2)
    line(24, 13, 26, 23, 'Y', 1)
    for x in (26, 27, 28):
        line(x, 13, 27, 21, 'w')


def flowers(put, shape, line, ball):
    for x, y in ((24, 15), (27, 14), (26, 17)):
        line(x, y, 25, 21, 'G')
        put(x, y, 'm'), put(x + 1, y, 'w'), put(x, y - 1, 'w')


def shield(put, shape, line, ball):
    ball(6, 18, 5, 6, 'B')
    ball(6, 18, 2, 2.4, 'y')


def ravens(put, shape, line, ball):
    line(27, 3, 27, 29, 'Y')
    shape([(3, 9), (8, 7), (10, 11), (5, 13)], 'k')
    put(8, 8, 'w')


def thing(draw):
    def picture():
        grid, put, shape, line, ball, outline = painter()
        draw(put, shape, line, ball)
        outline()
        return grid
    return picture


@thing
def lamp(put, shape, line, ball):
    line(12, 6, 15, 3, 'Y'), line(16, 3, 19, 6, 'Y')
    shape([(11, 7), (21, 7), (22, 10), (10, 10)], 'Y')
    shape([(11, 10), (21, 10), (21, 22), (11, 22)], 'y')
    ball(16, 17, 2.5, 4.5, 'r')
    ball(16, 18, 1.5, 3, 'w')
    for y in range(10, 22):
        put(11, y, 'Y'), put(20, y, 'Y')
    shape([(9, 22), (23, 22), (24, 27), (8, 27)], 'Y')
    for x in range(9, 23):
        put(x, 23, 'y')


@thing
def horse(put, shape, line, ball):
    shape([(7, 13), (22, 13), (22, 20), (7, 20)], 'Y')
    shape([(20, 5), (25, 4), (29, 10), (27, 12), (24, 10), (23, 15), (18, 15)], 'Y')
    for x in (7, 11, 17, 21):
        shape([(x, 19), (x + 2, 19), (x + 2, 28), (x, 28)], 'Y')
    shape([(11, 12), (18, 12), (18, 16), (11, 16)], 'r')
    line(20, 5, 18, 12, 'R', 2)
    line(5, 14, 4, 21, 'R', 2)
    put(25, 7, 'k')


@thing
def banner(put, shape, line, ball):
    line(6, 2, 6, 29, 'Y', 2)
    shape([(8, 4), (27, 4), (27, 20), (24, 17), (21, 21), (18, 18), (15, 22), (12, 18), (8, 21)], 'R')
    shape([(12, 10), (20, 9), (24, 11), (23, 14), (13, 14)], 'w')
    for x in (13, 16, 20):
        put(x, 14, 'w'), put(x, 15, 'w')
    ball(23, 9.5, 2.2, 2, 'w')
    put(24, 9, 'k')


@thing
def iron(put, shape, line, ball):
    shape([(6, 18), (10, 10), (17, 7), (24, 11), (27, 19), (23, 25), (11, 26)], 'k')
    shape([(9, 13), (16, 8), (22, 11), (17, 20), (9, 19)], 's')
    shape([(11, 12), (16, 9), (19, 11), (13, 15)], 'd')
    for x, y in ((12, 21), (17, 18), (21, 21), (23, 15), (15, 23), (9, 18)):
        put(x, y, 'k'), put(x + 1, y, 'k')
    for x, y in ((14, 11), (15, 11), (22, 13)):
        put(x, y, 'c')


@thing
def flower(put, shape, line, ball):
    line(16, 14, 15, 29, 'G', 2)
    shape([(16, 24), (22, 20), (24, 21), (19, 26)], 'G')
    for x, y in ((16, 4), (10, 8), (22, 8), (12, 14), (20, 14)):
        ball(x, y + .5, 3.4, 3.4, 'w')
        put(x, y, 'c')
    ball(16, 9.5, 2.6, 2.6, 'c')


@thing
def seal(put, shape, line, ball):
    ball(16, 16, 10, 10, 'y')
    ball(16, 16, 8, 8, 'Y')
    shape([(10, 18), (22, 18), (20, 22), (12, 22)], 'y')
    line(16, 9, 16, 18, 'y')
    shape([(12, 11), (20, 11), (21, 16), (11, 16)], 'w')


@thing
def feather(put, shape, line, ball):
    shape([(25, 3), (27, 7), (22, 17), (13, 25), (9, 23), (13, 14)], 'k')
    line(26, 3, 5, 29, 'd')
    for x, y in ((20, 8), (17, 12), (14, 16)):
        line(x, y, x + 1, y + 4, 's')


PICTURES = {
    'widow': lambda: person('s', 'k', 'k', skirt=True, hood='s', belt='s', trim='s'),
    'miner': lambda: person('d', 'Y', 'k', beard='d', hat='Y', prop=pick),
    'boy': lambda: person('Y', 'G', 'Y', small=7),
    'peddler': lambda: person('R', 'M', 'Y', beard='R', hat='M', prop=bundle, trim='y'),
    'sigrid': lambda: person('y', 'B', 'k', long_hair=True, apron='Y', prop=hammer),
    'hunter': lambda: person('s', 'G', 'Y', beard='d', hood='G', prop=long_bow),
    'novice': lambda: person('Y', 'w', 'w', skirt=True, long_hair=True, belt='y', trim='c'),
    'girl': lambda: person('y', 'r', 'r', skirt=True, long_hair=True, small=9, belt='w'),
    'soldier': lambda: person('d', 'R', 'k', beard='w', helmet=True, prop=staff, trim='y'),
    'weaver': lambda: person('Y', 'C', 'C', skirt=True, long_hair=True, apron='w', belt=None),
    'digger': lambda: person('k', 's', 'k', beard='k', hat='k', prop=spade),
    'skald': lambda: person('r', 'M', 'M', skirt=True, long_hair=True, trim='y', belt='y', prop=harp),
    'smith': lambda: person('R', 'w', 'B', apron='R', prop=hammer),
    'maiden': lambda: person('y', 'd', 'B', long_hair=True, helmet=True, dither='s', prop=shield),
    'bui': lambda: person('Y', 'Y', 'G', beard='Y', cape='G', prop=spear),
    'guard': lambda: person('Y', 'B', 'k', beard='Y', helmet=True, dither='s', prop=spear),
    'healer': lambda: person('d', 'G', 'G', skirt=True, long_hair=True, apron='w', prop=flowers),
    'wanderer': lambda: person('d', 'B', 'B', skirt=True, beard='d', hat='B', cape='s', patch=True, prop=ravens),
    'lamp': lamp, 'horse': horse, 'banner': banner, 'iron': iron, 'flower': flower, 'seal': seal, 'feather': feather,
}
