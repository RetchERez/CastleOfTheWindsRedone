"""The 25 pictures of the Skills window, in black and white: the game's own items and nine new drawings."""

from bow_icons import add_icons
from color_resources import RT_GROUP_ICON, RT_ICON, _word

ICONS = 0x0A20


def painter():
    grid = [['.'] * 32 for _ in range(32)]

    def put(x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            grid[y][x] = c

    def shape(points, c):
        for y in range(32):
            cuts = []
            for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
                if (ay <= y + .5) != (by <= y + .5):
                    cuts.append(ax + (y + .5 - ay) * (bx - ax) / (by - ay))
            cuts.sort()
            for left, right in zip(cuts[::2], cuts[1::2]):
                for x in range(round(left), round(right)):
                    put(x, y, c)

    def line(ax, ay, bx, by, c, wide=1):
        steps = max(abs(bx - ax), abs(by - ay), 1)
        for i in range(steps + 1):
            x, y = round(ax + (bx - ax) * i / steps), round(ay + (by - ay) * i / steps)
            for w in range(wide):
                put(x + w, y, c)

    def ball(cx, cy, rx, ry, c):
        for y in range(32):
            for x in range(32):
                if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1:
                    put(x, y, c)

    def outline(c='k'):
        solid = [(x, y) for y in range(32) for x in range(32) if grid[y][x] != '.']
        for x, y in solid:
            for a, b in ((x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= a < 32 and 0 <= b < 32 and grid[b][a] == '.':
                    grid[b][a] = c

    return grid, put, shape, line, ball, outline


def heart():
    grid, put, shape, line, ball, outline = painter()
    ball(10.5, 11, 6.5, 6.5, 'r')
    ball(21.5, 11, 6.5, 6.5, 'r')
    shape([(4.6, 13.5), (27.4, 13.5), (16, 28)], 'r')
    for x, y in ((8, 7), (9, 7), (7, 8), (8, 8), (7, 9), (7, 10)):
        put(x, y, 'w')
    line(26, 13, 17, 25, 'R', 2)
    outline()
    return grid


def crossed_swords():
    grid, put, shape, line, ball, outline = painter()
    for flip in (0, 1):
        def x(v): return 30 - v if flip else v
        line(x(4), 3, x(22), 21, 'd')
        line(x(5), 3, x(22), 20, 'w')
        line(x(4), 4, x(21), 21, 's')
        line(x(25), 17, x(18), 24, 'Y')
        line(x(25), 18, x(19), 24, 'y')
        line(x(23), 22, x(27), 26, 'R')
        line(x(23), 23, x(26), 26, 'R')
        ball(x(27) + .5, 27.5, 1.6, 1.6, 'y')
    outline()
    return grid


def eye():
    grid, put, shape, line, ball, outline = painter()
    for y in range(32):
        for x in range(32):
            if abs(y + .5 - 16) < 8 * (1 - ((x + .5 - 16) / 14) ** 2):
                put(x, y, 'w')
    ball(16, 16, 5.6, 5.6, 'b')
    ball(16, 16, 4, 4, 'c')
    ball(16, 16, 2.4, 2.4, 'k')
    put(17, 13, 'w'); put(18, 13, 'w'); put(18, 14, 'w')
    outline()
    for a, b, c, d in ((7, 7, 5, 4), (13, 5, 12, 2), (18, 5, 19, 2), (24, 7, 26, 4)):
        line(a, b, c, d, 'k')
    return grid


def dagger():
    grid, put, shape, line, ball, outline = painter()
    shape([(16, 19), (19, 21), (15, 26), (16, 30), (12, 26)], '.')
    line(24, 4, 12, 16, 'w')
    line(25, 4, 12, 17, 'd')
    line(25, 5, 13, 17, 's')
    line(26, 3, 24, 5, 'd')
    line(8, 14, 15, 21, 'Y')
    line(8, 15, 14, 21, 'y')
    line(10, 19, 5, 24, 'R')
    line(10, 18, 5, 23, 'R')
    line(9, 18, 5, 22, 'R')
    ball(4.5, 25.5, 1.7, 1.7, 'y')
    outline()
    for x, y in ((21, 15), (21, 16), (20, 17), (21, 17), (22, 17), (20, 18), (21, 18), (22, 18), (21, 19)):
        put(x, y, 'r')
    for x, y in ((25, 21), (25, 22), (24, 23), (25, 23), (26, 23), (24, 24), (25, 24), (26, 24), (25, 25)):
        put(x, y, 'r')
    return grid


def arrow(line, put, shape, shift):
    line(5, 21 + shift, 23, 21 + shift, 'R')
    line(5, 22 + shift, 23, 22 + shift, 'r')
    shape([(23, 18 + shift), (30, 22 + shift), (23, 26 + shift)], 'd')
    for i in range(3):
        line(3 + 3 * i, 18 + shift, 5 + 3 * i, 20 + shift, 'y')
        line(3 + 3 * i, 25 + shift, 5 + 3 * i, 23 + shift, 'y')


def quick_arrow():
    grid, put, shape, line, ball, outline = painter()
    arrow(line, put, shape, -6)
    outline()
    for y, a, b in ((5, 9, 21), (8, 15, 25), (23, 15, 25), (26, 9, 21)):
        line(a, y, b, y, 'b')
    return grid


def two_arrows():
    grid, put, shape, line, ball, outline = painter()
    arrow(line, put, shape, -14)
    arrow(line, put, shape, 2)
    outline()
    return grid


def mana_potion():
    grid, put, shape, line, ball, outline = painter()
    ball(16, 20, 9.5, 9, 'w')                       # a round flask, more than half full
    shape([(13, 6), (19, 6), (19, 13), (13, 13)], 'w')
    for y in range(18, 32):
        for x in range(32):
            if ((x + .5 - 16) / 7.6) ** 2 + ((y + .5 - 20) / 7.1) ** 2 <= 1:
                put(x, y, 'b')
    shape([(11, 4), (21, 4), (21, 7), (11, 7)], 'w')  # its lip and the cork
    shape([(13, 1), (19, 1), (19, 4), (13, 4)], 'y')
    outline()
    line(11, 7, 20, 7, 'k')
    line(13, 4, 18, 4, 'k')
    for x, y in ((11, 20), (11, 21), (12, 22), (12, 23), (17, 21), (18, 21), (17, 22), (18, 22), (14, 15), (18, 14), (18, 15), (19, 14), (19, 15)):
        put(x, y, 'k' if y < 17 and x > 17 else 'w')
    return grid


def candle():
    grid, put, shape, line, ball, outline = painter()
    shape([(12, 14), (20, 14), (20, 26), (12, 26)], 'w')
    shape([(18, 14), (20, 14), (20, 26), (18, 26)], 'd')
    line(13, 15, 13, 19, 'd')
    shape([(8, 26), (24, 26), (21, 29), (11, 29)], 'Y')
    line(9, 26, 22, 26, 'y')
    outline()
    ball(16, 8.5, 3, 4.5, 'y')
    shape([(16, 0), (18.4, 7), (13.6, 7)], 'y')
    ball(16, 9.7, 1.5, 2.6, 'r')
    line(15, 13, 15, 13, 'k', 2)
    return grid


def healing_hand():
    grid, put, shape, line, ball, outline = painter()
    for x, top in ((8, 7), (12, 4), (16, 3), (20, 5)):          # four fingers
        shape([(x, top), (x + 3, top), (x + 3, 17), (x, 17)], 'y')
        line(x + 2, top + 1, x + 2, 15, 'Y')
    shape([(8, 16), (23, 16), (23, 24), (20, 29), (11, 29), (8, 25)], 'y')
    shape([(23, 21), (27, 14), (29, 15), (26, 24), (22, 27)], 'y')
    outline()
    for x in (11, 15, 19):
        line(x, 8, x, 15, 'k')
    shape([(14, 17), (17, 17), (17, 27), (14, 27)], 'r')
    shape([(10, 20), (21, 20), (21, 23), (10, 23)], 'r')
    return grid


HEART, SWORDS, EYE, DAGGER, QUICK, TWO, DROP, CANDLE, HAND = (
    make() for make in (heart, crossed_swords, eye, dagger, quick_arrow, two_arrows, mana_potion, candle, healing_hand))
# a drawing from above, or the number of one of the game's own pictures; five for each class
PICTURES = (77, HEART, 79, 179, SWORDS,
            118, EYE, 92, DAGGER, 87,
            0x0A01, 0x0A03, 93, QUICK, TWO,
            72, DROP, 152, CANDLE, 165,
            HAND, 94, 147, 315, 107)
DARK = 'kRGBMCsrb'


def black_and_white(grid):
    return [['.' if c == '.' else 'k' if c in DARK else 'w' for c in row] for row in grid]


def from_game(types, number):
    """The one-colour version that the game itself keeps of a picture."""
    group = types[RT_GROUP_ICON][1][0x8000 | number].body
    body = types[RT_ICON][1][0x8000 | _word(group, 18)].body
    if len(body) < 304 or _word(body, 14) != 1:
        raise ValueError('Unexpected icon')
    light, mask = body[48:176], body[176:304]
    def bit(rows, x, y):
        return rows[4 * (31 - y) + x // 8] >> (7 - x % 8) & 1
    return [['.' if bit(mask, x, y) else 'w' if bit(light, x, y) else 'k' for x in range(32)] for y in range(32)]


def edged(grid):
    """White must not touch the white window."""
    def open_side(x, y):
        return any(not (0 <= a < 32 and 0 <= b < 32) or grid[b][a] == '.'
                   for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return [['k' if c == 'w' and open_side(x, y) else c for x, c in enumerate(row)] for y, row in enumerate(grid)]


def pictures(types):
    return [edged(from_game(types, p) if isinstance(p, int) else black_and_white(p)) for p in PICTURES]


def add_skill_icons(executable, part):
    return add_icons(executable, part, ICONS, pictures, len(PICTURES))
