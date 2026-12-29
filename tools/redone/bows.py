"""Bows: three bows and bundles of arrows for either game, shot from the pack."""

import re
import struct

import assembler
from bow_icons import ICONS, add_bow_icons
from container_fix import Image, redirect
from ne_patch import relocate_segment
from state import add_state
from texts import add_texts

MARKER = b'Bows 1\0'
TEXTS = 0x7100
NAMES = ['Short Bow', 'Long Bow', 'Elven Bow', 'Bundle of Arrows', '%i (%d arrow%z)', '%i (%d)', 'arrow',
         'Command Pending: Shoot...', 'You have no arrows left!', 'You have no bow!', 'You load your bow.',
         'Your bow cannot hold any more arrows!', 'Your arrow hits nothing.', 'Bundle of Torches',
         'You light a torch.', 'You put out your torch.', 'Your torch burns out. You light another one.',
         'Your last torch burns out!', 'Your torch is burning low.', 'You have no torches!']


def pattern(text):
    return re.compile(b''.join(b'(..)' if t == '@@' else b'.' if t == '??' else re.escape(bytes.fromhex(t))
                               for t in text.split()), re.S)


def find(image, text, what, segment=None):
    hits = [(n, m) for n in ([segment] if segment else image.code_segments()) for m in pattern(text).finditer(image.body(n))]
    if len(hits) != 1:
        raise ValueError(f'Could not identify {what} ({len(hits)})')
    (number, match), = hits
    return number, match.start(), [struct.unpack('<H', g)[0] for g in match.groups()]


def near(body, site):
    """Where the near jump or call at site goes."""
    return (site + 3 + struct.unpack_from('<H', body, site + 1)[0]) & 0xFFFF


def short(body, site):
    return site + 2 + struct.unpack_from('<b', body, site + 1)[0]


def install(executable, piece, segment, constants, hooks, calls, nasm):
    """Add one piece to its segment. hooks: (place, bytes there now); calls: segments of its far calls."""
    body = bytearray(Image(executable).body(segment))
    code = assembler.assemble('bows', {'ORIGIN': len(body), **constants}, nasm, piece)
    entry = struct.unpack_from(f'<{len(hooks) + len(calls)}H', code)
    for (site, expected), label in zip(hooks, entry):
        if site is not None:
            redirect(body, site, bytes.fromhex(expected) if isinstance(expected, str) else expected, label)
    selectors = dict(zip(entry[len(hooks):], calls))
    return relocate_segment(bytes(executable), segment, bytes(body) + code, selectors, reuse=True), entry


def apply_bows(executable, nasm=('nasm',), bows=True, torches=False):
    """Either game, original or already modded. Before Monster Drops, so that archers can carry arrows."""
    image = Image(executable)
    if any(MARKER in image.body(n) for n in image.code_segments()):
        raise ValueError('Bows is already installed')
    part = 1 if image.count == 32 else 2
    executable, state = add_state(executable, nasm)
    state = {'STATE': state['state'], 'WITH_BOWS': int(bows), 'WITH_TORCHES': int(torches)}
    executable = add_texts(executable, TEXTS, NAMES)
    image = Image(executable)
    word = lambda body, at: struct.unpack_from('<H', body, at)[0]

    # the item segment
    items, make, _ = find(image, '83 fe 10 74 10', 'the item maker')
    body = image.body(items)
    start = body.rfind(bytes.fromhex('1e589045558bec'), 0, make)
    _, slot, _ = find(image, '83 fb 0f 73', 'using an item', items)
    hero = word(body, slot + 7)
    if body[slot + 5:slot + 7] != b'\x8b\x3e':
        raise ValueError('Unexpected item code')
    _, spend, _ = find(image, 'f7 44 02 fc ff 75', 'spending a charge', items)
    _, held, (HELD,) = find(image, '8b 46 f6 a3 @@ 8b 04 80 e4 03', 'the item in use', items)
    end = body.index(bytes.fromhex('5e5f4d4d8be51f5d4dca0200'), held)
    refresh = body.index(b'\x9a', spend)
    if body[spend + 7:spend + 11] != bytes.fromhex('804d0901') or refresh != spend + 11:
        raise ValueError('Unexpected code for an empty wand')
    REFRESH, refresh_segment = word(body, refresh + 1), image.selector_target(items, refresh + 3)
    _, wand, _ = find(image, 'f6 44 09 01 75 12 56 2b c0 50 0e e8 ?? ?? 0b c0 75 06 b9 49 00 e9', 'the wand picture', items)
    site = body.index(bytes.fromhex('ff76f6ff76f4b8ffff500ee8'), spend) + 11
    REMOVE = near(body, site)
    FREE = near(body, site + 7)
    if body[site + 3:site + 7] != bytes.fromhex('ff76f60e'):
        raise ValueError('Unexpected code for using up an item')
    # the random numbers: mov ax,850 / push ax / call
    _, roll, _ = find(image, 'b8 52 03 50 9a', 'the random item', items)
    RAND, rand_segment = word(body, roll + 5), image.selector_target(items, roll + 7)
    done = body.index(bytes.fromhex('5e5f4d4d8be51f5d4dca0800'), make)
    constants = {
        **state, 'RAND': RAND, 'MAKER': start, 'MAKER_RETURN': make + 5, 'MAKER_SPECIAL': short(body, make + 3), 'MAKER_DONE': done,
        'HERO': hero, 'SLOT_WORN': slot + 5, 'SLOT_BELT': short(body, slot + 3), 'SLOT_FOUND': body.index(bytes.fromhex('ff76f69a'), slot),
        'USE_END': end, 'SPEND_EMPTY': spend + 7, 'SPEND_ONE': short(body, spend + 5),
        'SPEND_DONE': body.index(bytes.fromhex('2bd23956fc'), spend),
        'PICTURE_UNKNOWN': wand + 6, 'PICTURE_KNOWN': short(body, wand + 4), 'PICTURE_LOAD': near(body, wand + 21), 'ICONS': ICONS,
    }
    # make + 5: the rest of the original comparisons (cmp si,15 / je)
    executable, _ = install(executable, 'ITEMS', items, constants,
                            [(make, '83fe10'), (slot, '83fb0f'), (spend, 'f74402'), (wand, 'f64409')],
                            [rand_segment] * 5, nasm)

    # the spell segment: aiming, flight, hits
    image = Image(executable)
    core, at, _ = find(image, '8b 76 08 8b c6 3d 23 00 76 03 e9', 'the spell routine') if not _spells(image) else (_spells(image), 0x1EE, None)
    body = image.body(core)
    if at != 0x1EE or body[0x369:0x36B] != b'\x8b\x1e' or body[0x165C:0x1660] != bytes.fromhex('8b4efce9') \
            or body[0x93C:0x93F] != bytes.fromhex('8b5efc') or body[0x8EE:0x8F3] != bytes.fromhex('b1068b7608') \
            or body[0x7CD] != 0xA1 or body[0x957] != 0x9A or body[0xA4D] != 0x9A or body[0x7C8] != 0x9A:
        raise ValueError('Unexpected spell segment')
    PENDING = word(body, 0x36B)
    combat = image.selector_target(core, 0xA4D + 3)
    _, roll, _ = find(image, '83 ec 06 57 56 2b ff 39 3e ?? ?? 74 21', 'the roll to hit', combat)
    _, hurt, (TO_DAMAGE,) = find(image, '77 ef 03 3e @@ 83 3e', 'the damage of a blow', combat)
    _, _, (CLOCK, _) = find(image, '2b d2 03 06 @@ 13 16 @@ 89 46 f8 89 56 fa', 'the clock')
    constants = {
        **state, 'CLOCK': CLOCK, 'RAND': RAND, 'HELD': HELD, 'HERO': hero, 'COST': word(body, 0x342), 'PENDING': PENDING,
        'MESSAGE': word(body, 0x7C9), 'REMOVE': REMOVE, 'FREE': FREE, 'REFRESH': REFRESH, 'HIT_ROLL': roll - 10,
        'CHOOSE': 0x7CD, 'CLICK_RETURN': 0x36D, 'CLICK_DONE': 0x46E, 'FLIGHT': 0x13FE, 'SHOW_FLIGHT': 0x1602,
        'FLIGHT_DRAW': near(body, 0x165F), 'ATTACK_HIT': 0x8EE, 'ATTACK_DODGE': 0x93C,
        'MAP': word(body, 0x900), 'MONSTERS': word(body, 0x917), 'ROW': word(body, 0xF03), 'COLUMN': word(body, 0xF09),
        'TO_DAMAGE': TO_DAMAGE, 'ARROW_CURSOR': word(body, 0x819), 'CURSOR': word(body, 0x81C),
        'TEXT_ARROW': TEXTS + 6, 'TEXT_AIM': TEXTS + 7, 'TEXT_EMPTY': TEXTS + 8, 'TEXT_NO_BOW': TEXTS + 9,
        'TEXT_LOADED': TEXTS + 10, 'TEXT_FULL': TEXTS + 11, 'TEXT_NOTHING': TEXTS + 12,
        'TEXT_LIT': TEXTS + 14, 'TEXT_OUT': TEXTS + 15, 'TEXT_NEXT': TEXTS + 16, 'TEXT_LAST': TEXTS + 17, 'TEXT_LOW': TEXTS + 18,
        'TEXT_NONE': TEXTS + 19,
    }
    if body[0x818] != 0xA1 or body[0x81B] != 0xA3 or image.body(combat)[roll - 10:roll] != bytes.fromhex('1e589045558bec1e8ed8') \
            or image.selector_target(core, 0x957 + 3) != rand_segment or word(body, 0x958) != RAND:
        raise ValueError('Unexpected combat code')
    messages = image.selector_target(core, 0x7C8 + 3)
    executable, entry = install(executable, 'CORE', core, constants,
                                [(None, ''), (None, ''), (0x369, body[0x369:0x36C]), (0x165C, '8b4efc'), (None, ''), (None, '')],
                                [messages, messages, rand_segment, combat, items, items, refresh_segment], nasm)
    CORE_EFFECT, CORE_QUICK, _, _, CORE_TORCH, BURN = entry[:6]

    # names and weights
    image = Image(executable)
    names, weight, _ = find(image, '8b 5e 08 c7 07 c8 00', 'the weight of a wand')
    body = image.body(names)
    _, name, (NAMES_AT,) = find(image, '81 c6 @@ 0b ff 75 ?? 39 7f 06 74', 'the names of wands', names) \
        if len(list(pattern('81 c6 @@ 0b ff 75 ?? 39 7f 06 74').finditer(body))) == 1 else _wand_names(body)
    if body[0x210:0x216] != bytes.fromhex('5e5f4d4d8be5'):
        raise ValueError('Unexpected weight code')
    executable, _ = install(executable, 'NAMES', names,
                            {'WEIGHT_RETURN': weight + 3, 'WEIGHT_DONE': 0x210, 'NAMES': NAMES_AT, 'NAME_RETURN': name + 4, 'TEXTS': TEXTS},
                            [(weight, '8b5e08'), (name, body[name:name + 3])], [], nasm)

    # the effect of an item
    image = Image(executable)
    effects, at, _ = find(image, '8b 4e 10 c7 46 f8 00 00 8b c1 48 3d ?? 00 76 03 e9', 'the effects')
    body = image.body(effects)
    if body[at + 12] >= 0xC0:
        raise ValueError('Effect number in use')
    executable, _ = install(executable, 'EFFECT', effects, {'CORE_EFFECT': CORE_EFFECT, 'EFFECT_DONE': near(body, at + 16)},
                            [(at + 16, body[at + 16:at + 19])], [core], nasm)

    # the T key
    image = Image(executable)
    keys, at, _ = find(image, '8b c6 48 3d 4f 00 76 03 e9', 'the commands')
    body = image.body(keys)
    _, table, (first_key,) = find(image, '2d 20 00 3d 5a 00 76 03 e9 ?? ?? d1 e0 93 2e ff a7 @@', 'the keys', keys)
    unused = near(body, table + 8)
    if body[unused:unused + 3] != bytes.fromhex('2bc0e9'):
        raise ValueError('Unexpected key code')
    places = {first_key + 2 * (ord(c) - 0x20): 1 if c in 'tT' else 2 for c in 'tT' * bows + 'eE' * torches}
    if any(word(body, p) != unused for p in places):
        raise ValueError('The T or the E key is already in use')
    executable, entry = install(executable, 'KEYS', keys,
                                {**state, 'CORE_QUICK': CORE_QUICK, 'CORE_TORCH': CORE_TORCH, 'COMMAND_DONE': near(body, at + 8), 'KEY_DONE': near(body, unused + 2)},
                                [(at + 8, body[at + 8:at + 11]), (None, ''), (None, '')], [core] * 2, nasm)
    body = bytearray(Image(executable).body(keys))
    for p, label in places.items():
        struct.pack_into('<H', body, p, entry[label])
    executable = relocate_segment(bytes(executable), keys, bytes(body), {}, reuse=True)

    # the Activate menu
    image = Image(executable)
    menu, at, _ = find(image, '8b 76 ee 8b 7e f2', 'the Activate menu')
    body = image.body(menu)
    entry_at = body.rfind(bytes.fromhex('837c03007472'), 0, at)
    if entry_at < 0 or body[entry_at + 6:entry_at + 9] != bytes.fromhex('8b5c03'):
        raise ValueError('Unexpected menu code')
    executable, _ = install(executable, 'MENU', menu, {'HERO': hero, 'MENU_ITEM': entry_at, 'MENU_RETURN': at + 6},
                            [(at, '8b76ee')], [], nasm)

    # shops
    image = Image(executable)
    shops, loop, _ = find(image, 'ff 46 f4 39 46 f4 7c', 'new goods in a shop')
    body = image.body(shops)
    last = loop + 8
    if body[last:last + 6] != bytes.fromhex('5e5f4d4d8be5'):
        raise ValueError('Unexpected shop code')
    ends = [m for m in pattern('ff 46 fa 83 7e fa 16 72 ?? 8b 46 ?? 5e 5f 4d').finditer(body)]
    goods = [struct.unpack('<H', g)[0] for g in re.findall(rb'\xb8\x16\x00\xf7[\x66\x6e]\x06\x05(..)', body, re.S)]
    if len(ends) != 1 or not goods or len(set(goods)) != 1:
        raise ValueError(f'Could not identify the first goods of a shop {len(ends)} {goods}')
    box = 256 - body[ends[0].start() + 11]
    fetch = ends[0].start() + 9
    add = body.rfind(b'\x9a', 0, loop)
    if image.selector_target(shops, add + 3) != items:
        raise ValueError('Unexpected shop code')
    buys, _, (sold,) = find(image, 'b8 16 00 f7 2e ?? ?? 8b d8 03 5e 08 2e 8a 87 @@ 2a e4', 'what a shop buys', shops)
    if sold != goods[0]:
        raise ValueError('Unexpected shop code')
    buys = image.body(shops).index(bytes.fromhex('8bd8035e082e8a87') + struct.pack('<H', sold)) + 5
    executable, _ = install(executable, 'SHOPS', shops,
                            {**state, 'BUYS_RETURN': buys + 5, 'FIRST_BOX': box, 'FIRST_RETURN': fetch + 3, 'REFILL_RETURN': last + 3, 'GOODS': goods[0],
                             'MAKER': start, 'ADD': word(body, add + 1), 'FREE': FREE},
                            [(fetch, body[fetch:fetch + 3]), (last, '5e5f4d'),
                             (buys, body[buys:buys + 5])], [items] * 3, nasm)

    # charges: bows have a price of their own
    image = Image(executable)
    books, used, _ = find(image, '80 3c 03 74 05 80 3c 04 75', 'the price of a charge')
    body = image.body(books)
    _, recharge, _ = find(image, '80 3c 03 75 23', 'recharging', books)
    executable, _ = install(executable, 'RECHARGE', books,
                            {'USED_WAND': short(body, used + 3), 'USED_RETURN': used + 5, 'USED_DONE': short(body, used + 8),
                             'RECHARGE_WAND': recharge + 5, 'RECHARGE_STAFF': short(body, recharge + 3),
                             'RECHARGE_DONE': body.index(bytes.fromhex('d1e7d1e7037c0e'), recharge)},
                            [(used, '803c03'), (recharge, '803c03')], [], nasm)
    executable = add_bow_icons(executable, part)
    return executable, {'burn': (core, BURN), 'core': core, 'items': items, 'arrow': near(Image(executable).body(core), 0x165C)}


def _spells(image):
    """The spell segment when More Spells is already there."""
    for n in image.code_segments():
        if b'More Spells 1\0' in image.body(n):
            return n
    return None


def _wand_names(body):
    """add si,table right after the wand's type was multiplied by four."""
    hits = [m for m in pattern('8b 5e fa 8b 57 0e d1 ea d1 ea 8a 46 f9 2a e4 8b f0 d1 e6 d1 e6 81 c6 @@').finditer(body)]
    if len(hits) < 1:
        raise ValueError('Could not identify the names of wands')
    first = hits[0]
    return None, first.end() - 4, (struct.unpack('<H', first.group(1))[0],)
