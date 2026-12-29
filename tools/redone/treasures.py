"""Named treasures for either game: ten lie on certain floors, five belong to the bosses.

A floor is only built once, so each treasure exists once in a hero's life. A boss
carries its treasure in place of one of its five random things. The strength
follows what the game itself can make at that depth; none is cursed."""

from build import GAMES
from container_fix import Image
from classes import word
from state import find, install

MARKER = b'Treasures 1\0'
HIT, DAMAGE, ARMOR, STRENGTH, INTELLIGENCE, CONSTITUTION, DEXTERITY = range(1, 8)
FIRE, COLD, SPEED, DISPLACEMENT = 0x23, 0x24, 0x3C, 0x48
FLOOR, BOSS = 0, 1
DESTROY, INSERT = 0x66, 0x162        # in the segment of the item maker, the same in both games

# part, where, floor or kind, name, category, type, what it adds, what it adds to the price
TREASURES = (
    (1, FLOOR, 5, "Brokk's Hammer", 6, 11, ((HIT, 5), (DAMAGE, 2)), 4500),
    (1, FLOOR, 12, "Idunn's Ring", 13, 4, ((CONSTITUTION, 5), (ARMOR, 5)), 7000),
    (1, FLOOR, 15, "Mimir's Helm", 9, 3, ((ARMOR, 5), (INTELLIGENCE, 10)), 8000),
    (1, FLOOR, 18, "Skofnung", 6, 16, ((HIT, 10), (DAMAGE, 3)), 12000),
    (1, BOSS, 0x4A, "Hrungnir's Shield", 8, 9, ((ARMOR, 10), (CONSTITUTION, 5)), 14000),
    (2, FLOOR, 6, "Gauntlets of Ull", 11, 1, ((ARMOR, 5), (DEXTERITY, 10), (HIT, 5)), 12000),
    (2, FLOOR, 10, "Grid's Staff", 6, 5, ((HIT, 10), (DAMAGE, 3), (INTELLIGENCE, 15)), 16000),
    (2, FLOOR, 13, "Boots of Vidar", 14, 1, ((ARMOR, 12), (STRENGTH, 5)), 15000),
    (2, FLOOR, 16, "Svalin", 8, 11, ((ARMOR, 10), (FIRE, 1)), 20000),
    (2, FLOOR, 21, "Draupnir", 13, 1, ((ARMOR, 5), (STRENGTH, 5), (INTELLIGENCE, 5), (CONSTITUTION, 5), (DEXTERITY, 5)), 22000),
    (2, FLOOR, 25, "Gram", 6, 16, ((HIT, 15), (DAMAGE, 5), (FIRE, 1)), 30000),
    (2, BOSS, 0x84, "Mantle of Utgard", 12, 4, ((DISPLACEMENT, 1), (ARMOR, 10), (INTELLIGENCE, 5)), 15000),
    (2, BOSS, 0x85, "Rungnir's Mace", 6, 15, ((HIT, 10), (DAMAGE, 4), (STRENGTH, 5)), 20000),
    (2, BOSS, 0x86, "Crown of Thrym", 9, 4, ((ARMOR, 10), (COLD, 1), (CONSTITUTION, 5)), 25000),
    (2, BOSS, 0x87, "Boots of Thiassa", 14, 6, ((SPEED, 25), (ARMOR, 10), (DEXTERITY, 10)), 25000),
)


def data(part):
    mine = [t for t in TREASURES if t[0] == part]
    lines = ['treasures: dw ' + ', '.join(f't{i}' for i in range(len(mine))) + ', 0']
    for i, (_, where, key, name, category, kind, bonuses, price) in enumerate(mine):
        if len(name) > 30:
            raise ValueError(f'{name!r} is too long')
        lines.append(f't{i}: db {where}, {key}, {category}, {kind}\n    dw {price}, n{i}\n    db {len(bonuses)}, '
                     + ', '.join(f'{b}, {n}' for b, n in bonuses))
        lines.append(f'n{i}: db "{name}", 0')
    return '\n'.join(lines) + '\ndb "Treasures 1", 0\n'


def apply_treasures(executable, nasm=('nasm',)):
    image = Image(executable)
    if any(MARKER in image.body(n) for n in image.code_segments()):
        raise ValueError('Treasures is already installed')
    part = 1 if image.count == 32 else 2
    game = GAMES[part]
    floors, filled, (flags,) = find(image, '0e e8 ?? ?? 0e e8 ?? ?? 0e e8 ?? ?? 80 26 @@ 7f 5e 5f', 'the end of a new floor')
    filled += 12
    making, things, _ = find(image, '89 7e f6 2b d2 0b f6 7f 03 e9 ?? ?? 89 76 f8 89 56 fa 8b fa', 'the random things of a monster')
    things += 12
    walking, rows, (ROWS, _, _) = find(image, '39 06 @@ 75 17 c7 06 @@ 00 00 83 3e @@ 01 75 05 9a', 'the edge of the map')
    body = image.body(walking)
    COLUMNS = word(body, body.index(bytes.fromhex('3906'), rows + 40) + 2)
    _, _, (MAP,) = find(image, '8b 46 0e 2d @@ b9 03 00 99 f7 f9', 'the map')
    _, test, _ = find(image, '8b 7e 06 8b 35 81 e6 ff 00 56 9a', 'which squares can be walked on', walking)
    start = bytes.fromhex('1e589045558bec')
    walkable = body.rindex(start, 0, test)
    printer = find(image, 'ff 36 @@ 1e ff 76 08 b8 @@ 1e 50 2b c0 50 9a', 'a line below the map')
    writing = image.body(printer[0]).rindex(start, 0, printer[1])
    maker = game.factory
    if game.reward != walking:
        raise ValueError('Unexpected item services')
    for segment, offset in (maker, (maker[0], INSERT), (maker[0], DESTROY), (maker[0], game.add_attribute), game.new_name, game.rng, (walking, game.floor_append)):
        if image.body(segment)[offset:offset + 7] != start:
            raise ValueError('Unexpected item services')
    executable, words = install(
        executable, 'treasures', 'FLOORS', floors,
        {'TREASURE_DATA': '"treasure_data.tmp.inc"', 'FLOOR': 0x96, 'FLAGS': flags, 'FILLED_RETURN': filled + 5,
         'ROWS': ROWS, 'COLUMNS': COLUMNS, 'MAP': MAP, 'WALKABLE': walkable, 'MAKER': maker[1], 'ADD': game.add_attribute,
         'NAME': game.new_name[1], 'RAND': game.rng[1], 'APPEND': game.floor_append, 'PRINT': writing},
        [(filled, image.body(floors)[filled:filled + 5]), None],
        [maker[0], maker[0], game.new_name[0], game.rng[0], walking, walking, printer[0]], nasm,
        includes={'treasure_data.tmp.inc': data(part)})
    executable, _ = install(executable, 'treasures', 'BOSS', making,
                            {'E_BOSS': words[1], 'INSERT': INSERT, 'DESTROY': DESTROY, 'BOSS_RETURN': things + 8},
                            [(things, '8976f88956fa8bfa')], [floors, maker[0], maker[0]], nasm)
    return executable, {'floors': floors, 'monsters': making, 'maker': maker}
