"""Doors, gates, stairs, furniture and hazards of the dungeon, drawn for Graphics Overhaul in the game's 16 colors.

A picture is 32 rows of 32 letters (COLORS in bow_icons.py); '.' lets the floor show through. The floors stay the original ones.
"""

import hashlib
import math
import struct

from bow_icons import COLORS
from ne_patch import resource_entries


class Canvas:
    def __init__(self):
        self.grid = [['.'] * 32 for _ in range(32)]

    def put(self, x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            self.grid[y][x] = c

    def get(self, x, y):
        return self.grid[y][x] if 0 <= x < 32 and 0 <= y < 32 else '.'

    def box(self, x0, y0, x1, y1, c, edge=None):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, edge if edge and (x in (x0, x1) or y in (y0, y1)) else c)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.put(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)

    def fill(self, points, c):
        """A filled polygon, tested at pixel centers."""
        for y in range(32):
            for x in range(32):
                inside = False
                for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
                    if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                        inside = not inside
                if inside:
                    self.put(x, y, c)

    def oval(self, cx, cy, rx, ry, c):
        for y in range(32):
            for x in range(32):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    self.put(x, y, c)

    def outline(self, c='k'):
        """A dark line around everything drawn so far."""
        old = [row[:] for row in self.grid]
        for y in range(32):
            for x in range(32):
                if old[y][x] == '.' and any(0 <= x + a < 32 and 0 <= y + b < 32 and old[y + b][x + a] != '.'
                                            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    self.grid[y][x] = c

    def rows(self, x, y, *rows):
        for dy, row in enumerate(rows):
            for dx, c in enumerate(row):
                if c != ' ':
                    self.put(x + dx, y + dy, c)


# ---- doors and gates

def opening(x, y, half=11.5, top=5, bow=9):
    """Inside the arch of a doorway?"""
    dx = abs(x - 15.5)
    if y >= top + bow:
        return dx <= half
    return y >= top and (dx / half) ** 2 + ((top + bow - y) / bow) ** 2 <= 1


def frame(p):
    """An arch of cut stones that fills its square: it fits brick walls and cave rock."""
    for y in range(32):
        for x in range(32):
            if opening(x, y):
                continue
            if y >= 14:                                   # the two sides: stones five high
                row, inner = (y - 14) % 6, 3 if x < 16 else 28
                c = 'k' if row == 5 else 'w' if row == 0 else 'd' if row == 4 or x == 31 or x == 3 else 's'
                if x == inner:
                    c = 'k'
            else:                                         # wedge stones around the arch, dark filling in the corners
                angle = math.atan2(14 - y, x - 15.5)
                ring = opening(x, y, 15.8, 1, 13)
                if ring:
                    part = angle / math.pi * 9
                    c = 'k' if part % 1 < 0.13 else 'w' if part % 1 > 0.8 else 's'
                    if opening(x, y, 12.6, 4, 10):
                        c = 'k'
                else:
                    c = 'k' if (x + y) % 7 == 0 and y % 3 else 'd'
            p.put(x, y, c)
    p.rows(13, 0, 'kwwwwk', 'kwsssk', 'kwssdk', 'kwssdk', ' kkkk')


def planks(p, inside, slant=0):
    for y in range(32):
        for x in range(32):
            if inside(x, y):
                board = (x - 4) % 5
                c = 'k' if board == 4 else 'Y' if board == 0 and (y * 7 + x) % 11 > 2 else 'R'
                if board == 2 and (y + x * 3) % 9 == 0:
                    c = 'k'
                p.put(x, y, c)


def band(p, inside, y, slope=0):
    for x in range(32):
        at = y + round((x - 15) * slope)
        if inside(x, at) and inside(x, at + 2):
            for dy, c in enumerate('sdk'):
                p.put(x, at + dy, c)
            if (x - 6) % 5 == 0:
                p.put(x, at, 'w')
                p.put(x, at + 1, 'k')


def door():
    p = Canvas()
    frame(p)
    planks(p, opening)
    band(p, opening, 11)
    band(p, opening, 24)
    p.rows(7, 17, ' yy', 'y  y', 'y  y', ' yy')
    return p.grid


def open_door():
    p = Canvas()
    frame(p)
    for y in range(32):                                    # shadow along the left side of the way through
        for x in range(4, 7):
            if opening(x, y) and (x < 5 or (x + y) % 2):
                p.put(x, y, 'k' if x < 5 else 'd')
    leaf = lambda x, y: 17 <= x <= 27 and opening(x, y) and y >= 6 and y <= 31 - (27 - x) // 5 and y >= 5 + (27 - x) // 3
    planks(p, leaf)
    band(p, leaf, 13, 0.15)
    band(p, leaf, 23, -0.1)
    for y in range(32):
        if leaf(17, y):
            p.put(17, y, 'k')
    p.rows(19, 17, 'yy', 'yy')
    return p.grid


def broken_door():
    p = Canvas()
    frame(p)
    for y in range(5, 32):                                 # torn planks still on the hinges
        left, right = 5 + [4, 5, 3, 6, 4, 3, 5][y // 2 % 7], 26 - [5, 3, 6, 4, 7, 5, 4][y // 2 % 7]
        for x in range(4, 28):
            if opening(x, y) and (x <= left and y > 14 or x >= right and y < 19):
                p.put(x, y, 'k' if x in (left, right) or x % 5 == 3 else 'Y' if x % 5 == 4 else 'R')
    band(p, lambda x, y: opening(x, y) and x > 21, 11)
    band(p, lambda x, y: opening(x, y) and x < 9, 24)
    for x, y, n in ((10, 30, 12), (13, 26, 8), (18, 30, 7)):   # and on the floor
        for i in range(n):
            for dy, c in enumerate('kYRRk'):
                p.put(x + i, y - 3 + dy - i // 4, 'k' if i in (0, n - 1) else c)
    return p.grid


def gate(raised=False):
    p = Canvas()
    frame(p)
    for y in range(32):
        for x in range(32):
            if not opening(x, y) or raised and y > 12:
                continue
            across, up = (y - 8) % 6, (x - 6) % 5
            c = 's' if up == 0 else 'd' if up == 1 else 's' if across == 0 else 'd' if across == 1 else None if raised else 'k'
            if up in (0, 1) and across == 0:
                c = 'w'
            if c:
                p.put(x, y, c)
    if raised:                                             # the points of the bars
        for x in range(6, 27, 5):
            p.rows(x, 13, 'sd', 'sd', 'k')
        for y in range(16, 32):
            p.put(4, y, 'd' if y % 2 else 'k')
    return p.grid


# ---- stairs

def areas(p):
    """The white areas between the lines of a picture, from the top down, without the background."""
    parts, seen = [], set()
    for y in range(32):
        for x in range(32):
            if p.get(x, y) == 'w' and (x, y) not in seen:
                part = [(x, y)]
                seen.add((x, y))
                for a, b in part:
                    for n in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if p.get(*n) == 'w' and n not in seen:
                            seen.add(n)
                            part.append(n)
                parts.append(part)
    parts.remove(max(parts, key=len))
    return parts


def stairs_up(old):
    """The original stairs, arrow and white background: the front of each step in the shade, and stones in the wall."""
    p = Canvas()
    p.grid = [['w' if c == '.' else c for c in row] for row in old]
    for part in areas(p)[1::2]:
        for x, y in part:
            p.put(x, y, 's')
    for y in range(32):
        for x in range(32):
            row = (28 - y) // 4
            if old[y][x] == 'd' and ((28 - y) % 4 == 3 or (x + row % 2 * 3) % 6 == 4):
                p.put(x, y, 'k')
    return p.grid


def stairs_down():
    """The same steps as the stairs up (5 across, 4 down, at 45 degrees), going down through an opening in the floor."""
    p = Canvas()
    p.box(0, 0, 31, 31, 'w')
    left, top = 12, 14                                     # the back corner where the stairs begin
    for y in range(top, 31):
        for x in range(32):
            along = x + y - left - top                     # lines at 45 degrees
            if along < 0:
                continue                                   # the floor
            step, part = divmod(along, 9)
            if part <= 4 and x <= left + 5 * step:         # the front of a step
                c = 'k' if part in (0, 4) or x == left + 5 * step else 's'
            elif part >= 4 and y >= top + 4 * step + 4:    # the top of the next one
                c = 'k' if part == 4 or y == top + 4 * step + 4 else 'w'
            else:                                          # stones in the wall behind
                row = (y - top) // 4
                c = 'k' if (y - top) % 4 == 0 or (x + row % 2 * 3) % 6 == 0 else 'd'
            p.put(x, y, c)
    p.box(0, top, 31, top, 'k')
    p.box(0, 31, 31, 31, 'k')
    p.rows(19, 3, 'kk      ', 'kkk     ', ' kkk   k', '  kkk kk', '   kkkkk', '    kkkk', '   kkkkk', '  kkkkkk')
    return p.grid


# ---- furniture

def fountain():
    p = Canvas()
    p.oval(15.5, 27, 13.5, 4.4, 's')
    p.oval(15.5, 25.5, 13.5, 4, 'w')
    p.oval(15.5, 25.5, 11.6, 3, 'B')
    for x, y in ((7, 25), (10, 27), (19, 27), (23, 25), (21, 24), (9, 24)):
        p.box(x, y, x + 2, y, 'c')
    for x in range(3, 30, 4):
        p.put(x, 29 if 7 < x < 24 else 28, 'd')
    p.box(14, 13, 17, 25, 's')
    p.box(14, 13, 14, 25, 'w')
    p.box(17, 13, 17, 25, 'd')
    p.oval(15.5, 13, 6.5, 2.2, 's')
    p.oval(15.5, 12.4, 6, 1.4, 'b')
    p.box(10, 14, 21, 14, 'd')
    p.outline()
    for x, top, foot in ((15, 2, 11), (16, 2, 11)):
        p.box(x, top, x, foot, 'c')
    for side in (-1, 1):                                   # the falling water
        for i in range(24):
            t = i / 23
            x, y = 15.5 + side * (0.5 + 10.5 * t), 3 - 9 * t + 30 * t * t
            p.put(round(x), round(y), 'w' if i % 5 == 0 else 'c')
        for i in range(12):
            t = i / 11
            p.put(round(15.5 + side * (0.5 + 5 * t)), round(4 - 6 * t + 14 * t * t), 'c' if i % 3 else 'w')
    return p.grid


def slab(p, x, y, w, h, skew, height):
    """A block of stone seen from the front and above."""
    p.fill([(x + skew, y), (x + w, y), (x + w - skew, y + h), (x, y + h)], 'w')
    p.box(x, y + h, x + w - skew, y + h + height, 's')
    p.fill([(x + w - skew + 1, y + h), (x + w + 1, y), (x + w + 1, y + height), (x + w - skew + 1, y + h + height + 1)], 'd')


def altar():
    p = Canvas()
    slab(p, 1, 17, 29, 5, 4, 8)
    slab(p, 5, 11, 21, 4, 3, 5)
    p.outline()
    p.fill([(11, 11), (19, 11), (17, 16), (9, 16)], 'r')    # a cloth with a gold edge
    p.box(9, 15, 16, 19, 'r')
    p.box(9, 20, 16, 20, 'y')
    p.box(9, 15, 9, 20, 'y')
    p.box(16, 15, 16, 20, 'y')
    p.rows(3, 25, 'k kk  k', 'k k  kk', ' kk  k k')
    p.rows(18, 25, 'kk k k', ' k  kk', 'k  k k')
    for x in (7, 22):                                      # two candles
        p.rows(x, 3, '.r.', '.y.', 'yyy', '.y.', 'kwk', 'kwk', 'kwk', 'kwk', 'YyY')
    return p.grid


def statue(hero):
    """The hero of the game carved in stone, on a pedestal."""
    p = Canvas()
    light = {'w': 'w', 'c': 'w', 'y': 's', 's': 's', 'Y': 'd', 'd': 'd', 'R': 'd', 'r': 'd', 'b': 'd', 'B': 'd', 'k': 'k'}
    for y in range(26):
        for x in range(32):
            if hero[y + 1][x] != '.':
                p.put(x + 2, y, light.get(hero[y + 1][x], 's'))
    p.box(3, 25, 28, 27, 's', 'k')
    p.box(1, 27, 30, 31, 's', 'k')
    p.box(4, 26, 27, 26, 'w')
    p.box(2, 28, 29, 28, 'w')
    p.box(2, 30, 29, 30, 'd')
    return p.grid


def throne():
    p = Canvas()
    slab(p, 1, 23, 29, 4, 4, 3)
    p.outline()
    p.box(9, 2, 22, 23, 'Y', 'k')                          # a gold frame with red cushions
    p.box(10, 3, 21, 22, 'y')
    p.box(12, 5, 19, 17, 'r', 'R')
    p.box(13, 6, 14, 8, 'm')
    for x, y in ((14, 11), (17, 11), (14, 15), (17, 15), (17, 7)):
        p.put(x, y, 'R')
    p.box(6, 16, 9, 25, 'y', 'k')
    p.box(22, 16, 25, 25, 'y', 'k')
    p.box(10, 18, 21, 21, 'r', 'k')
    p.box(11, 19, 20, 19, 'm')
    p.box(10, 22, 21, 25, 'Y', 'k')
    p.rows(8, 0, 'k  k      k  k', 'yk kkkykkk ky', 'bk         kb')
    p.put(15, 2, 'c')
    p.put(16, 2, 'c')
    return p.grid


def seated(old):
    """Surtur on the new throne: his own picture without the old chair."""
    p = Canvas()
    p.grid = throne()
    for y in range(32):
        for x in range(32):
            c = old[y][x]
            head = c in 'dsr' and y < 8 and x < 13
            hand = c == 'd' and 6 < y < 14 and x > 20
            fold = c in 'kd' and 6 < y < 23 and 9 < x < 23 and sum(old[y][n] in 'MB' for n in range(x - 3, x + 4)) > 2
            if c in 'MB' or head or hand or fold:
                p.put(x + 2, y, c)
    return p.grid


def pillar():
    p = Canvas()
    for y0, y1, x0, x1 in ((0, 2, 7, 24), (3, 4, 9, 22), (27, 28, 9, 22), (29, 31, 7, 24)):
        p.box(x0, y0, x1, y1, 's', 'k')
        p.box(x0 + 1, y0 if y0 == 0 else y0 + 1, x1 - 1, y0 if y0 == 0 else y0 + 1, 'w')
    for y in range(5, 27):                                 # flutes, lit from the left
        for x, c in zip(range(10, 22), 'kwwdwsdssdkk'):
            p.put(x, y, c)
    for x, y in ((12, 9), (15, 17), (16, 18), (15, 19), (13, 23)):
        p.put(x, y, 'k')
    return p.grid


def crystal():
    p = Canvas()
    for y in (0, 27):
        p.box(6, y, 25, y + 4, 's', 'k')
        p.box(7, y + 1, 24, y + 1, 'w')
        p.box(7, y + 3, 24, y + 3, 'd')
    for y in range(5, 27):                                 # a cut stone: four faces, light to dark
        half = min(5, (y - 4) * 0.9, (27 - y) * 0.9)
        for x in range(math.ceil(15.5 - half), math.floor(15.5 + half) + 1):
            side = (x - 15.5) / half
            p.put(x, y, 'w' if side < -0.55 else 'c' if side < 0.05 else 'm' if side < 0.6 else 'M')
    p.line(12, 11, 19, 11, 'w')
    p.line(12, 20, 19, 20, 'b')
    for x, y in ((7, 10), (24, 9), (8, 21), (23, 20)):
        p.rows(x - 1, y - 1, ' y ', 'ywy', ' y ')
    return p.grid


def bed():
    p = Canvas()
    p.fill([(12, 8), (29, 8), (20, 25), (2, 25)], 'w')      # sheet, then a blue cover folded back
    p.fill([(9.5, 13), (26.5, 13), (20, 25), (2, 25)], 'b')
    p.fill([(9.5, 13), (26.5, 13), (25.5, 15), (8.5, 15)], 'c')
    p.fill([(14, 8), (21, 8), (19, 12), (12, 12)], 's')
    p.fill([(22, 8), (28, 8), (26, 12), (20, 12)], 's')
    for i in range(4):
        p.line(7 + 5 * i, 24, 12 + 5 * i, 16, 'B')
    p.box(2, 25, 20, 28, 'R')
    p.box(2, 25, 20, 25, 'Y')
    p.fill([(20, 25), (29, 8), (30, 11), (21, 29)], 'R')
    p.box(12, 2, 29, 7, 'R')
    p.box(12, 2, 29, 2, 'Y')
    for x in (16, 20, 25):
        p.box(x, 3, x, 7, 'k')
    p.outline()
    for x, y in ((11, 0), (29, 0), (1, 21), (20, 21)):
        p.rows(x, y, 'yy', 'RR', 'RR', 'RR')
    p.box(1, 28, 2, 30, 'R')
    p.box(20, 28, 21, 30, 'R')
    return p.grid


def straw_bed():
    p = Canvas()
    p.fill([(9, 11), (30, 11), (23, 25), (2, 25)], 'y')
    p.box(2, 25, 22, 28, 'Y')
    p.fill([(23, 25), (30, 11), (30, 14), (23, 28)], 'Y')
    p.outline()
    for row, y in enumerate(range(13, 25, 2)):             # straw in even rows
        for x in range(4 + row % 2 * 2, 29, 4):
            if p.get(x, y) == 'y' and p.get(x + 2, y - 1) == 'y':
                p.line(x, y, x + 2, y - 1, 'Y')
    for x in range(4, 23, 3):
        p.line(x, 26, x + 1, 27, 'k')
    for x, y in ((0, 27), (24, 28), (30, 16)):
        p.line(x, y, x + 2, y - 1, 'y')
    p.fill([(11, 12), (19, 12), (17, 16), (9, 16)], 'w')
    p.line(9, 16, 16, 16, 's')
    return p.grid


def table():
    p = Canvas()
    p.fill([(8, 9), (31, 9), (24, 20), (1, 20)], 'Y')
    p.fill([(10, 11), (28, 11), (22, 19), (4, 19)], 'R')     # a darker top with a light edge
    for y in (13, 16):
        for x in range(32):
            if p.get(x, y) == 'R':
                p.put(x, y, 'k')
    p.box(1, 20, 23, 22, 'R')
    p.box(1, 20, 23, 20, 'Y')
    p.fill([(24, 20), (31, 9), (31, 12), (24, 23)], 'R')
    for x, y, n in ((2, 23, 7), (21, 23, 7), (28, 15, 7)):
        p.box(x, y, x + 1, y + n, 'Y')
        p.box(x + 1, y, x + 1, y + n, 'R')
    p.outline()
    return p.grid


# ---- traps and hazards

def pit():
    p = Canvas()
    p.fill([(6, 5), (30, 5), (25, 28), (1, 28)], 's')
    p.fill([(9, 8), (27, 8), (23, 25), (4, 25)], 'k')
    p.fill([(9, 8), (27, 8), (26, 13), (10, 13)], 'd')      # the lit far side of the shaft
    for x in range(11, 26, 5):
        p.line(x, 8, x, 12, 'k')
    p.line(10, 10, 26, 10, 'k')
    p.line(6, 5, 29, 5, 'w')
    p.line(6, 5, 1, 27, 'w')
    p.line(29, 6, 24, 27, 'd')
    p.line(1, 27, 24, 27, 'd')
    for x in (9, 13, 17, 21):                              # spikes at the bottom
        p.rows(x - 1, 18, ' w ', ' s ', ' sd', 'ssd', 'ssd')
    p.outline()
    return p.grid


def flames():
    p = Canvas()
    for x, top, wide in ((6, 11, 5), (13, 3, 6), (20, 9, 5), (26, 13, 4), (10, 15, 5), (17, 13, 6)):
        for part, color in ((1, 'R'), (0.82, 'r'), (0.55, 'y'), (0.27, 'w')):
            high = (31 - top) * part
            for i in range(int(high) + 1):
                t = i / max(high, 1)
                half = wide * part * (1 - t) ** 0.8 * (0.85 + 0.15 * math.cos(6 * t))
                sway = 1.8 * math.sin(4.5 * t + x)
                for px in range(math.ceil(x + sway - half), math.floor(x + sway + half) + 1):
                    if color != 'R' or p.get(px, 31 - i) == '.':
                        p.put(px, 31 - i, color)
    for x, y in ((4, 6), (19, 3), (25, 8), (9, 7)):
        p.put(x, y, 'r')
        p.put(x, y + 1, 'y')
    p.box(1, 30, 29, 31, 'R')
    for x in range(2, 29, 5):
        p.rows(x, 29, ' kk', 'kRrk', 'kkkk')
    return p.grid


def pool(edge, main, light, spots):
    p = Canvas()
    for grow, c in ((1.4, 'k'), (0.4, edge), (-1.4, main)):
        for y in range(32):
            for x in range(32):
                angle = math.atan2(y - 17, x - 15.5)
                wave = 1 + 0.07 * math.sin(3 * angle + 1) + 0.05 * math.sin(5 * angle)
                if ((x - 15.5) / (13.6 * wave + grow)) ** 2 + ((y - 17) / (9.6 * wave + grow)) ** 2 <= 1:
                    p.put(x, y, c)
    for x, y, n in ((8, 12, 5), (17, 14, 6), (6, 18, 4), (13, 20, 7), (21, 19, 4), (15, 24, 4)):
        p.line(x, y, x + n, y, light)
        p.put(x + n + 1, y + 1, light)
    for x, y, c in spots:
        p.put(x, y, c)
    return p


def water():
    return pool('c', 'b', 'B', ((9, 13, 'w'), (10, 13, 'c'), (18, 15, 'c'), (15, 21, 'c'), (22, 18, 'w'))).grid


def acid():
    p = pool('G', 'g', 'G', ())
    for x, y in ((9, 14), (18, 11), (22, 17), (14, 21)):    # bubbles
        p.rows(x - 1, y - 1, ' yy ', 'ywgy', 'yggy', ' yy ')
    for x, y in ((12, 12), (16, 17), (8, 19), (20, 22)):
        p.put(x, y, 'y')
    return p.grid


def stone(p, x, y, rx, ry):
    p.oval(x, y, rx + 1, ry + 1, 'k')
    p.oval(x, y, rx, ry, 'd')
    p.oval(x - 0.6, y - 0.7, rx - 0.8, ry - 0.8, 's')
    p.oval(x - 1.1, y - 1.3, max(rx - 2.6, 0.6), max(ry - 2.2, 0.5), 'w')


def rubble():
    p = Canvas()
    for s in ((6, 28, 4, 2.2), (25, 28, 4.5, 2.4), (15, 28, 5, 2.6), (10, 24, 4, 2.6), (20, 24, 4.2, 2.8), (15, 20, 3.6, 2.6)):
        stone(p, *s)
    return p.grid


def falling_rocks():
    p = Canvas()
    for s in ((22, 6, 4.4, 3.4), (8, 9, 3.6, 2.8), (17, 15, 3, 2.4), (25, 17, 2.4, 2), (7, 27, 4, 2.4), (22, 28, 4.6, 2.2), (14, 27, 4.4, 3)):
        stone(p, *s)
    for x, y in ((22, 1), (25, 2), (19, 1), (8, 3), (11, 4), (5, 5), (17, 10), (19, 11), (26, 12)):
        p.put(x, y, 'k')
        p.put(x, y - 1, 'd')
    return p.grid


def raised_gate():
    return gate(True)


# fingerprint of the original picture (the same in both parts) and what replaces it
PICTURES = (
    ('2b7a152f5fc07791', door),
    ('d7649af8bfca1200', open_door),
    ('1a1e169ad264e666', broken_door),
    ('523f017546b221a2', gate),
    ('194aa44b10c5509f', stairs_up),
    ('ee424c98c76838d0', stairs_down),
    ('a184768d71825dd8', fountain),
    ('25c5c51c44e09530', altar),
    ('94de9df63b570a13', statue),
    ('47c3b982c597144f', throne),
    ('1f83b02e8b8c907a', pillar),
    ('056cc6c02bcd5ebf', crystal),
    ('c8c422006ea1fa6d', bed),
    ('30cd42db85ec499b', straw_bed),
    ('12b1701f31426ad5', table),
    ('e744457d4ab7b5c9', pit),
    ('a56747f187753e02', flames),
    ('dc56f0dace81d367', water),
    ('99a260f6217529cf', acid),
    ('9e071da42e809181', rubble),
    ('f3926bb5187340ef', falling_rocks),
    ('00238ef31d99a9b9', raised_gate),
)
SURTUR = '0f872c1241309713'
HERO = 'e871f0e461e06134'
HEADER = struct.pack('<IiiHH', 40, 32, 64, 1, 4)


def fingerprint(body):
    return hashlib.sha256(body[104:744]).hexdigest()[:16]


def pictures(executable):
    """Where every 32 x 32 picture in 16 colors starts, by fingerprint."""
    found = {}
    for _, start, end, _ in resource_entries(executable):
        if end - start >= 744 and executable[start:start + 16] == HEADER:
            found.setdefault(fingerprint(executable[start:end]), []).append(start)
    return found


def read(body):
    """A picture of the game as rows of letters."""
    letters = {v: k for k, v in COLORS.items() if v is not None}
    return [['.' if body[616 + 4 * (31 - y) + x // 8] >> (7 - x % 8) & 1 else
             letters[body[104 + 16 * (31 - y) + x // 2] >> (0 if x % 2 else 4) & 15] for x in range(32)] for y in range(32)]


def write(grid):
    pixels, mask = bytearray(512), bytearray(128)
    for y in range(32):
        for x in range(32):
            value = COLORS[grid[y][x]]
            if value is None:
                mask[4 * (31 - y) + x // 8] |= 0x80 >> x % 8
            else:
                pixels[16 * (31 - y) + x // 2] |= value << (0 if x % 2 else 4)
    return bytes(pixels + mask)


def apply_scenery(executable):
    """Every picture has the size of the original, so nothing else in the game moves."""
    found, result = pictures(executable), bytearray(executable)
    if len(found.get(HERO, ())) < 1:
        raise ValueError('Could not find the picture of the hero')
    start = found[HERO][0]
    hero = read(executable[start:start + 744])
    for original, draw in PICTURES:
        if len(found.get(original, ())) != 1:
            raise ValueError(f'Could not find the original picture: {draw.__name__}')
        at = found[original][0] + 104
        given = (hero,) if draw is statue else (read(executable[at - 104:at + 640]),) if draw is stairs_up else ()
        result[at:at + 640] = write(draw(*given))
    for at in found.get(SURTUR, ()):                       # Part II only
        result[at + 104:at + 744] = write(seated(read(executable[at:at + 744])))
    return bytes(result)
