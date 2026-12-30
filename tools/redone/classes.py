"""Classes and skills: six ways to start, 25 skills open to everyone, for either game."""

import re
import struct
from pathlib import Path

from color_resources import repack_resources
from container_fix import Image
from skill_icons import add_skill_icons
from hero_icons import ICONS as HERO_ICONS, add_hero_icons
from dialogs import Control, Dialog, add_dialog, add_menu_items, change_dialog
from ne_patch import relocate_segment, resource_entries, widen
from state import add_state, assemble, find, install, installed
from texts import add_texts

MARKER = b'Classes 1\0'
TEXTS = 0x7200
MESSAGES = ['You have new points to spend! Press A for your skills', 'The spell costs you nothing!', 'You strike from behind!', 'A heavy blow!',
            'You strike a second time!', 'Divine grace saves your life!', 'You let a second arrow fly!']
DIALOG = 0x201
MENU_SKILLS, MENU_SHOOT = 0xE0, 0xE1
# gear counts for about two thirds of its price against the 1500 coins every hero used to get
COINS = {'WARRIOR': 250, 'ROGUE': 900, 'RANGER': 400, 'MAGE': 1500, 'PRIEST': 550}
KERNEL, USER = 1, 3
PROLOGUE = bytes.fromhex('1e589045558bec')
ENTRIES = ('LEVEL COST THRIFT POWER BLOW TURN SECOND HURT EVADE HEAL REGEN MANA CHANCE COINS CARRY STEP NEW LOADED '
           'CREATE PICK SKILLS TIME DOUBLE SAVE AIM LOOK_NEW LOOK').split()


def word(body, at):
    return struct.unpack_from('<H', body, at)[0]


def near(body, site):
    return (site + 3 + word(body, site + 1)) & 0xFFFF


def short(body, site):
    return site + 2 + struct.unpack_from('<b', body, site + 1)[0]


def called(image, segment, site):
    """(segment, offset) of the far call at site."""
    body = image.body(segment)
    if body[site] != 0x9A:
        raise ValueError(f'Expected a far call at {segment}:{site:#x}')
    return image.selector_target(segment, site + 3), word(body, site + 1)


def modules(executable):
    ne = struct.unpack_from('<I', executable, 0x3C)[0]
    table, names = ne + word(executable, ne + 0x28), ne + word(executable, ne + 0x2A)
    result = {}
    for index in range(word(executable, ne + 0x1E)):
        at = names + word(executable, table + 2 * index)
        result[bytes(executable[at + 1:at + 1 + executable[at]])] = index + 1
    return result


def start_of(body, site):
    start = body.rfind(PROLOGUE, 0, site)
    if start < 0:
        raise ValueError('Could not find the start of a routine')
    return start


def apply_classes(executable, nasm=('nasm',)):
    """Needs Bows. Any other mod may come before or after."""
    image = Image(executable)
    bodies = {n: image.body(n) for n in image.code_segments()}
    if any(MARKER in b for b in bodies.values()):
        raise ValueError('Classes is already installed')
    bows = [n for n, b in bodies.items() if b'Bow hooks\0' in b]
    if len(bows) != 1:
        raise ValueError('Classes needs Bows')
    bows, = bows
    part = 1 if image.count == 32 else 2
    executable = add_texts(executable, TEXTS, MESSAGES)
    executable, state = add_state(executable, nasm)
    image = Image(executable)

    # levels and time
    levels, level, (_, LEVEL) = find(image, 'a1 ?? ?? a3 @@ ff 06 @@', 'a new level')
    level += 3
    _, regen, (HP, _) = find(image, 'a1 @@ 03 c7 2b 06 @@ 1b c9', 'hit points coming back', levels)
    _, mana, (MANA, _) = find(image, 'ff 06 @@ f6 06 @@ 40 74', 'mana coming back', levels)
    if (MANA, LEVEL) != (HP + 4, HP + 8):
        raise ValueError('Unexpected attributes')
    update = called(image, levels, level + 10)

    # spells
    _, cost, _ = find(image, '98 8b f8 3b 3e @@ 7e', 'the mana for a spell', bows)
    _, thrift, _ = find(image, '83 c6 0c 81 fe @@ 72 ?? 0e e8', 'the costs of spells', bows)
    spells = image.body(bows)
    costs = start_of(spells, thrift)
    SPELLS, = struct.unpack('<H', re.search(rb'\xbe(..)\x80\x7c\x04\xff', spells[costs:thrift], re.S)[1])
    message = called(image, bows, 0x7C8)
    if spells[0x8EE:0x8F3] != bytes.fromhex('b1068b7608'):
        raise ValueError('Unexpected spell segment')

    # combat and searching
    combat, noticed, _ = find(image, '8a 44 0a 25 80 00 3d 01 00 1b c9 f7 d9 80 4c 0a 85', "the hero's attack")
    _, second, _ = find(image, '57 0e e8 ?? ?? eb ?? f6 44 0a 80', 'a blow', combat)
    _, blow, _ = find(image, 'ff 76 06 57 2b c0 50 b8 01 00 50 50 0e e8', 'the damage of a blow', combat)
    _, turn, _ = find(image, '8b f0 56 57 9a ?? ?? ?? ?? 0b c0 74 ?? 83 7e 06 00', 'damage to a monster', combat)
    _, chance, _ = find(image, '89 46 f0 0b ff 7f 03 e9', 'searching', combat)
    _, search, _ = find(image, '0b c0 75 ?? b8 7f 02 50', 'the start of a search', combat)
    body = image.body(combat)
    group_at = body.index(bytes.fromhex('ff7606ff349a'), noticed)
    group = called(image, combat, group_at + 5)
    roll_at = body.index(bytes.fromhex('b86400509a'), group_at)
    rand = called(image, combat, roll_at + 4)
    combat_words = {'NOTICED_RETURN': noticed + 6, 'MELEE': near(body, second + 2), 'SECOND_RETURN': short(body, second + 5),
                    'BLOW_RETURN': blow + 6, 'TURN_RETURN': turn + 4, 'FIND_RETURN': chance + 5, 'SEARCH': short(body, search + 2)}

    # monsters
    monsters, hurt, _ = find(image, '56 2b f6 8b 46 08 29 06 @@', 'damage to the hero')
    hurt += 3
    _, evade, _ = find(image, '8b 76 08 b8 e8 03 99 52 50 a0 @@ 98', "a monster's attack", monsters)
    _, asleep, _ = find(image, 'f6 47 02 f0 74 05 b8 01 00 eb', 'an attack on a sleeping hero', monsters)
    evaded = short(image.body(monsters), asleep + 9)

    # effects, coins, steps
    effects, heal, _ = find(image, '8b f0 03 06 @@ 2b 06 @@ 1b c9 23 c1 03 06', 'healing')
    _, carry, (HERO,) = find(image, '8b 46 fa 8b 56 fc 8b 1e @@ 8b 1f 89 47 14', 'what the hero can carry', effects)
    capacity = start_of(image.body(effects), carry)
    _, kind, _ = find(image, '8b 76 08 8b 46 0c 2d 04 00', 'a change of an attribute', effects)
    raise_attribute = start_of(image.body(effects), kind)
    items, coins, _ = find(image, '2d 64 00 f7 d8 2b d2 52 50 9a', 'coins')
    steps, step, _ = find(image, '81 ec 44 01 57 56 2b c0 89 46 f6', 'the square the hero steps on')
    step += 6

    # a new hero
    builder, new = state['new']
    body = image.body(builder)
    _, first, _ = find(image, 'b8 10 00 50 b8 01 00 50 50 9a', "the hero's pack", builder)
    maker = called(image, builder, first + 9)
    insert_at = body.index(bytes.fromhex('b8010050 9a'.replace(' ', '')), first + 14)
    insert = called(image, builder, insert_at + 4)
    _, purse, _ = find(image, '9a ?? ?? ?? ?? 9a ?? ?? ?? ?? 8b f0 0b f6 75 03 e9', "the hero's purse", builder)
    burden = called(image, builder, purse)
    wear_at = body.index(bytes.fromhex('b80200509a' if part == 1 else 'b80a00509a'), insert_at + 9)
    wear = called(image, builder, wear_at + 4)
    if insert[1] != 0x162 or insert[0] != maker[0] or wear[0] != maker[0] or burden[0] != maker[0]:
        raise ValueError('Unexpected item services')

    # the Character Creation dialog
    creation, filled, (DIFFICULTY,) = find(image, 'c7 06 @@ 01 00 56 b8 61 04 50', 'the Character Creation dialog')
    _, command, _ = find(image, '8b 7e 0a 8b c7 3d de 00 75', 'the choices of that dialog', creation)
    _, _, (POOL,) = find(image, '89 3e @@ 56 b8 97 00', 'the points of that dialog', creation)
    _, _, (STATS,) = find(image, 'b8 2d 00 ba @@ b9 04 00', 'the attributes of that dialog', creation)
    done = near(image.body(creation), filled + 0x18)
    if image.body(creation)[filled + 0x18] != 0xE9 or STATS != HP - 0x10:
        raise ValueError('Unexpected Character Creation dialog')

    # the hero's picture: five places in this dialog, five in the one for a hero under way, one after loading
    look = bytes.fromhex('05 44 01 2b d2')
    _, _, (GENDER,) = find(image, '80 3e @@ 01 1b c0 05 44 01 2b d2 52 50', "the hero's picture", state['loaded'][0])

    # keys and the menu
    keys, at, _ = find(image, '8b c6 48 3d 4f 00 76 03 e9', 'the commands')
    body = image.body(keys)
    _, table, (first_key,) = find(image, '2d 20 00 3d 5a 00 76 03 e9 ?? ?? d1 e0 93 2e ff a7 @@', 'the keys', keys)
    unused = near(body, table + 8)
    places = [first_key + 2 * (ord(c) - 0x20) for c in 'aA']
    if body[unused:unused + 3] != bytes.fromhex('2bc0e9') or any(word(body, p) != unused for p in places):
        raise ValueError('The A key is already in use')
    menu, pick, _ = find(image, '8b 76 0a 8b c6 2d 65 00 3d 70 00 76 03 e9', 'the menu')
    _, go, _ = find(image, '50 9a ?? ?? ?? ?? 83 3e @@ 00 75 03 e9 ?? ?? 8b 36', 'a command from the menu', menu)
    _, _, (PLAYING,) = find(image, '80 3e @@ 01 75 ?? b8 a7 03', 'the New Game command', menu)
    _, _, (INSTANCE, WINDOW) = find(image, 'ff 36 @@ b8 34 01 99 52 50 ff 36 @@', 'opening a dialog', menu)

    memory = {'STATE': state['state'], 'HP': HP, 'MANA': MANA, 'LEVEL': LEVEL, 'DEFENSE': HP + 0x12, 'TO_HIT': HP + 0x14,
              'TO_DAMAGE': HP + 0x16, 'SPEED': HP + 0x18, 'HERO': HERO, 'STATS': STATS, 'BASE': STATS - 4, 'POOL': POOL, 'SPELLS': SPELLS,
              'COST': word(spells, 0x342), 'DIFFICULTY': DIFFICULTY, 'PLAYING': PLAYING, 'INSTANCE': INSTANCE, 'WINDOW': WINDOW,
              'GENDER': GENDER, 'HERO_ICONS': HERO_ICONS,
              'PART': part}
    texts = dict(zip(('TEXT_POINT', 'TEXT_FREE', 'TEXT_BEHIND', 'TEXT_HEAVY', 'TEXT_SECOND', 'TEXT_GRACE', 'TEXT_DOUBLE'),
                     range(TEXTS, TEXTS + len(MESSAGES))))
    core_words = {**memory, **texts, 'TEXT_ARROW': 0x7106, 'RAND': rand[1], 'MESSAGE': message[1], 'GROUP': group[1],
                  'CAPACITY': capacity, 'RAISE_ATTRIBUTE': raise_attribute, 'SPELL_COSTS': costs, 'UPDATE': update[1], 'MAKER': maker[1], 'INSERT': insert[1],
                  'WEAR': wear[1], 'BURDEN': burden[1], 'DIALOG': DIALOG, 'AUTO_SEARCH': 0,
                  **{'COINS_' + k: v for k, v in COINS.items()}}
    # the shared rules lie in the level segment; where they will be is needed first
    draft = assemble('classes', 'CORE', {'ORIGIN': len(image.body(levels)), **core_words}, nasm)
    entry = {'E_' + name: value for name, value in zip(ENTRIES, struct.unpack_from(f'<{len(ENTRIES)}H', draft))}
    small = {**memory, **entry}

    def add(piece, segment, constants, hooks, calls):
        nonlocal executable
        executable, words = install(executable, 'classes', piece, segment, {**small, **constants}, hooks, [levels] * calls, nasm)
        return words

    words = add('COMBAT', combat, combat_words,
                [(noticed, '8a440a258000'), (second, image.body(combat)[second:second + 5]), (blow, 'ff7606572bc0'),
                 (turn, '8bf05657'), (chance, '8946f00bff'), None], 4)
    core_words['AUTO_SEARCH'] = words[5]
    windows = modules(executable)
    kernel, user, gdi = windows[b'KERNEL'], windows[b'USER'], windows[b'GDI']
    executable, words = install(
        executable, 'classes', 'CORE', levels, core_words, [None] * len(ENTRIES),
        [rand[0], message[0], group[0], combat, effects, bows, update[0], update[0],
         maker[0], maker[0], maker[0], maker[0], maker[0], bows, bows, effects, effects, levels], nasm,
        imports=[(kernel, 51), (user, 87), (kernel, 52), (user, 88), (user, 92), (user, 101), (user, 91), (user, 34),
                 (user, 420), (user, 62), (user, 101), (user, 91), (user, 91), (user, 42),
                 (user, 174), (user, 84), (user, 85), (user, 110), (gdi, 45), (gdi, 87), (gdi, 61), (gdi, 69), (gdi, 27), (gdi, 29),
                 (gdi, 20), (gdi, 19), (gdi, 9), (user, 125), (user, 101), (user, 110)])
    if any(entry['E_' + n] != w for n, w in zip(ENTRIES, words)):
        raise ValueError('The shared rules moved')
    add('LEVELS', levels, {'LEVEL_RETURN': level + 7, 'REGEN_RETURN': regen + 3, 'MANA_RETURN': mana + 4},
        [(level + 3, image.body(levels)[level + 3:level + 7]), (regen, image.body(levels)[regen:regen + 3]),
         (mana, image.body(levels)[mana:mana + 4])], 3)
    add('SPELLS', bows, {'COST_RETURN': cost + 3, 'THRIFT_RETURN': thrift + 3, 'POWER_RETURN': 0x8F3},
        [(cost, '988bf8'), (thrift, '83c60c'), (0x8EE, 'b1068b7608')], 3)
    add('MONSTERS', monsters, {'HURT_RETURN': hurt + 7, 'EVADE_RETURN': evade + 6, 'EVADED': evaded},
        [(hurt, image.body(monsters)[hurt:hurt + 7]), (evade, '8b7608b8e803')], 2)
    add('EFFECTS', effects, {'HEAL_RETURN': heal + 6, 'CARRY_RETURN': carry + 6},
        [(heal + 2, image.body(effects)[heal + 2:heal + 6]), (carry, '8b46fa8b56fc')], 2)
    add('ITEMS', items, {'COINS_RETURN': coins + 5}, [(coins, '2d6400f7d8')], 1)
    add('STEP', steps, {'STEP_RETURN': step + 5}, [(step, '2bc08946f6')], 1)
    hooks, returns = [(new, '909090')], {'NEW_RETURN': new + 3}
    if part == 1:
        _, dagger, _ = find(image, 'b8 06 00 50 b8 02 00 50 b8 01 00 50 9a', "the hero's dagger", builder)
        hooks.append((dagger + 4, 'b80200'))
        returns['WEAPON_RETURN'] = dagger + 7
    add('NEW', builder, returns, hooks, 1)
    saver, loaded = state['loaded']
    add('LOADED', saver, {'LOADED_RETURN': loaded + 3}, [(loaded, '909090')], 1)
    add('CREATE', creation, {'FILLED_RETURN': filled + 6, 'COMMAND_RETURN': command + 5, 'COMMAND_DONE': done},
        [(filled, image.body(creation)[filled:filled + 6]), (command, '8b7e0a8bc7')], 2)

    for segment, pieces in ((creation, ('LOOK_NEW', 'LOOK')), (saver, ('LOOK',))):
        labels = [add(piece, segment, {}, [None], 1)[0] for piece in pieces]
        changed = bytearray(Image(executable).body(segment))
        places_of = [m.start() for m in re.finditer(re.escape(look), changed)]
        if len(places_of) != 5 * len(pieces) and segment == creation or segment == saver and len(places_of) != 1:
            raise ValueError("Unexpected pictures of the hero")
        for i, place in enumerate(places_of):
            struct.pack_into('<BhH', changed, place, 0xE8, labels[i // 5] - place - 3, 0x9090)
        executable = relocate_segment(bytes(executable), segment, bytes(changed), {}, reuse=True)

    words = add('KEYS', keys, {'NEXT_COMMAND': near(body, at + 8), 'KEY_DONE': near(body, unused + 2)},
                [(at + 8, body[at + 8:at + 11]), None], 1)
    changed = bytearray(Image(executable).body(keys))
    for p in places:
        struct.pack_into('<H', changed, p, words[1])
    executable = relocate_segment(bytes(executable), keys, bytes(changed), {}, reuse=True)
    body = image.body(menu)
    add('MENU', menu, {'MENU_NONE': near(body, pick + 13), 'MENU_COMMAND': go, 'MENU_SKILLS': MENU_SKILLS, 'MENU_SHOOT': MENU_SHOOT},
        [(pick + 13, body[pick + 13:pick + 16])], 0)

    body = Image(executable).body(bows)
    hook = struct.unpack_from('<8H', body, body.index(b'Bow hooks\0') + 10)
    add('ARROWS', bows, {'TIME_RETURN': hook[0] + 3, 'AFTER_RETURN': hook[1] + 3, 'SPEND_RETURN': hook[3], 'AIM_RETURN': hook[4] + 3,
                         'AIMED_RETURN': hook[5] + 3, 'SHOOT': hook[6], 'FIND': hook[7]},
        [(hook[0], '909090'), (hook[1], '909090'), (hook[2], body[hook[2]:hook[3]]), (hook[4], '909090'), (hook[5], '909090')], 5)
    return add_windows(executable, part), {'core': levels, 'entries': entry}


def creation(box):
    """Room for the class next to the name, and what it means in two lines."""
    more = 18
    for c in box.controls:
        if c.identity == 151:
            c.x, c.width = 32, 84
        elif c.y >= 18:
            c.y += more
    box.height += more
    at = next(i for i, c in enumerate(box.controls) if c.identity == 151) + 1
    label = box.controls[at - 2]
    if 'name' not in label.text:
        raise ValueError('Unexpected window for a new hero')
    label.text, label.width = '&Name:', 23
    box.controls[at:at] = [Control('STATIC', 0xFFFF, 124, label.y, 23, label.height, label.style, '&Class:'),
                           Control('COMBOBOX', 0x120, 148, 4, 72, 74, 0x50210003),
                           Control('STATIC', 0x121, 8, 19, 212, 17, 0x50000000)]


def skills_window():
    """Five trees of five pictures each; the game's code draws every picture with its line, name and steps."""
    width, height = 62, 25
    names, pictures = [], []
    for tree in range(5):
        x = 5 + width * tree
        names.append(Control('STATIC', 0x220 + tree, x + 1, 2, width - 2, 9, 0x50000000))
        for place in range(5):
            pictures.append(Control('BUTTON', 0x200 + 5 * tree + place, x, 11 + height * place, width, height,
                                    0x5001000B | (0x00020000 if tree == place == 0 else 0)))
    rest = [Control('STATIC', 0x23A, 6, 141, 306, 9, 0x50020000),
            Control('STATIC', 0x232, 6, 153, 306, 9, 0x50000000),
            Control('STATIC', 0x233, 6, 163, 306, 9, 0x50000000),
            Control('STATIC', 0x230, 6, 177, 76, 9, 0x50000000),
            Control('STATIC', 0x231, 84, 177, 64, 9, 0x50000000),
            Control('BUTTON', 0x234, 150, 175, 46, 14, 0x50030001, '&Learn'),
            Control('BUTTON', 0x23B, 200, 175, 62, 14, 0x50010000, '&Attributes'),
            Control('BUTTON', 2, 266, 175, 46, 14, 0x50010000, 'Close')]
    return Dialog(0x80C80000, 0, 0, 10 + 5 * width, 193, 'Skills', names + pictures + rest)


ATTRIBUTES = (('&Strength', 'Harder blows,\nheavier loads'), ('&Intelligence', 'More mana'),
              ('&Constitution', 'More hit points'), ('&Dexterity', 'Hit more often,\nharder to hit'))


def attributes_window():
    """The bars of Character Creation, with a button under each."""
    width, controls = 70, []
    for i, (name, tells) in enumerate(ATTRIBUTES):
        x = 5 + width * i
        controls += [Control('STATIC', 0xFFFF, x, 18, width, 9, 0x50000001, name.replace('&', '')),
                     Control('statbar', 0x250 + i, x + 20, 30, 16, 64, 0x50000000),
                     Control('STATIC', 0x240 + i, x + 40, 58, 20, 9, 0x50000000),
                     Control('BUTTON', 0x236 + i, x + 3, 99, width - 6, 14, 0x50010000 | (0x20000 if i == 0 else 0), '+ ' + name),
                     Control('STATIC', 0xFFFF, x, 116, width, 18, 0x50000001, tells)]
    controls += [Control('STATIC', 0x230, 8, 5, 100, 9, 0x50020000),
                 Control('STATIC', 0x235, 8, 143, 90, 9, 0x50000000),
                 Control('BUTTON', 0x23B, 160, 141, 56, 14, 0x50030000, 'S&kills'),
                 Control('BUTTON', 2, 224, 141, 56, 14, 0x50010001, 'Close')]
    return Dialog(0x80C80000, 0, 0, 10 + 4 * width, 160, 'Attributes', controls)


def add_windows(executable, part):
    def change(types):
        change_dialog(types, 0x134, creation)
        add_dialog(types, DIALOG, skills_window(), 0x134)
        add_dialog(types, DIALOG + 1, attributes_window(), 0x134)
        add_menu_items(types, 198, [(MENU_SKILLS, 'S&kills...'), (MENU_SHOOT, 'S&hoot')])
    spans = sorted({(start, end) for _, start, end, _ in resource_entries(executable)})
    if any(a[1] != b[0] for a, b in zip(spans, spans[1:])):
        executable = widen(executable, 0)
    return add_hero_icons(add_skill_icons(repack_resources(executable, part, 2, change), part), part)
