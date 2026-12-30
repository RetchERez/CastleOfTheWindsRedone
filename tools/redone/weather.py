"""Time & Weather: outside, the light follows the clock, and light rain or snow comes and goes.

After dark the buildings light their lamps, and chimneys smoke. Under a roof and below ground nothing changes, and no
rule of the game does. Install it last (after Darkness when both are wanted). It can be switched on and off in the
File menu; the choice is kept in CASTLE.INI. Enhanced Audio plays the rain, the wind and the sounds of the night."""
import struct
from collections import Counter
from dataclasses import replace

from bows import near
from classes import called, modules
from color_resources import _read_resources, repack_resources
from container_fix import Image
from dialogs import add_menu_items
from ne_patch import resource_entries, widen
from state import FIXED, add_state, find, install, pattern
from texts import add_texts
from weather_art import (BUILDINGS, COLORS, DAYTIMES, FLAME, HALF, LIT, PALETTE, RAIN, SNOW, WINDOW, solid, table, window,
                         wisp)

MARKER = b'Time & Weather 1\0'
TEXTS = 0x7600
EDGE = b'Edge 1'
PROLOGUE = bytes.fromhex('1e589045558bec1e8ed8')
MENU_WEATHER = 0xE5
RT_BITMAP = 0x8002
FIRST_HOUSE = 0x67
SAID = ['Time && Weather is on.', 'Time && Weather is off.',
        'A new day begins.', 'The sun rises.', 'The sun is setting.', 'It is getting dark.', 'Night falls.',
        'The sky clears.', 'It begins to rain.', 'It begins to snow.']


def decode(body):
    """Rows of color numbers and the palette of a bitmap with sixteen colors."""
    size, width, height, _, bits, packed, _, _, _, used, _ = struct.unpack_from('<IiiHHIIiiII', body)
    if size != 40 or bits != 4 or packed not in (0, 2):
        raise ValueError('Unexpected picture of a building')
    used = used or 16
    colors = [tuple(body[40 + 4 * i:43 + 4 * i][::-1]) for i in range(used)]
    data, rows = body[40 + 4 * used:], [[0] * width for _ in range(height)]
    if not packed:
        line = (width + 7) // 8 * 4
        for y in range(height):
            for x in range(width):
                value = data[y * line + x // 2]
                rows[y][x] = value & 15 if x & 1 else value >> 4
        return rows[::-1], colors
    at = x = y = 0
    while at + 1 < len(data):
        count, value = data[at], data[at + 1]
        at += 2
        if count:
            for i in range(count):
                if x < width and y < height:
                    rows[y][x] = value & 15 if i & 1 else value >> 4
                x += 1
        elif value == 0:
            x, y = 0, y + 1
        elif value == 1:
            break
        elif value == 2:
            x, y, at = x + data[at], y + data[at + 1], at + 2
        else:
            for i in range(value):
                pair = data[at + i // 2]
                rows[y][x] = pair & 15 if i & 1 else pair >> 4
                x += 1
            at += ((value + 1) // 2 + 1) & ~1
    return rows[::-1], colors


def encode(rows, colors):
    """A plain bitmap with sixteen colors."""
    width, height = len(rows[0]), len(rows)
    line = (width + 7) // 8 * 4
    data = bytearray()
    for row in reversed(rows):
        packed = bytearray(line)
        for x, value in enumerate(row):
            packed[x // 2] |= value if x & 1 else value << 4
        data += packed
    colors = list(colors) + [(0, 0, 0)] * (16 - len(colors))
    return (struct.pack('<IiiHHIIiiII', 40, width, height, 1, 4, 0, len(data), 0, 0, 16, 0)
            + b''.join(bytes((*c[::-1], 0)) for c in colors) + bytes(data))


def tables():
    """The palette, the colors of every hour: assembler data."""
    colors = [table(daytime) for daytime in DAYTIMES]
    unique = sorted({color for row in colors for color in row})
    if len(unique) > 230:
        raise ValueError('Too many colors')
    lines = ['palette: dw 0x300, %d' % len(unique)] + ['    db %d, %d, %d, 0' % color for color in unique]
    for name, rows in (('tables', colors), ('simple', [solid(daytime) for daytime in DAYTIMES])):
        lines.append(name + ':')
        lines += ['    db %d, %d, %d, 0' % color[::-1] for row in rows for color in row]
    return lines


def shapes(lamps):
    """Windows, doors and fires of one building, eight bytes each."""
    lines = []
    for place in lamps.get('windows', ()):
        x, y, w, h = window(place)
        lines.append(f'    dw {x - 2}, {y - 2}, {w}, {h}')
    lines += [f'    dw {x}, {y}, {r}, 0x100' for x, y, r in lamps.get('doors', ())]
    return lines + [f'    dw {x}, {y}, 0, 0x200' for x, y in lamps.get('fires', ())]


def messages(image):
    """The routine that shows a line of text: the most called one with a text and 1."""
    counts = Counter()
    for segment in image.code_segments():
        for match in pattern('b8 ?? ?? 50 b8 01 00 50 9a').finditer(image.body(segment)):
            try:
                counts[called(image, segment, match.end() - 1)] += 1
            except (KeyError, ValueError):
                pass
    return counts.most_common(1)[0][0]


def houses(image, part, drawing):
    """{(floor, tile): number of the picture}, as the game loads them."""
    body, data = image.body(drawing), image.body(image.count)
    _, _, (table,) = find(image, '2e 8b 87 @@ 89 46 f6 8b 76 ec', 'the buildings of a floor', drawing)
    _, _, (numbers,) = find(image, '8b 85 @@ 2b d2 52 50 9a', 'the pictures of buildings', drawing)
    result = {}
    for floor in (0, 1, 7, 21) if part == 1 else (0,):
        at = struct.unpack_from('<H', body, table + 2 * floor)[0]
        for i in range(16 if part == 1 else 20):
            letter = body[at + 3 * i] if at else 0
            if 0x30 <= letter < 0x48:
                result[floor, FIRST_HOUSE + i] = struct.unpack_from('<H', data, numbers + 2 * (letter - 0x30))[0]
    return result


def apply_weather(executable, nasm=('nasm',)):
    if MARKER in bytes(executable):
        raise ValueError('Time & Weather is already installed')
    executable, info = add_state(executable, nasm)
    executable = add_texts(executable, TEXTS, SAID)
    image = Image(executable)
    part = 1 if image.count == 32 else 2
    drawing, end, _ = find(image, '83 7e f0 00 74 08 ff 76 f0 9a ?? ?? ?? ?? ?? ?? ?? ?? ?? ?? 1f 5d 4d ca 0a 00', 'the end of drawing a square')
    end += 17
    _, row_end, _ = find(image, '39 7e 08 7e 03 e9 ?? ?? ?? ?? ?? ?? ?? ?? 1f 5d 4d ca 0a 00', 'the end of painting a row', drawing)
    row_end += 11
    _, _, (LEFT, TOP) = find(image, '2b 36 @@ 8b c6 d3 e6 56 2b 3e @@ 8b d7', 'the corner of the view', drawing)
    _, _, (WINDOW_OF,) = find(image, 'ff 36 @@ 8d 46 f6 16 50 ff 76 06 9a', 'the window of the game', drawing)
    _, shown, _ = find(image, '8a 44 16 2a e4 50 8a 44 17 50 9a', 'squares in the window', drawing)
    onscreen = called(image, drawing, shown + 10)
    _, _, (MAP,) = find(image, '8b 46 0e 2d @@ b9 03 00 99 f7 f9', 'the map', drawing)
    _, _, (PAINTED,) = find(image, 'd1 e3 83 bf @@ 00 74 03', 'the buildings painted already', drawing)
    _, _, (STATS,) = find(image, 'b8 2d 00 ba @@ b9 04 00', 'the attributes of the hero')
    _, hero, _ = find(image, '83 ec 02 56 f6 06 @@ 01 75 48 a0', 'drawing the hero', drawing)
    clocks = {m.groups() for n in image.code_segments() for m in pattern('2b d2 03 06 @@ 13 16 @@ 89 46 f8 89 56 fa').finditer(image.body(n))}
    if len(clocks) != 1:
        raise ValueError('Could not identify the clock')
    CLOCK = struct.unpack('<H', next(iter(clocks))[0])[0]
    menu, pick, _ = find(image, '8b 76 0a 8b c6 2d 65 00 3d 70 00 76 03 e9', 'the menu')
    _, _, (PLAYING,) = find(image, '80 3e @@ 01 75 ?? b8 a7 03', 'the New Game command', menu)
    commands, last, _ = find(image, '0b f6 74 03 e9 ?? ?? ?? ?? ?? 4d 8b e5 1f 5d 4d ca 02 00', 'the end of a command')
    last += 7
    ending, quit, _ = find(image, '2b c0 50 9a ?? ?? ?? ?? e9 ?? ?? 90 83 7e 0a 01 75', 'the end of the game')
    say = messages(image)
    for segment, routine in ((drawing, hero - 10), onscreen, say):
        if image.body(segment)[routine:routine + 7] != bytes.fromhex('1e589045558bec'):
            raise ValueError('Unexpected drawing code')
    # the lamps of the buildings
    known = houses(image, part, drawing)
    lines, last_house = [], 0x76 if part == 1 else 0x7A
    sizes, repaired = {}, {}

    def pictures(types):
        bitmaps = types[RT_BITMAP][1]
        for number, extra in repaired.items():
            bitmaps[0x8000 | number] = replace(bitmaps[0x8000 | number], body=extra)
        add_menu_items(types, 0xCF, [(MENU_WEATHER, 'Ti&me && Weather On/Off')])

    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    types, _ = _read_resources(executable, *(ne + struct.unpack_from('<H', executable, ne + at)[0] for at in (0x24, 0x26)))
    for identity, record in types[RT_BITMAP][1].items():
        number = identity & 0x7FFF
        if number in BUILDINGS[part] and number in known.values():
            rows, colors = decode(record.body)
            if len(rows) % 32 or len(rows[0]) % 32 or len(rows) < 64:
                continue
            sizes[number] = len(rows[0]), len(rows)
            smoke = BUILDINGS[part][number].get('smoke', ())
            if smoke:
                original = [row[:] for row in rows]
                pale = {i for i, color in enumerate(colors) if sum(color[:2]) > 330}
                for x, y, dark, light in (dot for place in smoke for dot in wisp(*place)):
                    if 0 <= x < len(rows[0]) and 0 <= y < len(rows):
                        color = dark if original[y][x] in pale else light
                        rows[y][x] = min(range(len(colors)), key=lambda i: sum((a - b) ** 2 for a, b in zip(colors[i], PALETTE[color])))
                repaired[number] = encode(rows, colors)
    for (floor, code), number in sorted(known.items()):
        if number in sizes:
            building = shapes(BUILDINGS[part][number])
            lines += [f'    db {floor}, {code}, {len(building)}', *building]
    if not lines:
        raise ValueError('Unexpected buildings')
    include = '\n'.join([*tables(), 'lamps:', *lines, '    db 0xff, 0xff', ''])

    def hook(segment, place, original):
        """The three bytes there now, and where they lead when another mod is already there."""
        now = image.body(segment)[place:place + 3]
        if now[0] == 0xE9:
            return (place, now.hex()), near(image.body(segment), place)
        if now.hex() != original:
            raise ValueError('Unexpected code')
        return (place, original), 0
    square, SQUARE_CHAIN = hook(drawing, end, '4d8be5')
    body = image.body(drawing)
    draw = body.rindex(PROLOGUE, 0, end) + 10
    row_start = body.rindex(PROLOGUE, 0, row_end) + 10
    draw_one = body.rindex(PROLOGUE, 0, draw - 10)
    if body[draw_one + 10:draw_one + 13] != b'\x83\xec\x02':
        raise ValueError('Unexpected drawing code')
    command, COMMAND_CHAIN = hook(commands, last, '5e5f4d')
    edge, EDGE_CHAIN = None, 0
    if body.count(EDGE) == 1:                              # Graphics Overhaul draws past the edge of the map
        edge, EDGE_CHAIN = hook(drawing, body.index(EDGE) + len(EDGE), '')
    windows = modules(executable)
    kernel, user, gdi = (windows[n] for n in (b'KERNEL', b'USER', b'GDI'))
    memory = {'STATE': info['state'], 'PART': part, 'HP': STATS + 0x10}
    executable, words = install(
        executable, 'weather', 'CORE', drawing,
        {**memory, 'FLOOR': 0x96, 'MAP': MAP, 'LEFT': LEFT, 'TOP': TOP, 'CLOCK': CLOCK, 'PAINTED': PAINTED,
         'HOUSES': last_house - FIRST_HOUSE + 1, 'FIRST_HOUSE': FIRST_HOUSE, 'LAST_HOUSE': last_house, 'COLORS': COLORS,
         'HALF': HALF, 'LIT': LIT, 'WINDOW': WINDOW, 'FLAME': FLAME, 'RAIN': RAIN, 'SNOW': SNOW, 'SQUARE_CHAIN': SQUARE_CHAIN, 'EDGE_CHAIN': EDGE_CHAIN,
         'PLAYING': PLAYING, 'ROWS': FIXED['ROWS'][part - 1], 'COLUMNS': FIXED['COLUMNS'][part - 1],
         'SQUARE_RETURN': end + 3, 'DRAW_RETURN': draw + 3, 'DRAW_ONE': draw_one, 'HERO': hero - 10, 'ROW_START': row_start + 3,
         'ROW_RETURN': row_end + 3, 'WINDOW_OF': WINDOW_OF, 'ONSCREEN': onscreen[1], 'MESSAGE': say[1],
         'TEXT_TIME': TEXTS + 2, 'TEXT_SKY': TEXTS + 7},
        [(draw, '83ec24'), square, (row_start, '83ec12'), None, None, edge, None], [onscreen[0], say[0]], nasm,
        imports=[(kernel, 15), (kernel, 18), (user, 13), (gdi, 52), (user, 66), (user, 68), (gdi, 51), (gdi, 80), (gdi, 360),
                 (gdi, 45), (gdi, 13), (gdi, 441), (gdi, 443), (user, 282), (user, 283), (kernel, 127), (kernel, 129),
                 (gdi, 74), (gdi, 106), (gdi, 34), (gdi, 440), (gdi, 104), (gdi, 81), (user, 81), (user, 125),
                 (user, 10), (user, 12), (user, 60), (user, 46), (user, 33), (gdi, 68), (gdi, 69)],
        includes={'weather.tmp.inc': include})
    executable, _ = install(executable, 'weather', 'COMMAND', commands,
                            {**memory, 'E_UPDATE': words[3], 'PLAYING': PLAYING, 'COMMAND_CHAIN': COMMAND_CHAIN, 'COMMAND_RETURN': last + 3},
                            [command], [drawing], nasm)
    executable, _ = install(executable, 'weather', 'QUIT', ending, {**memory, 'E_QUIT': words[6], 'QUIT_RETURN': quit + 3},
                            [(quit, '2bc050')], [drawing], nasm)
    body = Image(executable).body(menu)
    executable, _ = install(executable, 'weather', 'MENU', menu,
                            {**memory, 'NEXT_MENU': near(body, pick + 13), 'MENU_WEATHER': MENU_WEATHER, 'PLAYING': PLAYING,
                             'E_SWITCH': words[4], 'MESSAGE': say[1], 'TEXT_ON': TEXTS},
                            [(pick + 13, body[pick + 13:pick + 16])], [drawing, say[0]], nasm)
    spans = sorted({(start, stop) for _, start, stop, _ in resource_entries(executable)})
    if any(a[1] != b[0] for a, b in zip(spans, spans[1:])):
        executable = widen(executable, 0)
    return repack_resources(executable, part, 0, pictures)
