"""Side quests from new people in the towns, with a Quest Log, for either game."""

import struct

from bow_icons import add_icons
from classes import called, modules, near, word
from color_resources import repack_resources
from container_fix import Image
from dialogs import Control, Dialog, add_dialog, add_menu_items
from ne_patch import relocate_segment, resource_entries, widen
from quest_icons import PICTURES
from quest_table import ICONS, PEOPLE, THINGS, data
from state import add_state, find, install, pattern

DIALOG = 0x203
MENU_LOG = 0xE2
DESTROY, INSERT = 0x66, 0x162        # in the segment of the item maker, the same in both games
MARKER = b'"My Ulf dug for silver'


def apply_quests(executable, nasm=('nasm',)):
    """Needs Classes, for the points some people teach you."""
    image = Image(executable)
    bodies = [image.body(n) for n in image.code_segments()]
    if any(MARKER in b for b in bodies):
        raise ValueError('Quests is already installed')
    executable, state = add_state(executable, nasm)
    image = Image(executable)
    part = 1 if image.count == 32 else 2

    # walking and fighting
    walking, rows, (ROWS, RUN, MOUSE) = find(image, '39 06 @@ 75 17 c7 06 @@ 00 00 83 3e @@ 01 75 05 9a', 'the edge of the map')
    body = image.body(walking)
    release = called(image, walking, rows + 0x13)
    columns = body.index(bytes.fromhex('3906'), rows + 40)
    COLUMNS = word(body, columns + 2)
    walk = body.index(bytes.fromhex('807c02007503e9'), rows)
    MAP = word(body, walk - 0x2A)
    if body[walk - 0x2C:walk - 0x2A] != b'\x81\xc6' or columns != rows + 0x3C or walk != rows + 0xB1:
        raise ValueError('Unexpected walking code')
    objects = body.index(bytes.fromhex('8b97'), walk)
    walked = body.index(bytes.fromhex('f644010174089a'), walk)
    walk_end = near(body, body.index(bytes.fromhex('c706') + struct.pack('<H', RUN) + bytes.fromhex('0000e9'), walk) + 6)
    _, test, _ = find(image, '8b 7e 06 8b 35 81 e6 ff 00 56 9a', 'which squares can be walked on', walking)
    _, kill, _ = find(image, '83 7e 08 00 74 0e 56 9a', 'the end of a monster', walking)

    # looking and drawing
    lookers, look, (frame,) = find(image, '8b 9e @@ f6 47 01 02 75 03 e9 ?? ?? c7 46 ?? 01 00 83 7e', 'looking at a square')
    done = next(m.start() for m in pattern('83 7e ?? 00 74 0e 8b 5e ?? d1 e3 ff b7').finditer(image.body(lookers), look))
    drawing, end, _ = find(image, '83 7e f0 00 74 08 ff 76 f0 9a ?? ?? ?? ?? 5e 5f 4d ?? ?? ?? 1f 5d 4d ca 0a 00', 'the end of drawing a square')
    end += 14
    _, _, (LEFT, TOP) = find(image, '2b 36 @@ 8b c6 d3 e6 56 2b 3e @@ 8b d7', 'the corner of the view', drawing)
    _, row_end, _ = find(image, '39 7e 08 7e 03 e9 ?? ?? 5e 5f 4d ?? ?? ?? 1f 5d 4d ca 0a 00', 'the end of painting a row', drawing)
    row_end += 8
    redraw_at = image.body(walking).rindex(bytes.fromhex('b80100509a'), 0, walk)
    redraw = called(image, walking, redraw_at + 4)
    printer = find(image, 'ff 36 @@ 1e ff 76 08 b8 @@ 1e 50 2b c0 50 9a', 'a line below the map')
    writing = image.body(printer[0]).rindex(bytes.fromhex('1e589045558bec'), 0, printer[1])

    # money, items, windows: what Classes uses
    changers, change, _ = find(image, 'b8 0a 00 99 52 50 ff 76 08 ff 76 06 9a', 'giving coins')
    change = image.body(changers).rindex(bytes.fromhex('1e589045558bec'), 0, change)
    builder, new = state['new']
    _, first, _ = find(image, 'b8 10 00 50 b8 01 00 50 50 9a', "the hero's pack", builder)
    maker = called(image, builder, first + 9)
    rand = dice(image, walking)
    services = image.body(maker[0])
    for routine in (INSERT, DESTROY):
        if services[routine:routine + 8] != bytes.fromhex('1e589045558bec1e'):
            raise ValueError('Unexpected item services')
    updaters, level, _ = find(image, 'a1 ?? ?? a3 @@ ?? ?? ?? ?? ?? ?? ?? 9a ?? ?? ?? ?? b8', 'a new level')
    update = called(image, updaters, level + 13)
    _, _, (STATS,) = find(image, 'b8 2d 00 ba @@ b9 04 00', 'the attributes of the hero')
    HP = STATS + 0x10
    _, _, (HERO,) = find(image, '8b 1e @@ 8b 1f 89 47 14', 'what the hero can carry')

    menu, pick, _ = find(image, '8b 76 0a 8b c6 2d 65 00 3d 70 00 76 03 e9', 'the menu')
    _, go, _ = find(image, '50 9a ?? ?? ?? ?? 83 3e @@ 00 75 03 e9 ?? ?? 8b 36', 'a command from the menu', menu)
    _, _, (PLAYING,) = find(image, '80 3e @@ 01 75 ?? b8 a7 03', 'the New Game command', menu)
    _, _, (INSTANCE, WINDOW) = find(image, 'ff 36 @@ b8 34 01 99 52 50 ff 36 @@', 'opening a dialog', menu)
    memory = {'STATE': state['state'], 'PART': part}
    windows = modules(executable)
    kernel, user = windows[b'KERNEL'], windows[b'USER']
    near_calls = [maker[0], maker[0], maker[0], changers, update[0], update[0], printer[0], rand[0], release[0], redraw[0], walking]
    executable, words = install(
        executable, 'quests', 'CORE', walking,
        {**memory, 'QUEST_DATA': '"quest_data.tmp.inc"', 'RUN': RUN, 'MOUSE': MOUSE, 'ROWS': ROWS, 'COLUMNS': COLUMNS, 'MAP': MAP,
         'OBJECTS': word(body, objects + 2), 'FLOOR': 0x96, 'HERO_ROW': HP + 0x20, 'HP': HP, 'HERO': HERO,
         'INSTANCE': INSTANCE, 'WINDOW': WINDOW, 'DIALOG': DIALOG,
         'WALK_END': walk_end, 'WALK_FREE': near(body, walk + 6), 'WALK_OBJECT': walk + 9,
         'WALKED_EVENT': walked + 6, 'WALKED_PLAIN': walked + 14, 'KILL_OTHER': kill + 20, 'KILL_HERO': kill + 6,
         'WALKABLE': body.rindex(bytes.fromhex('1e589045558bec'), 0, test),
         'MAKER': maker[1], 'INSERT': INSERT, 'DESTROY': DESTROY, 'CHANGE': change, 'UPDATE': update[1], 'PRINT': writing,
         'RAND': rand[1], 'RELEASE': release[1], 'REDRAW': redraw[1]},
        [(walk, '807c02007503'), (walked, 'f64401017408'), (kill, '837e0800740e'), None, None, None], near_calls, nasm,
        imports=[(kernel, 51), (kernel, 52), (user, 87), (user, 88), (user, 101), (user, 91), (user, 42), (user, 174), (user, 84)],
        includes={'quest_data.tmp.inc': data()})
    draw, looks, log = words[3:6]
    executable, _ = install(executable, 'quests', 'DRAW', drawing, {**memory, 'E_DRAW': draw, 'DRAW_RETURN': end + 3}, [(end, '5e5f4d')],
                            [walking], nasm)
    executable, _ = install(executable, 'quests', 'ROW', drawing,
                            {**memory, 'E_DRAW': draw, 'ROW_RETURN': row_end + 3, 'MAP': MAP, 'LEFT': LEFT, 'TOP': TOP},
                            [(row_end, '5e5f4d')], [walking], nasm)
    executable, _ = install(executable, 'quests', 'LOOK', lookers,
                            {**memory, 'E_LOOK': looks, 'LOOKED': frame - 0x10000, 'LOOK_DONE': done, 'LOOK_RETURN': look + 4},
                            [(look, image.body(lookers)[look:look + 4])], [walking], nasm)

    keys, at, _ = find(image, '8b c6 48 3d 4f 00 76 03 e9', 'the commands')
    body = Image(executable).body(keys)
    _, table, (first_key,) = find(image, '2d 20 00 3d 5a 00 76 03 e9 ?? ?? d1 e0 93 2e ff a7 @@', 'the keys', keys)
    unused = near(body, table + 8)
    places = [first_key + 2 * (ord(c) - 0x20) for c in 'qQ']
    if body[unused:unused + 3] != bytes.fromhex('2bc0e9') or any(word(body, p) != unused for p in places):
        raise ValueError('The Q key is already in use')
    executable, words = install(executable, 'quests', 'KEYS', keys,
                                {**memory, 'E_LOG': log, 'NEXT_COMMAND': near(body, at + 8), 'KEY_DONE': near(body, unused + 2)},
                                [(at + 8, body[at + 8:at + 11]), None], [walking], nasm)
    changed = bytearray(Image(executable).body(keys))
    for p in places:
        struct.pack_into('<H', changed, p, words[1])
    executable = relocate_segment(bytes(executable), keys, bytes(changed), {}, reuse=True)
    body = Image(executable).body(menu)
    executable, _ = install(executable, 'quests', 'MENU', menu,
                            {**memory, 'NEXT_MENU': near(body, pick + 13), 'MENU_COMMAND': go, 'MENU_LOG': MENU_LOG, 'PLAYING': PLAYING},
                            [(pick + 13, body[pick + 13:pick + 16])], [], nasm)
    return add_windows(executable, part), {'core': walking}


def dice(image, walking):
    """The game's random numbers, from a place in the fighting code that rolls a hundred."""
    body = image.body(walking)
    at = body.index(bytes.fromhex('b86400509a'), body.index(bytes.fromhex('ff7606ff349a')))
    return called(image, walking, at + 4)


def talk_window():
    return Dialog(0x80C80000, 0, 0, 250, 132, 'A Conversation', [
        Control('BUTTON', 0x270, 8, 8, 20, 20, 0x5800000B),
        Control('STATIC', 0x271, 36, 13, 206, 10, 0x50020000),
        Control('STATIC', 0x272, 8, 32, 234, 66, 0x50000000),
        Control('STATIC', 0x273, 8, 100, 234, 9, 0x50000000),
        Control('BUTTON', 0x274, 96, 113, 70, 14, 0x50030001),
        Control('BUTTON', 2, 172, 113, 70, 14, 0x50010000, '&Farewell')])


def log_window():
    return Dialog(0x80C80000, 0, 0, 280, 128, 'Quest Log', [
        Control('LISTBOX', 0x280, 6, 6, 112, 100, 0x50A10101),
        Control('STATIC', 0x281, 126, 8, 148, 60, 0x50000000),
        Control('STATIC', 0x282, 126, 74, 148, 34, 0x50000000),
        Control('BUTTON', 2, 220, 110, 54, 14, 0x50030001, 'Close')])


def add_windows(executable, part):
    def change(types):
        add_dialog(types, DIALOG, talk_window(), 0x134)
        add_dialog(types, DIALOG + 1, log_window(), 0x134)
        add_menu_items(types, 198, [(MENU_LOG, '&Quest Log...')])
    spans = sorted({(start, end) for _, start, end, _ in resource_entries(executable)})
    if any(a[1] != b[0] for a, b in zip(spans, spans[1:])):
        executable = widen(executable, 0)
    executable = repack_resources(executable, part, 2, change)
    return add_icons(executable, part, ICONS, [PICTURES[name]() for name in PEOPLE + THINGS])
