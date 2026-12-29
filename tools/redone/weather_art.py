"""Colors of Time & Weather: how each time of day tints the picture, light rain and snow, lamps and smoke.

Nothing is dithered: the sixteen colors of the game are shifted as a whole."""

import random

K, MAROON, GREEN, OLIVE, NAVY, PURPLE, TEAL, SILVER, GRAY, RED, LIME, YELLOW, BLUE, PINK, CYAN, WHITE = range(16)
PALETTE = ((0, 0, 0), (128, 0, 0), (0, 128, 0), (128, 128, 0), (0, 0, 128), (128, 0, 128), (0, 128, 128), (192, 192, 192),
           (128, 128, 128), (255, 0, 0), (0, 255, 0), (255, 255, 0), (0, 0, 255), (255, 0, 255), (0, 255, 255), (255, 255, 255))
DAYTIMES = ('day', 'dawn', 'dusk', 'evening', 'night')
SKIES = ('clear', 'rain', 'snow')
VARIANTS = 8
# how much of each color stays (red, green, blue), and how much of its brightness turns into the color of the light
LIGHT = {'day': ((1, 1, 1), 0, (0, 0, 0)),
         'dawn': ((.88, .78, .86), .20, (255, 190, 200)),
         'dusk': ((.95, .72, .55), .18, (255, 150, 60)),
         'evening': ((.55, .62, .62), .55, (40, 60, 215)),
         'night': ((.28, .38, .38), .84, (22, 42, 225))}
HALF, LIT, SPECIAL = 16, 32, 48              # the same colors by weak and strong lamplight, then the ones below
WINDOW, FRAME, FLAME, RAIN, SNOW = range(48, 53)
COLORS = 53


def mix(a, b, share):
    return tuple(round(x + (y - x) * share) for x, y in zip(a, b))


def table(daytime):
    """The colors on the screen for every number in the picture."""
    keep, share, tone = LIGHT[daytime]

    def outside(color):
        level = (color[0] * .3 + color[1] * .55 + color[2] * .15) / 255
        return tuple(min(255, round(c * k + level * share * t)) for c, k, t in zip(color, keep, tone))
    plain = [outside(color) for color in PALETTE]
    warm = [mix(color, (color[0], color[1] * .85, color[2] * .45), 1) for color in PALETTE]
    lit = [mix(a, b, .85) for a, b in zip(plain, warm)]
    half = [mix(a, b, .45) for a, b in zip(plain, warm)]
    wet = {'evening': (150, 165, 215), 'night': (95, 115, 180)}.get(daytime, (190, 205, 225))
    if daytime not in ('evening', 'night'):
        half = lit = plain                   # no lamps are lit
    return plain + half + lit + [(255, 225, 90), (150, 95, 20), (255, 120, 20), wet, mix(outside((255, 255, 255)), (255, 255, 255), .5)]


def solid(daytime):
    """The same for screens that have the sixteen colors only."""
    dark = [K, PURPLE, TEAL, GRAY, NAVY, PURPLE, TEAL, SILVER, GRAY, PURPLE, CYAN, SILVER, BLUE, PURPLE, CYAN, WHITE]
    if daytime == 'night':
        dark = [K, GRAY, GREEN, GRAY, NAVY, PURPLE, TEAL, GRAY, K, PURPLE, TEAL, SILVER, BLUE, PURPLE, TEAL, SILVER]
    numbers = (dark if daytime in ('evening', 'night') else list(range(16))) + list(range(16)) * 2 + [YELLOW, OLIVE, RED, SILVER, WHITE]
    return [PALETTE[number] for number in numbers]


def drops(sky, variant):
    """{(x, y): number of the color} of the few drops or flakes on one square."""
    dice, dots = random.Random(f'{sky}{variant}'), {}
    if sky == 'rain':
        for _ in range((1, 2, 1, 2, 1, 1, 2, 1)[variant]):
            x, y = dice.randrange(3, 30), dice.randrange(1, 26)
            for i in range(4):
                dots[x - i // 2, y + i] = RAIN
    elif sky == 'snow':
        for i in range((2, 1, 2, 3, 1, 2, 2, 1)[variant]):
            x, y = dice.randrange(1, 30), dice.randrange(1, 30)
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)) if i == 0 else ((0, 0),):
                dots[x + dx, y + dy] = SNOW
    return dots


# ---- buildings: lamps in windows (x, y, width, height), light from a door (x, y, radius), fires; and chimneys that get smoke
HOUSE = [(12, 28), (12, 41), (12, 54), (26, 34), (26, 47), (32, 71), (47, 71), (61, 71)]
VILLA = [(12, 28), (12, 56), (29, 28), (29, 41), (32, 70), (62, 70)]
BUILDINGS = {
    1: {0xBF: dict(doors=[(86, 47, 13)], fires=[(38, 47)], smoke=[(39, 44)]),
        0xC0: dict(doors=[(55, 15, 11)], fires=[(33, 31)], smoke=[(33, 29)]),
        0xC2: dict(doors=[(9, 49, 13)], fires=[(46, 49)], smoke=[(47, 46)]),
        0xFA: dict(doors=[(80, 26, 15)], fires=[(80, 109)]),
        0xF1: dict(doors=[(48, 5, 12)], fires=[(63, 28)]),
        0xF2: dict(doors=[(48, 57, 12)], fires=[(63, 28)]),
        0xF3: dict(doors=[(48, 57, 12)], fires=[(63, 28)], smoke=[(63, 25)]),
        0xF4: dict(doors=[(57, 47, 12)], fires=[(27, 63)], smoke=[(27, 60)]),
        0xF5: dict(doors=[(4, 47, 12)]),
        0xF6: dict(doors=[(53, 13, 11)]),
        0xF7: dict(windows=HOUSE), 0xF8: dict(windows=[(12, 37), (12, 55), (26, 43), (32, 71), (61, 71)]),
        0xF9: dict(doors=[(62, 42, 9), (67, 62, 9), (150, 56, 9), (188, 62, 9), (64, 118, 9), (69, 128, 9), (192, 112, 9), (250, 82, 7)],
                   fires=[(30, 27), (92, 49), (147, 32), (214, 76), (33, 129), (96, 119), (158, 109), (214, 128)],
                   smoke=[(30, 24), (147, 29), (158, 106)]),
        0x104: dict(doors=[(91, 18, 10)]), 0x105: dict(doors=[(80, 16, 18)])},
    2: {0xF1: dict(windows=[(81, 86), (357, 86), (81, 361), (358, 361), (358, 221), (431, 207), (431, 239)], doors=[(187, 148, 20)]),
        0xF5: dict(doors=[(124, 73, 14)]), 0xF6: dict(doors=[(54, 14, 11)]),
        0xF7: dict(windows=VILLA), 0xF8: dict(windows=VILLA[1:]),
        0xF9: dict(windows=[(x, y, 8, 9) for x, y in ((39, 38), (206, 38), (39, 106), (94, 106), (206, 106))], smoke=[(21, 95), (135, 95)]),
        0xFA: dict(doors=[(46, 116, 13)]), 0xFB: dict(doors=[(45, 118, 13)], fires=[(67, 26), (67, 31)]),
        0xFC: dict(doors=[(44, 116, 14)], fires=[(44, 74)]),
        0xFD: dict(windows=[(9, 41), (9, 69), (79, 41), (79, 55), (79, 83), (36, 62), (54, 62), (30, 102), (58, 102)], doors=[(44, 119, 13)]),
        0xFE: dict(windows=[(50, 43, 8, 6), (20, 92, 8, 6)], doors=[(45, 119, 13)]),
        0xFF: dict(windows=[(23, 41), (23, 69), (68, 41), (68, 55)], doors=[(46, 5, 12)]),
        0x100: dict(doors=[(45, 5, 13)], fires=[(44, 66)]),
        0x101: dict(doors=[(46, 5, 13)], fires=[(45, 39)], smoke=[(45, 37)]),
        0x102: dict(windows=[(63, 31, 8, 8)], doors=[(44, 5, 13)]),
        0x103: dict(windows=[(29, 39), (29, 67), (60, 39), (60, 53), (60, 81), (46, 16)], doors=[(46, 4, 11)], smoke=[(46, 22)]),
        0x104: dict(doors=[(91, 18, 10)]), 0x105: dict(doors=[(80, 16, 18)])}}


def lights(windows=(), doors=(), fires=()):
    """{(x, y): HALF, LIT or a color} for one building after dark, as the mod does it."""
    grid = {}
    for cx, cy, radius in doors:
        for y in range(cy - radius, cy + radius + 1):
            for x in range(cx - radius, cx + radius + 1):
                away = (x - cx) ** 2 + (y - cy) ** 2
                if away <= radius * radius:
                    grid[x, y] = LIT if away <= radius * radius * 3 // 8 else HALF
    for x, y, w, h in map(window, windows):
        for dy in range(-2, h + 2):
            for dx in range(-2, w + 2):
                inside = 0 <= dx < w and 0 <= dy < h
                grid[x + dx, y + dy] = WINDOW if inside else HALF
    for x, y in fires:
        for dy in (0, 1):
            for dx in (0, 1):
                grid[x + dx, y + dy] = FLAME if dx ^ dy else WINDOW
    return grid


def window(place):
    """A window in the lists above -> left, top, width, height."""
    x, y, w, h = (*place, 4, 4)[:4]
    return x - w // 2, y - h // 2, w, h


def wisp(x, y):
    """Smoke that drifts away to the right, as on the chimneys the game already has: (x, y, on something pale, on something dark)."""
    dice, dots = random.Random(x * 100 + y), []
    for i in range(30):
        middle, spread = x + i * .6 + (i // 5 % 2), .6 + i / 9
        for _ in range(3 if i < 22 else 2):
            dots.append((round(middle + dice.uniform(-spread, spread)), y - i, GRAY if dice.random() < .8 else SILVER,
                         WHITE if dice.random() < .75 else SILVER))
    return dots
