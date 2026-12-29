"""More Spells: seven new spells to learn, from level-ups and spell books, in either game."""

import re
import struct

import assembler
from container_fix import Image, redirect, unique
from ne_patch import relocate_segment
from spell_icons import add_spell_icons
from texts import add_texts

MARKER = b'More Spells 1\0'
RECORDS = 40                # the game keeps room for 40 and saves 40, but only fills 36
TEXTS = 0x7000
# number: name text, level, base mana, menu (0 attack, 1 defense, 2 healing, 3 movement, 4 divination), time, color, picture
SPELLS = {
    21: (573, 3, 4, 0, 50, 0, 3),               # Drain Life
    22: (807, 4, 5, 2, 50, 8, 11),              # Restoration
    34: (820, 4, 5, 3, 50, 0, 2),               # Teleport Away: complete in the game, but never offered
    36: (TEXTS, 2, 3, 0, 50, 4, 17),            # Thunderclap
    37: (TEXTS + 1, 3, 4, 3, 50, 0, 2),         # Haste
    38: (TEXTS + 2, 4, 6, 0, 50, 0, 0),         # Slumber
    39: (TEXTS + 3, 5, 6, 4, 300, 16, 0),       # Magic Map
}
NAMES = ['Thunderclap', 'Haste', 'Slumber', 'Magic Map']
MONSTER_ONLY = (32, 33, 35)                     # Create Traps, Haste Monster, Clone Monster
UNKNOWN, RESERVED = 0xFF, 0xFE


def pattern(text):
    return re.compile(b''.join(b'(..)' if t == '@@' else b'.' if t == '??' else re.escape(bytes.fromhex(t))
                               for t in text.split()), re.S)


def find(image, text, what):
    hits = [(n, m) for n in image.code_segments() for m in pattern(text).finditer(image.body(n))]
    if len(hits) != 1:
        raise ValueError(f'Could not identify {what}')
    (segment, match), = hits
    return segment, match.start(), [struct.unpack('<H', g)[0] for g in match.groups()]


def jump(start, code, target):
    return code + b'\xe9' + struct.pack('<H', (target - (start + len(code) + 3)) & 0xFFFF)


def assemble(constants, nasm):
    return assembler.assemble('more_spells', constants, nasm)


def add_effects(executable, nasm):
    """The spells themselves, and room for 40 in the menus."""
    image = Image(executable)
    segment, at, _ = find(image, '8b 76 08 8b c6 3d 23 00 76 03 e9', 'the spell routine')
    body = bytearray(image.body(segment))
    if at != 0x1EE:
        raise ValueError('Unexpected spell segment')

    def word(offset, opcode):
        opcode = bytes.fromhex(opcode)
        if body[offset - len(opcode):offset] != opcode:
            raise ValueError(f'Unexpected spell code at {offset:#x}')
        return struct.unpack_from('<H', body, offset)[0]

    spells = word(0x18, 'bb')
    for site, opcode in ((0x28, '83fa'), (0x4DB, 'c746fa'), (0x627, 'bf'), (0x6CA, '83ff'), (0x754, '83fa'), (0x7A0, '83f9')):
        wide = site in (0x4DB, 0x627)
        if body[site - len(opcode) // 2:site] != bytes.fromhex(opcode) or body[site] != 0x20 or (wide and body[site + 1]):
            raise ValueError(f'Unexpected spell list limit at {site:#x}')
        body[site] = RECORDS
    if body[0x697:0x699] != b'\x77\x34':
        raise ValueError('Unexpected spell choice code')
    body[0x698] = 0x2B                          # a spell that is too hard is skipped, the list goes on
    cost = unique(bytes(body), bytes.fromhex('83c60c81fe') + struct.pack('<H', spells + 36 * 12), 'the spell cost list')
    struct.pack_into('<H', body, cost + 5, spells + RECORDS * 12)

    sleep = body.index(bytes.fromhex('b10 68b5e08d3e3035e06'.replace(' ', '')), 0x3020)
    if sleep != 0x302A or body[0x8EE:0x8F3] != bytes.fromhex('b1068b7608') or body[0x2F67:0x2F6B] != bytes.fromhex('804c0102'):
        raise ValueError('Unexpected spell effects')
    sight = body.index(b'\x9a', body.index(bytes.fromhex('8a44162ae4508a441750a0'), sleep))
    effect, timer, message = 0x262, 0xF46, 0x56
    level = word(0xF30, 'a1')
    height = word(0xE4E, '3b06')
    constants = {
        'ORIGIN': len(body), 'CAST_RETURN': 0x1F3, 'CAST_AIMED': 0x272, 'CAST_DONE': 0x312,
        'AIMED_RETURN': 0x383, 'AIMED_DONE': 0x46E, 'PENDING': word(0x381, 'a1'),
        'ATTACK_HIT': 0x8EE, 'SLEEP_HIT': sleep, 'FLIGHT': 0x13FE, 'SHOW_FLIGHT': 0x1602, 'REVEAL': 0x2F12,
        'MAP': word(0x900, '81c6'), 'MONSTERS': word(0x917, '8b9f'), 'ROW': word(0xF03, 'a0'), 'COLUMN': word(0xF09, 'a0'),
        'MAP_ROWS': height, 'MAP_COLUMNS': word(0xE5B, '3b06'), 'LEVEL': level, 'DRAINED': level - 0x14,
        'TIMER_NEXT': word(0xF22, 'b8'), 'TIMER_LIST': word(0xF26, 'b8'),
        'EFFECT': word(effect + 1, '9a'), 'MESSAGE': word(message + 1, '9a'), 'SIGHT': word(sight + 1, '9a'),
        'NAME_DRAIN': 573, 'NAME_THUNDERCLAP': TEXTS, 'DRAIN_DAMAGE': 10, 'THUNDER_DAMAGE': 8,
    }
    if word(timer + 1, '9a') != 0:
        raise ValueError('Unexpected timer call')
    code = assemble(constants, nasm)
    entry = struct.unpack_from('<8H', code)
    redirect(body, 0x1EE, bytes.fromhex('8b7608'), entry[0])
    redirect(body, 0x380, bytes(body[0x380:0x383]), entry[1])
    target = lambda site: image.selector_target(segment, site + 3)
    selectors = dict(zip(entry[2:8], (target(timer), target(effect), target(effect), target(effect), target(sight), target(message))))
    return relocate_segment(bytes(executable), segment, bytes(body) + code, selectors, reuse=True), segment, spells


def widen_lists(executable, spells):
    """Level-ups, spell books and a new game know the new spells too."""
    first, end = spells, spells + RECORDS * 12

    def edit(text, what, change):
        nonlocal executable
        image = Image(executable)
        segment, at, words = find(image, text, what)
        body = bytearray(image.body(segment))
        extra = change(body, at, words) or b''
        executable = relocate_segment(bytes(executable), segment, bytes(body) + extra, {}, reuse=True)

    def expect(words, *wanted):
        if tuple(words) != wanted:
            raise ValueError('Unexpected spell list address')

    # a new level: is there anything left to learn? (sar ax,1 / cmp al,[si] / jb / cmp byte [si+2],-1 / je / add / cmp / jb)
    def level_up(body, at, words):
        expect(words, first + 2 + 32 * 12)
        body[at + 5] = 0x06                                  # too hard: look at the next one
        struct.pack_into('<H', body, at + 17, end + 2)
    edit('d1 f8 3a 04 72 4e 80 7c 02 ff 74 0b 83 c6 0c 81 fe @@ 72 e8', 'the level-up choice', level_up)

    # the chosen line of the list -> spell number
    def choice(body, at, words):
        level = struct.unpack_from('<H', Image(executable).body(spell_segment), 0xF30)[0]
        start = len(body)
        code = bytes.fromhex('807f04ff7514')                 # cmp byte [bx+4],-1 / jne next
        code += b'\xa1' + struct.pack('<H', level) + bytes.fromhex('d1f8 7501 40 3a4702 7207')
        # mov ax,[level] / sar ax,1 / jnz / inc ax / cmp al,[bx+2] / jb next
        code += bytes.fromhex('8bc7 4f 0bc0 740c')           # mov ax,di / dec di / or ax,ax / jz done
        code += bytes.fromhex('83c30c 41 83f928 7cdd')       # next: add bx,12 / inc cx / cmp cx,40 / jl
        code += bytes.fromhex('b92000')                      # nothing chosen: a spell nobody can learn
        code = jump(start, code, at + 22)
        redirect(body, at, bytes.fromhex('807f04ff'), start)
        return code
    edit('80 7f 04 ff 75 07 8b c7 4f 0b c0 74 09 83 c3 0c 41 83 f9 24 7c ea', 'the spell choice list', choice)

    # spell books: any spell the depth allows
    def books(body, at, words):
        expect(words, first + 2 + 32 * 12, first + 4)
        roll = at + 18
        body[at:at + 6] = b'\xbf' + struct.pack('<H', RECORDS) + b'\xeb' + bytes([roll - at - 5]) + b'\x90'
        check = body.index(b'\x80\xbf' + struct.pack('<H', first + 4) + b'\xfe', roll)
        back = check + 7 + struct.unpack_from('<b', body, check + 6)[0]
        if body[check + 5] != 0x74 or back != roll:
            raise ValueError('Unexpected spell book code')
        start = len(body)
        code = bytes(body[check:check + 5]) + bytes.fromhex('740e')              # reserved: roll again
        code += b'\x8a\x87' + struct.pack('<H', first + 2) + bytes.fromhex('2ae4 3b46fa 7703')  # level > [bp-6]: roll again
        code = jump(start, code, check + 7)
        assert len(code) == 21
        code = jump(start, code, roll)
        redirect(body, check, bytes(body[check:check + 7]), start)
        return code
    edit('8a 07 2a e4 3b c2 77 0a 47 83 c3 0c 81 fb @@ 72 ee 57 9a ?? ?? ?? ?? 8b f0 8b d8 d1 e3 03 de d1 e3 d1 e3 80 bf @@ fe 74 e7',
         'the spell books', books)

    def new_game(body, at, words):
        expect(words, first, first + 36 * 12)
        struct.pack_into('<H', body, at + 18, end)
    edit('be @@ 80 7c 04 fe 74 04 c6 44 04 ff 83 c6 0c 81 fe @@ 72 ed', 'the new game', new_game)
    return executable


def repair_loaded(executable, spells):
    """A loaded game holds the 40 records as they were; older saves have blanks where the new spells are."""
    image = Image(executable)
    segment, at, _ = find(image, 'b8 28 00 50 b9 0c 00 51 b9 ' + ' '.join(f'{b:02x}' for b in struct.pack('<H', spells)) +
                          ' 51 9a ?? ?? ?? ?? 83 c4 08 3d 28 00 74 03 e9 ?? ?? ff 76 f2 b8 0a 00', 'loading the spells')
    body = bytearray(image.body(segment))
    site = at + 28
    start = len(body)
    code = bytearray(bytes.fromhex('5657 be0000 2e8b3c 0bff 742d'))     # push si / push di / mov si,table / next: mov di,cs:[si] / or di,di / jz rest
    code += bytes.fromhex('8a4504 833d00 7404 3cfe 7502 b0ff')          # mov al,[di+4] / blank or reserved -> not learned yet
    code += bytes.fromhex('8ae0 83c602 b90600 1e07 fc f32ea5')          # mov ah,al / add si,2 / mov cx,6 / push ds / pop es / cld / rep movsw cs
    code += bytes.fromhex('8865f8 ebd8')                                # mov [di-8],ah / jmp next
    end = len(code)
    code[11] = end - 12
    code[-1] = (5 - end) & 0xFF
    for number in MONSTER_ONLY:
        code += b'\xc6\x06' + struct.pack('<HB', spells + 12 * number + 4, RESERVED)
    code += bytes.fromhex('5f5e ff76f2')
    code = bytearray(jump(start, bytes(code), site + 3))
    struct.pack_into('<H', code, 3, start + len(code))
    for number, values in SPELLS.items():
        code += struct.pack('<H', spells + 12 * number) + record(values)
    code += b'\0\0'
    redirect(body, site, bytes.fromhex('ff76f2'), start)
    return relocate_segment(bytes(executable), segment, bytes(body) + bytes(code), {}, reuse=True)


def record(values):
    name, level, base, menu, time, color, picture = values
    return struct.pack('<H4BHHH', name, level, base, UNKNOWN, menu, time, color, picture)


def fill_records(executable, spells):
    """The list the program starts with; it lies in the data segment and keeps its size."""
    image = Image(executable)
    start, size, _ = image.segment(image.count)
    result = bytearray(executable)
    for number in range(36, RECORDS):
        if any(result[start + spells + 12 * number:start + spells + 12 * number + 12]):
            raise ValueError('The spare spell records are in use')
    for number, values in SPELLS.items():
        at = start + spells + 12 * number
        result[at:at + 12] = record(values)
    for number in MONSTER_ONLY:
        result[start + spells + 12 * number + 4] = RESERVED
    return bytes(result)


spell_segment = None


def apply_more_spells(executable, nasm=('nasm',)):
    """Either game, original or already modded."""
    global spell_segment
    image = Image(executable)
    if any(MARKER in image.body(n) for n in image.code_segments()):
        raise ValueError('More Spells is already installed')
    executable = add_texts(executable, TEXTS, NAMES)
    executable, spell_segment, spells = add_effects(executable, nasm)
    executable = widen_lists(executable, spells)
    executable = repair_loaded(executable, spells)
    executable = fill_records(executable, spells)
    return add_spell_icons(executable, 1 if image.count == 32 else 2), {'segment': spell_segment, 'spells': spells}
