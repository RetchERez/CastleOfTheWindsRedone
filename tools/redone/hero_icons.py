"""Pictures of the hero for each class: the game's own man and woman in other clothes. The Warrior keeps the originals."""

from bow_icons import COLORS, add_icons
from color_resources import RT_GROUP_ICON, RT_ICON

ICONS = 0x0AD0
MAN, WOMAN = 0x143, 0x144
CLASSES = ('Adventurer', 'Rogue', 'Ranger', 'Mage', 'Priest')
LETTERS = {v: k for k, v in COLORS.items() if v is not None}


def from_game(types, number):
    """The color version of a picture as rows of letters."""
    group = types[RT_GROUP_ICON][1][0x8000 | number].body
    word = lambda b, at: int.from_bytes(b[at:at + 2], 'little')
    body = types[RT_ICON][1][0x8000 | word(group, 32)].body
    if len(body) < 744 or word(body, 14) != 4:
        raise ValueError('Unexpected icon')
    pixels, mask = body[104:616], body[616:744]
    grid = []
    for y in range(32):
        row = []
        for x in range(32):
            at = 32 * (31 - y) + x
            clear = mask[at // 8] >> (7 - at % 8) & 1
            row.append('.' if clear else LETTERS[pixels[at // 2] >> (0 if at % 2 else 4) & 15])
        grid.append(row)
    return grid


class Figure:
    def __init__(self, grid, woman):
        self.grid, self.woman = [list(row) for row in grid], woman
        self.beard = None
        self.hand = 26 if woman else 27                  # the column of what the hero holds

    def put(self, x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            self.grid[y][x] = c

    def rows(self, x, y, *rows):
        """Draw rows of letters; a space leaves what is there, '.' clears it."""
        for dy, row in enumerate(rows):
            for dx, c in enumerate(row):
                if c != ' ':
                    self.put(x + dx, y + dy, c)

    def swap(self, box, colors):
        x0, y0, x1, y1 = box
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.grid[y][x] = colors.get(self.grid[y][x], self.grid[y][x])

    def hair(self, main):
        if self.woman:
            self.swap((5, 2, 19, 15), {'r': main})
        else:
            self.swap((8, 2, 19, 9), {'k': main})

    def shirt(self, main, shade, sleeves=None):
        if self.woman:
            self.swap((2, 12, 23, 20), {'b': main, 'B': shade})
            self.swap((6, 20, 17, 25), {'w': main, 'y': main, 'k': shade})
            for x in (6, 16):
                for y in range(21, 26):
                    if self.grid[y][x] == main:
                        self.put(x, y, shade)
            if sleeves:
                self.swap((0, 19, 5, 22), {'w': main, 'y': sleeves})
        else:
            self.swap((4, 12, 22, 13), {'w': main, 'y': main})
            self.swap((8, 14, 18, 24), {'w': main, 'y': main, 'k': shade})
            for y in range(14, 25):                      # a plain front, folds at the sides
                for x in range(10, 19):
                    if self.grid[y][x] != '.':
                        self.put(x, y, main)
            if sleeves:
                self.swap((0, 13, 7, 20), {'w': main, 'y': sleeves})
                self.swap((19, 13, 25, 19), {'w': main, 'y': sleeves})

    def belt(self, main, buckle):
        for x in range(6, 18):
            self.put(x, 25, main)
            self.put(x, 26, main)
        self.rows(11, 25, buckle * 2, buckle * 2)

    def legs(self, main, shade):
        self.swap((5, 27, 21, 31), {'w': main, 'y': main, 'B': main, 'b': main})
        for y in range(28, 32):
            self.put(11, y, shade)
            self.put(12, y, 'k')

    def robe(self, main, shade):
        for y in range(25, 32):
            left, right = 6 - (y - 25) // 2, 18 + (y - 25) // 2
            for x in range(left, right + 1):
                self.put(x, y, 'k' if x in (left, right) else shade if x in (left + 1, 9, 15, right - 1) else main)

    def empty_hand(self):
        """Take the sword away; the hand stays."""
        for y in range(32):
            for x in range(23, 32):
                if self.grid[y][x] in 'sd':
                    self.put(x, y, 'k' if y > 11 else '.')
        if self.woman:
            self.rows(22, 12, '....wy....', ' .kywwk...', '  k')
        else:
            self.rows(23, 9, '.........', '....ww...', '   k')

    def pole(self, top, bottom, light, dark):
        x = self.hand
        fist = range(12, 16) if self.woman else range(10, 13)
        for y in range(top, bottom + 1):
            if y not in fist:
                self.put(x, y, light)
                self.put(x + 1, y, dark)


def adventurer(f):
    f.hair('R')
    f.shirt('r', 'R', None if f.woman else 'r')
    f.legs('Y', 'R')
    f.belt('R', 'y')
    for i in range(12):                                  # the strap of a pack
        f.put(7 + i * 10 // 12, 13 + i, 'k')
        f.put(8 + i * 10 // 12, 13 + i, 'Y')


def rogue(f):
    f.empty_hand()
    f.hair('s')
    f.shirt('s', 'k', 's')
    f.legs('s', 'k')
    f.belt('R', 'd')
    f.swap((9, 13, 17, 24), {'s': 'R'})
    for y in range(14, 25, 2):
        f.put(13, y, 'k')
    if f.woman:                                          # a hood
        f.rows(6, 1, '    kkkk    ', '  kkssssk   ', ' ksssssssk  ', ' kssssssssk ', 'kssskkkkssk ', 'kssk    kssk')
    else:
        f.rows(8, 0, '   kkkkk   ', '  ksssssk  ', ' ksssssssk ', ' kssssssssk', ' ksskkkkssk')
    x, y = f.hand, 12 if f.woman else 10
    f.rows(x, y - 8, 'w.', 'ws', 'ws', 'ws', 'ws', 'ws')
    f.rows(x - 1, y - 2, 'YYYY', ' RR')
    f.rows(x, y + 3, 'RR')


def ranger(f):
    f.empty_hand()
    f.hair('R')
    f.shirt('Y', 'R')
    if f.woman:
        f.swap((2, 14, 5, 18), {'Y': 'g'})
        f.swap((18, 14, 23, 18), {'Y': 'g', 'R': 'g'})
    else:
        f.swap((0, 12, 7, 18), {'w': 'g', 'y': 'g', 'Y': 'g'})
        f.swap((19, 12, 23, 18), {'w': 'g', 'y': 'g', 'Y': 'g'})
    f.legs('Y', 'R')
    f.belt('k', 'y')
    left, top = (7, 2) if f.woman else (8, 0)
    f.rows(left, top, '    kkkk  r', '  kkggggkrr', ' kgggggGGr', 'kggggggGGGk', 'kkkkkkkkkkkk')
    x, m = f.hand + 2, 14 if f.woman else 12              # the bow: string towards the hero
    for y in range(m - 12, m + 13):
        reach = round(4 * (1 - ((y - m) / 12) ** 2))
        if abs(y - m) > 1:
            f.put(x - 4, y, 'd')
        f.put(x - 3 + reach, y, 'Y')
        if reach > 1 and abs(y - m) > 1:
            f.put(x - 4 + reach, y, 'k')


def mage(f):
    f.empty_hand()
    f.hair('y' if f.woman else 'd')
    f.shirt('b', 'B', 'b')
    f.robe('b', 'B')
    f.belt('y', 'w')
    if f.woman:
        f.rows(6, 0, '      k', '     kbk', '    kbybk', '    kbbbk', '   kbbybBk', '  kyyyyyyyk', 'kbbbbbbbbbBBk')
    else:
        f.rows(7, 0, '      kk', '     kbbk', '    kbybBk', '   kyyyyyyk', 'kbbbbbbbbbBBk')
        f.beard = ('dw    wd', 'dwdwwdwd', ' wdwdwd', '  dwdw', '  wdwd', '   dw', '   w')
    for x, y in ((9, 17), (14, 20), (11, 28), (15, 30)):
        f.put(x, y, 'y')
    f.pole(5, 31, 'Y', 'R')
    f.rows(f.hand - 1, 1, ' kk ', 'kwck', 'kccC', ' kk ')


def priest(f):
    f.empty_hand()
    f.hair('w' if f.woman else 'R')
    f.shirt('w', 'd', 'w')
    f.robe('w', 'd')
    f.belt('y', 'Y')
    if f.woman:                                          # a veil with a gold band
        f.rows(6, 1, '    kkkkk   ', '  kkwwwwwk  ', ' kwwwwwwwwk ', ' kwwwwwwwwk ', 'kwyyyyyyyywk')
        for y in range(6, 14):
            f.put(8, y, 'd')
            f.put(16, y, 'd')
            f.put(6, y, 'k')
            f.put(18, y, 'k')
    for y in range(13, 31):                              # a gold stole over the robe
        if y not in (25, 26):
            for x in (9, 14):
                f.put(x, y, 'y')
                f.put(x + 1, y, 'Y')
    for x in (9, 14):
        f.rows(x, 28, 'YY')
    f.pole(6, 20, 'Y', 'R')
    f.rows(f.hand - 2, 0, '  dd  ', ' dwds ', 'dwddss', 'ddddss', ' ddss ', '  ss  ')


def dressed(grid, woman, dress):
    figure = Figure(grid, woman)
    dress(figure)
    left, top = (9, 7) if woman else (11, 5)             # no hat or hood ever hides the face
    for y in range(top, top + 4):
        for x in range(left, left + (7 if woman else 6)):
            figure.put(x, y, grid[y][x])
    if figure.beard:
        figure.rows(10, 8, *figure.beard)
        figure.rows(13, 8, 'RR')
    return figure.grid


def pictures(types):
    """Two for each class: man, woman."""
    result = []
    for dress in (adventurer, rogue, ranger, mage, priest):
        for number, woman in ((MAN, False), (WOMAN, True)):
            result.append(dressed(from_game(types, number), woman, dress))
    return result


def add_hero_icons(executable, part):
    return add_icons(executable, part, ICONS, pictures, 2 * len(CLASSES))
