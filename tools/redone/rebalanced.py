"""Rebalanced: fairer numbers for what is already in the game. Nothing here makes monsters harder."""

import struct

import assembler
from container_fix import Image, redirect, unique
from ne_patch import relocate_segment

MARKER = b'Rebalanced 1\0'
# mov [si+4],cl / cmp cl,1 / jge / mov byte [si+4],1 / add si,12
COST_END = bytes.fromhex('884c0480f9017d04c644040183c60c')


def apply_spell_costs(executable):
    """A new spell costs its base cost at most, not half as much again; levels still make it cheaper."""
    image = Image(executable)
    if any(MARKER in image.body(n) for n in image.code_segments()):
        raise ValueError('Rebalanced is already installed')
    found = [n for n in image.code_segments() if image.body(n).count(COST_END) == 1]
    if len(found) != 1:
        raise ValueError('Could not identify the spell cost routine')
    segment, = found
    body = bytearray(image.body(segment))
    site, start = body.index(COST_END), len(body)
    code = bytes.fromhex('8a4403'      # mov al,[si+3]   base cost
                         '3ac87e02'    # cmp cl,al / jle
                         '8ac8'        # mov cl,al
                         '80f9017d02b101'  # at least 1
                         '884c04')     # mov [si+4],cl
    code += b'\xe9' + struct.pack('<H', (site + 12 - (start + len(code) + 3)) & 0xFFFF)
    redirect(body, site, COST_END[:12], start)
    return relocate_segment(bytes(executable), segment, bytes(body) + code + MARKER, {}, reuse=True), segment


def assemble(name, constants, nasm):
    return assembler.assemble(name, constants, nasm)


def apply_levels(executable, nasm=('nasm',)):
    """Every step of Constitution and Intelligence counts, and a new level heals drained attributes."""
    image = Image(executable)
    gain = bytes.fromhex('98 8b f0 83 fe 38 7e 15'.replace(' ', ''))
    found = [n for n in image.code_segments() if image.body(n).count(gain) == 1]
    if len(found) != 1:
        raise ValueError('Could not identify the level routine')
    segment, = found
    body = bytearray(image.body(segment))
    gain_hp = body.index(gain) - 3
    constitution = struct.unpack_from('<H', body, gain_hp + 1)[0]
    gain_mana = gain_hp + 0x44
    lose_hp = unique(bytes(body), b'\xa0' + struct.pack('<H', constitution) + bytes.fromhex('988946fc3d38007e13'), 'the level loss')
    lose_mana = lose_hp + 0x1F
    intelligence = b'\xa0' + struct.pack('<H', constitution - 1) + b'\x98'
    for site in (gain_mana, lose_mana):
        if body[site:site + 4] != intelligence:
            raise ValueError('Unexpected attribute code')
    cost = gain_hp + 0x127
    if body[cost] != 0x9A:
        raise ValueError('Unexpected code at the spell cost call')
    cost_segment = image.selector_target(segment, cost + 3)
    cost_routine = struct.unpack_from('<H', body, cost + 1)[0]
    if COST_END[:3] not in image.body(cost_segment)[cost_routine:cost_routine + 0x80]:
        raise ValueError('Could not identify the spell cost call')
    # the effect routine: mov cx,[bp+16] / mov word [bp-8],0 / mov ax,cx / dec ax / cmp ax,165
    pattern = bytes.fromhex('8b4e10c746f800008bc1483d')
    effects = [(n, image.body(n).index(pattern)) for n in image.code_segments() if pattern in image.body(n)]
    if len(effects) != 1:
        raise ValueError('Could not identify the effect routine')
    effect_segment, at = effects[0]
    effect_routine = image.body(effect_segment).rindex(bytes.fromhex('1e58904555'), 0, at)
    start = len(body)
    code = assemble('levels', {
        'ORIGIN': start, 'CONSTITUTION': constitution, 'INTELLIGENCE': constitution - 1,
        'GAIN_HP_RETURN': gain_hp + 0x44, 'GAIN_MANA_RETURN': gain_mana + 0x2F,
        'LOSE_HP_RETURN': lose_hp + 0x1F, 'LOSE_MANA_RETURN': lose_mana + 0x1F,
        'NEW_LEVEL_RETURN': cost + 5, 'COST_ROUTINE': cost_routine, 'EFFECT_ROUTINE': effect_routine}, nasm)
    entry = struct.unpack_from('<7H', code)
    for site, target in zip((gain_hp, gain_mana, lose_hp, lose_mana), entry):
        redirect(body, site, bytes(body[site:site + 3]), target)
    # only the opcode and offset of the call change, so its place in the fixup chain stays valid
    body[cost:cost + 3] = b'\xe9' + struct.pack('<H', (entry[4] - cost - 3) & 0xFFFF)
    selectors = {entry[5]: effect_segment, entry[6]: cost_segment}
    return (relocate_segment(bytes(executable), segment, bytes(body) + code, selectors, reuse=True),
            {'segment': segment, 'gain': gain_hp, 'lose': lose_hp, 'constitution': constitution,
             'effect': (effect_segment, effect_routine), 'cost': (cost_segment, cost_routine)})


def apply_attributes(executable, nasm=('nasm',)):
    """The same rule when an attribute changes, so rings, potions and drains always add up."""
    image = Image(executable)
    start = bytes.fromhex('83fe3c7e058d44c4eb08')      # cmp si,60 / jle / lea ax,[si-60] / jmp
    found = [n for n in image.code_segments() if image.body(n).count(start) == 1]
    if len(found) != 1:
        raise ValueError('Could not identify the attribute routine')
    segment, = found
    body = bytearray(image.body(segment))
    base = body.index(start)
    sites = {'strength': base, 'intelligence': base + 0x2E, 'constitution': base + 0x86, 'dexterity': base + 0x14C}
    heads = {'strength': '83fe3c', 'intelligence': '83fe40', 'constitution': '83fe38', 'dexterity': '8b5e06'}
    checks = {base + 0x20: 'f76e060106', base + 0x3F: 'f7ebf72e', base + 0x9F: 'f72e', base + 0xD7: '2bc0509a',
              base + 0x159: '0106', base + 0x167: '0106', base + 0x180: '5e5f4d4d'}
    for at, wanted in [(sites[k], heads[k]) for k in sites] + list(checks.items()):
        if body[at:at + len(wanted) // 2] != bytes.fromhex(wanted):
            raise ValueError('Unexpected attribute bonus code')
    carry = unique(bytes(body), bytes.fromhex('83fe307615b9e803f7e10580442bd205a86113d28946fa'), 'the carrying capacity')
    sites['capacity'] = carry
    level = struct.unpack_from('<H', body, base + 0xA1)[0]
    hp_max = struct.unpack_from('<H', body, base + 0xA7)[0]
    hp = struct.unpack_from('<H', body, base + 0xAB)[0]
    code = assemble('attributes', {
        'ORIGIN': len(body), 'LEVEL': level, 'HP_MAX': hp_max, 'HP': hp,
        'DEFENSE': struct.unpack_from('<H', body, base + 0x15B)[0], 'HIT': struct.unpack_from('<H', body, base + 0x169)[0],
        'STRENGTH_RETURN': base + 0x20, 'INTELLIGENCE_RETURN': base + 0x3F,
        'CONSTITUTION_RETURN': base + 0xD7, 'DEXTERITY_RETURN': base + 0x180,
        'CAPACITY_RETURN': carry + 0x14}, nasm)
    for (name, site), target in zip(sites.items(), struct.unpack_from('<5H', code)):
        redirect(body, site, bytes(body[site:site + 3]), target)
    return relocate_segment(bytes(executable), segment, bytes(body) + code, {}, reuse=True), {'segment': segment, 'level': level}


def apply_helm(executable):
    """Part II: the Helm of Storms no longer swallows runes and teleports, so the way home can be short."""
    image = Image(executable)
    # do you carry item 9:8 / if not, go on
    check = bytes.fromhex('b8090050b80800502bc0509a')
    begin, land = bytes.fromhex('0bc07406b80204e9'), bytes.fromhex('0bc07416b8020450')
    found = [n for n in image.code_segments() if begin in image.body(n) and land in image.body(n)]
    if len(found) != 1:
        raise ValueError('Could not identify the teleport checks')
    segment, = found
    body = bytearray(image.body(segment))
    for tail in (begin, land):
        at = unique(bytes(body), tail, 'the Helm of Storms check')
        if body[at - 16:at - 4] != check:
            raise ValueError('Unexpected Helm of Storms check')
        body[at + 2] = 0xEB         # je -> jmp
    return relocate_segment(bytes(executable), segment, bytes(body), {}, reuse=True), segment


def apply_shops(executable, level):
    """Part II: new stock follows the hero from level 15 up to 25, so late money has something to buy."""
    image = Image(executable)
    roll = bytes.fromhex('b80f00509a')
    after = bytes.fromhex('4050ff76f82bc050b80200509a')
    found = [n for n in image.code_segments() if image.body(n).count(after) == 1]
    if len(found) != 1:
        raise ValueError('Could not identify the shop stock')
    segment, = found
    body = bytearray(image.body(segment))
    site = body.index(after) - 9
    if body[site:site + 5] != roll:
        raise ValueError('Unexpected shop stock code')
    start = len(body)
    code = (b'\xa1' + struct.pack('<H', level)     # mov ax,[level]
            + bytes.fromhex('3d0f007d03b80f00'      # at least 15
                            '3d19007e03b81900'))    # at most 25
    code += b'\xe9' + struct.pack('<H', (site + 3 - (start + len(code) + 3)) & 0xFFFF)
    redirect(body, site, roll[:3], start)
    return relocate_segment(bytes(executable), segment, bytes(body) + code, {}, reuse=True), segment


def apply_rebalanced(executable, nasm=('nasm',)):
    """Either game, original or already modded."""
    second = Image(executable).count != 32
    executable, levels = apply_levels(executable, nasm)     # recognises the untouched cost routine
    executable, attributes = apply_attributes(executable, nasm)
    executable, spells = apply_spell_costs(executable)
    report = {'spells': spells, 'levels': levels, 'attributes': attributes}
    if second:
        executable, report['helm'] = apply_helm(executable)
        executable, report['shops'] = apply_shops(executable, attributes['level'])
    return executable, report
