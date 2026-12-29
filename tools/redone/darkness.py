"""Darkness: below ground the hero sees by torchlight, and torches burn down.

What the hero can see is decided by the game's own line of sight. Install it after Bows (which brings the torches),
Classes and Side Quests. It can be switched on and off in the File menu; the choice is kept in CASTLE.INI."""
import math
import struct
from dataclasses import replace

from bow_icons import add_icons, torch
from classes import called, modules
from color_resources import repack_resources
from container_fix import Image
from dialogs import add_menu_items
from ne_patch import resource_entries, widen
from bows import near
from quest_table import QUESTS
from state import add_state, find, install, pattern
from texts import add_texts

MARKER = b'Darkness 1\0'
ICONS, PICTURE, TEXTS = 0x0AA0, 0x0AA0, 0x7500
MENU_DARK, MENU_TORCH = 0xE3, 0xE4
RT_BITMAP = 0x8002
LAMP_QUEST = next(i for i, q in enumerate(QUESTS) if q.title == "The Miner's Lamp")
LIGHTS = ((3, .9, 2.2), (5, 2.7, 2.7), (6, 3.8, 2.7))   # squares it reaches; bright up to; fades over
DEEP, DEEP_WALL = 10, 13            # sixteenths of black out of the light: floors, walls
DITHER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def light_picture():
    """The three lights and one deep square side by side, black and white."""
    width, height = 1024, 416
    rows = [bytearray(b'\xff' * (width // 8)) for _ in range(height)]
    left = 0
    for reach, bright, fade in LIGHTS:
        size = 32 * (2 * reach + 1)
        for y in range(size):
            for x in range(size):
                away = math.hypot(x - size / 2 + .5, y - size / 2 + .5) / 32
                if DITHER[y % 4][x % 4] < min(1, max(0, (away - bright) / fade)) * DEEP:
                    rows[y][(left + x) // 8] &= ~(0x80 >> x % 8)
        left += size
    for y in range(64):
        for x in range(32):
            if DITHER[y % 4][x % 4] < (DEEP if y < 32 else DEEP_WALL):
                rows[y][(left + x) // 8] &= ~(0x80 >> x % 8)
    return struct.pack('<IiiHHIIiiII', 40, width, height, 1, 1, 0, 0, 0, 0, 2, 0) + bytes.fromhex('00000000ffffff00') + b''.join(reversed(rows))


def wall_torch():
    """A torch in an iron ring on the wall."""
    grid = [['.'] * 32 for _ in range(32)]
    flame = ('....r....', '...rr....', '...ryr...', '..ryyr.r.', '.rryyyrr.', '.ryywyyr.', '.ryywwyr.', '..ryyyr..')
    for y, line in enumerate(flame):
        for x, c in enumerate(line):
            grid[4 + y][12 + x] = c
    for y in range(12, 26):
        for i, c in enumerate('kYyYk' if y < 24 else '.kYk.'):
            grid[y][14 + i] = c
    for x in range(12, 21):
        grid[16][x] = 'k'
        grid[17][x] = 's' if 12 < x < 20 else 'k'
        grid[18][x] = 'k'
    return grid


def add_pictures(executable, part):
    executable = add_icons(executable, part, ICONS, [wall_torch()])

    def insert(types):
        bitmaps = types[RT_BITMAP][1]
        if 0x8000 | PICTURE in bitmaps:
            raise ValueError('This picture is already there')
        bitmaps[0x8000 | PICTURE] = replace(next(iter(bitmaps.values())), offset=-1, identity=0x8000 | PICTURE, body=light_picture())
        add_menu_items(types, 0xCF, [(MENU_DARK, '&Darkness On/Off')])
        add_menu_items(types, 198, [(MENU_TORCH, 'Light or Put Out &Torch\tE')])
    spans = sorted({(start, end) for _, start, end, _ in resource_entries(executable)})
    if any(a[1] != b[0] for a, b in zip(spans, spans[1:])):
        executable = widen(executable, 0)
    return repack_resources(executable, part, 1, insert)


def apply_darkness(executable, nasm=('nasm',)):
    if MARKER in bytes(executable):
        raise ValueError('Darkness is already installed')
    executable, state = add_state(executable, nasm)
    executable = add_texts(executable, TEXTS, ['Darkness is on: carry a torch below ground.', 'Darkness is off.'])
    image = Image(executable)
    part = 1 if image.count == 32 else 2
    torches = [n for n in image.code_segments() if b'TorchHook\0' in image.body(n)]
    if len(torches) != 1:
        raise ValueError('Darkness needs the torches of Bows')
    items = image.body(torches[0])
    BURN = struct.unpack_from('<H', items, items.index(b'TorchHook\0') + 12)[0]
    message = called(image, torches[0], 0x7C8)
    drawing, end, _ = find(image, '83 7e f0 00 74 08 ff 76 f0 9a ?? ?? ?? ?? ?? ?? ?? 4d 8b e5 1f 5d 4d ca 0a 00', 'the end of drawing a square')
    end += 17
    _, row_end, _ = find(image, '39 7e 08 7e 03 e9 ?? ?? ?? ?? ?? 4d 8b e5 1f 5d 4d ca 0a 00', 'the end of painting a row', drawing)
    row_end += 11
    _, _, (LEFT, TOP) = find(image, '2b 36 @@ 8b c6 d3 e6 56 2b 3e @@ 8b d7', 'the corner of the view', drawing)
    _, redraw, _ = find(image, '8b 7e 0a 8b 76 08 8d 46 f6 16 50 b1 05 2b', 'painting one square', drawing)
    _, sight, _ = find(image, '8b 7e 08 8b 4e 0a 89 4e ee 8b 5e 06 8b 46 0c', 'the line of sight', drawing)
    _, _, (TILES,) = find(image, 'd1 e3 d1 e3 2e 8a 87 @@ 25 40 00 b1 06', 'which squares block the sight', drawing)
    _, shown, _ = find(image, '8a 44 16 2a e4 50 8a 44 17 50 9a', 'squares in the window', drawing)
    calls = {called(image, drawing, m.end() - 1) for m in pattern('50 ff 76 ec ff 76 ee ff 76 f2 9a').finditer(image.body(drawing))}
    if len(calls) != 1:
        raise ValueError('Could not identify creatures the hero can see')
    _, _, (MAP,) = find(image, '8b 46 0e 2d @@ b9 03 00 99 f7 f9', 'the map', drawing)
    _, _, (OBJECTS,) = find(image, '8b d8 d1 e3 8b 87 @@ 89 46 f0 50 9a', 'what lies on a square', drawing)
    onscreen, creature = called(image, drawing, shown + 10), calls.pop()
    for segment, routine in ((drawing, redraw - 15), (drawing, sight - 15), onscreen, creature):
        if image.body(segment)[routine:routine + 7] != bytes.fromhex('1e589045558bec'):
            raise ValueError('Unexpected drawing code')
    _, _, (STATS,) = find(image, 'b8 2d 00 ba @@ b9 04 00', 'the attributes of the hero')
    menu, pick, _ = find(image, '8b 76 0a 8b c6 2d 65 00 3d 70 00 76 03 e9', 'the menu')
    _, go, _ = find(image, '50 9a ?? ?? ?? ?? 83 3e @@ 00 75 03 e9 ?? ?? 8b 36', 'a command from the menu', menu)
    _, _, (PLAYING,) = find(image, '80 3e @@ 01 75 ?? b8 a7 03', 'the New Game command', menu)
    _, _, (INSTANCE, _) = find(image, 'ff 36 @@ b8 34 01 99 52 50 ff 36 @@', 'opening a dialog', menu)
    commands, last, _ = find(image, '0b f6 74 03 e9 ?? ?? 5e 5f 4d 4d 8b e5 1f 5d 4d ca 02 00', 'the end of a command')
    last += 7
    looking, seen, _ = find(image, '2a e4 3b 46 fc 72', 'how far a creature is seen', creature[0])
    floors, chance, _ = find(image, 'd1 e0 0b c0 7d 02 2b c0 89 46 f8', 'the chance of a lit room')
    _, special, _ = find(image, '3b 46 f8 73 05 b8 01 00 eb 02 2b c0', 'the light of a special room', floors)
    _, story, _ = find(image, '2e 83 3d 17 74 05 b8 01 00', 'the light of a room in the story', floors)
    windows = modules(executable)
    memory = {'STATE': state['state'], 'PART': part, 'HP': STATS + 0x10, 'LAMP_QUEST': LAMP_QUEST}
    kernel, user, gdi = (windows[n] for n in (b'KERNEL', b'USER', b'GDI'))
    executable, words = install(
        executable, 'darkness', 'CORE', drawing,
        {**memory, 'FLOOR': 0x96, 'MAP': MAP, 'OBJECTS': OBJECTS, 'LEFT': LEFT, 'TOP': TOP, 'TILES': TILES,
         'INSTANCE': INSTANCE, 'ICONS': ICONS, 'PICTURE': PICTURE, 'SQUARE_RETURN': end + 3, 'ROW_RETURN': row_end + 3, 'E_BURN': BURN,
         'REDRAW': redraw - 15, 'SIGHT': sight - 15, 'ONSCREEN': onscreen[1], 'CREATURE_SEEN': creature[1]},
        [(end, '4d8be5'), (row_end, '4d8be5'), None, None], [drawing, onscreen[0], drawing, creature[0], torches[0]], nasm,
        imports=[(kernel, 15), (kernel, 18), (user, 174), (user, 84), (user, 175), (gdi, 52), (gdi, 45), (gdi, 9), (gdi, 1), (gdi, 34),
                 (kernel, 127), (kernel, 129), (gdi, 81)])
    executable, _ = install(executable, 'darkness', 'COMMAND', commands,
                            {**memory, 'E_RELIGHT': words[2], 'PLAYING': PLAYING, 'COMMAND_RETURN': last + 3},
                            [(last, '5e5f4d')], [drawing], nasm)
    executable, _ = install(executable, 'darkness', 'SIGHT', looking, {**memory, 'SEEN_RETURN': seen + 5}, [(seen, '2ae43b')], [], nasm)
    executable, _ = install(executable, 'darkness', 'FLOORS', floors,
                            {**memory, 'CHANCE_RETURN': chance + 11, 'SPECIAL_LIT': special + 5, 'SPECIAL_RETURN': special + 3,
                             'STORY_LIT': story + 6, 'STORY_RETURN': story + 4},
                            [(chance + 8, '8946f8'), (special, '3b46f8'), (story, '2e833d')], [], nasm)
    body = Image(executable).body(menu)
    executable, _ = install(executable, 'darkness', 'MENU', menu,
                            {**memory, 'NEXT_MENU': near(body, pick + 13), 'MENU_COMMAND': go, 'MENU_DARK': MENU_DARK, 'MENU_TORCH': MENU_TORCH,
                             'PLAYING': PLAYING, 'E_SWITCH': words[3], 'MESSAGE': message[1], 'TEXT_ON': TEXTS},
                            [(pick + 13, body[pick + 13:pick + 16])], [drawing, message[0]], nasm)
    return add_pictures(executable, part)
