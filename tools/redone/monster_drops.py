"""Give each kind of monster its own drops, in either chapter and with any Redone mod.

The game decides what a monster carries when the monster is created. This
module adds a table to that routine, so a Bandit can carry a short sword and a
Vampire carries jewellery. The table is in `monster_drops.json`.

1. Before the original drop: a monster whose profile replaces it skips it
2. When the monster is complete: every rule of its profile is rolled, and the
   items go into the same container the game uses for coins and stolen things
3. With Diablo Loot: its weapon or armor drop is chosen from the monster's own
   list, and monsters that would not carry gear drop none

Bosses keep their original drops. More Equipment items are only used when that
mod is installed. More Monsters creatures are in the table and are never
looked up without that mod.
"""

import json
from pathlib import Path
import re
import struct

from container_fix import LOCAL_LOCK, LOCAL_UNLOCK, Assembly, Image, redirect
from ne_patch import relocate_segment

HERE = Path(__file__).resolve().parent
TABLE = HERE / 'monster_drops.json'
ROSTER = (HERE / 'more_monsters' / 'roster.json', HERE / 'roster.json')
FIRST_NEW_MONSTER = {1: 0x4B, 2: 0x89}
BOSS = 0x10
EXACT, WORKING = 0x40, 0x02     # item factory flags
DROP_START = re.compile(rb'\x83\x7d\x08\x00\x75\x03\xe9(..)\xb8\x04\x00\x50\x9a', re.S)
DROP_SKIP = bytes.fromhex('897ef6 8bf7 c744080000 ff76f0 9a')
COINS = re.compile(rb'\xff\xb7(..)\xb8\x12\x00\x50\x57\x2b\xc0\x50\x9a(..)', re.S)
REWARD = re.compile(rb'\x80\x7d\x16\x40\x73(.)\x80\x7d\x17\x40\x73.', re.S)
REWARD_KIND = re.compile(rb'\x50\x6a\x02\x9a....(\x83\xc0\x06|\xe9..)', re.S)
MARKER = b'Monster Drops 1\0'
MORE_EQUIPMENT = b'Hunting Knife'
BOWS = b'Bows 1\0'                   # install Bows first, so that archers can carry them


class Listing(Assembly):
    """The shared assembler plus words that hold the offset of a label."""

    def refer(self, text, name):
        self.emit(text)
        self.items.append(('refer', name))

    def build(self):
        sites, position, plain = [], self.origin, Assembly(self.origin)
        size = {'label': 0, 'short': 2, 'near': 3, 'kernel': 5, 'far': 5, 'refer': 2}
        for item in self.items:
            if item[0] == 'refer':
                sites.append((position - self.origin, item[1]))
                plain.items.append(('bytes', b'\0\0'))
            else:
                plain.items.append(item)
            position += len(item[1]) if item[0] == 'bytes' else size[item[0]]
        body, labels, selectors, imports = plain.build()
        body = bytearray(body)
        for site, name in sites:
            struct.pack_into('<H', body, site, labels[name])
        return bytes(body), labels, selectors, imports


def parse_item(text):
    """Return the mod it needs ('+' More Equipment, '~' Bows, or '') and (category, type, factory flags)."""
    found = re.fullmatch(r'([+~]?)(\d+):(\d+!?|\*) .+', text)
    if not found:
        raise ValueError(f'Unreadable item {text!r}')
    category, kind = int(found[2]), found[3]
    if kind == '*':
        return found[1], (category, 0, WORKING if category else 0)
    if (kind.rstrip('!') == '0') != kind.endswith('!'):
        raise ValueError(f'Type 0 is the broken version and needs an exclamation mark: {text!r}')
    return found[1], (category, int(kind.rstrip('!')), EXACT)


def load_table(part, equipment, bows=False):
    """Return (pools, profiles, monster id -> profile name) for one chapter."""
    table = json.loads(TABLE.read_text(encoding='utf-8'))
    pools = {}
    for name, items in table['pools'].items():
        parsed = [parse_item(item) for item in items]
        pools[name] = [item for needs, item in parsed if {'+': equipment, '~': bows, '': True}[needs]]
        if not 0 < len(pools[name]) < 256:
            raise ValueError(f'Pool {name!r} has no usable size')
    for name, profile in table['profiles'].items():
        for chance, pool in profile['rules']:
            if not 1 <= chance <= 100 or pool not in pools:
                raise ValueError(f'Profile {name!r} has a bad rule')
        if profile['gear'] and any(item[0] not in (6, 7) for item in pools[profile['gear']]):
            raise ValueError(f'Profile {name!r} may only list weapons and body armor as gear')
    monsters = {number: profile for number, profile in table['monsters'][str(part)].values()}
    roster = next(path for path in ROSTER if path.is_file())
    present = [entry['name'] for entry in json.loads(roster.read_text(encoding='utf-8')) if entry[f'part{part}']]
    for number, name in enumerate(present, FIRST_NEW_MONSTER[part]):
        if name in table['more_monsters']:
            monsters[number] = table['more_monsters'][name]
    unknown = set(monsters.values()) - table['profiles'].keys()
    if unknown:
        raise ValueError(f'Unknown profiles {sorted(unknown)}')
    return pools, table['profiles'], monsters


def only(matches, what):
    if len(matches) != 1:
        raise ValueError(f'Could not identify {what}')
    return matches[0]


def locate(image):
    """Find the drop routine, the game services it uses, and Diablo Loot when present."""
    found = [(number, match) for number in image.code_segments()
             for match in DROP_START.finditer(image.body(number))]
    segment, match = only(found, 'the monster drop routine')
    body = image.body(segment)
    start = match.start()
    skip = start + 9 + struct.unpack('<h', match[1])[0]
    if body[skip:skip + len(DROP_SKIP)] != DROP_SKIP:
        raise ValueError('The monster drop routine is not the original one')

    if body[skip + 10 + 0x18:skip + 10 + 0x1D] != bytes.fromhex('8b46f0 5e5f'):
        raise ValueError('The end of the monster routine is not the original one')

    def service(call):
        if body[call] != 0x9A:
            raise ValueError('Expected a far call in the drop routine')
        return image.selector_target(segment, call + 3), struct.unpack_from('<H', body, call + 1)[0]

    coins = only(list(COINS.finditer(body, start, skip)), 'the coin drop')
    factory = coins.end() - 3
    where = {'segment': segment, 'start': start, 'have': start + 9, 'skip': skip, 'join': skip + 10, 'done': skip + 10 + 0x18,
             'part': 1 if image.count == 32 else 2, 'depth': struct.unpack('<H', coins[1])[0],
             'random': service(start + 13), 'container': service(start + 0x22), 'factory': service(factory),
             'insert': service(factory + 0x1C), 'destroy': service(factory + 0x29), 'reward': None}
    if where['insert'][1] != 0x162 or where['destroy'][1] != 0x66 or where['container'][1] != 0xA8:
        raise ValueError('Unexpected item services in the drop routine')

    rewards = [(number, match) for number in image.code_segments() for match in REWARD.finditer(image.body(number))]
    if rewards:
        number, match = only(rewards, 'the Diablo Loot drop')
        code = image.body(number)
        kind = REWARD_KIND.search(code, match.end(), match.end() + 80)
        if not kind:
            raise ValueError('Could not identify the Diablo Loot item choice')
        upgrade = code.find(bytes.fromhex('50 31c0 8a4516 50'), match.end(), match.end() + 130)
        if upgrade < 0 or code[upgrade - 5] != 0x9A:
            raise ValueError('Could not identify the Diablo Loot rarity step')
        make = kind.start(1) + 8            # the item factory call
        if code[make] != 0x9A:
            raise ValueError('Could not identify the Diablo Loot item call')
        where['reward'] = {
            'segment': number, 'site': kind.start(1), 'original': kind[1], 'make': make,
            'finish': match.end(1) + match[1][0],
            'enhance': (image.selector_target(number, upgrade - 2),
                        struct.unpack_from('<H', code, upgrade - 4)[0])}
    return where


def drop_code(origin, where, pools, profiles, monsters):
    a = Listing(origin)
    a.items.append(('bytes', MARKER))
    used = sorted(set(monsters.values()))
    limit = max(monsters) + 1

    def pick_from_pool():                   # si = address of a pool; leaves the item address in bx
        a.emit('2e 8a04 32e4 50')           # mov al, cs:[si] / xor ah, ah / push ax
        a.far(*where['random'])
        a.emit('8bd8 d1e3 03d8 03de 43')    # bx = si + 3 * ax + 1

    a.label('before')                       # di = the new monster, locked
    a.near(0xE8, 'profile')
    a.short(0x74, 'original')               # jz: not in the table
    a.emit(f'837e08{BOSS:02x}')               # cmp word [bp+8], 0x10
    a.short(0x74, 'original')
    a.emit('2e f60701')                     # test byte cs:[bx], 1
    a.short(0x75, 'original')               # jnz: keep the original drop
    a.emit('c745080000')                    # mov word [di+8], 0
    a.near(0xE9, where['join'])
    a.label('original')
    a.emit('837d0800')                      # the replaced instructions
    a.short(0x75, 'has_drop')
    a.near(0xE9, where['skip'])
    a.label('has_drop')
    a.near(0xE9, where['have'])

    a.label('after')                        # the monster is complete, a thief has its purse
    a.emit(f'837e08{BOSS:02x}')
    a.short(0x74, 'leave')
    a.emit('8b5ef0 8b3f')                   # mov bx, [bp-0x10] / mov di, [bx]
    a.near(0xE8, 'profile')
    a.short(0x74, 'leave')
    a.emit('53 ff76f0')                     # push bx / push the monster handle
    a.kernel(LOCAL_LOCK)                    # making items may move an unlocked monster
    a.emit('8bf8 5b')                       # mov di, ax / pop bx
    a.emit('8d7703')                        # lea si, [bx+3]: the first rule
    a.near(0xE8, 'roll')
    a.emit('ff76f0')
    a.kernel(LOCAL_UNLOCK)
    a.label('leave')
    a.emit('8b46f0')                        # the replaced instruction
    a.near(0xE9, where['done'] + 3)

    a.label('profile')                      # di = monster; bx = its profile; zero flag set when none
    a.emit('8a5d01 32ff')                   # mov bl, [di+1] / xor bh, bh
    a.emit('81fb' + struct.pack('<H', limit).hex())
    a.short(0x73, 'no_profile')             # jae
    a.emit('d1e3')
    a.refer('2e 8b9f', 'types')             # mov bx, cs:[bx+types]
    a.emit('85db c3')                       # test bx, bx / ret
    a.label('no_profile')
    a.emit('33db c3')

    a.label('roll')                         # di = monster, si = rules
    a.emit('2e 803c00')                     # cmp byte cs:[si], 0
    a.short(0x75, 'rule')
    a.emit('c3')
    a.label('rule')
    a.emit('6a64')
    a.far(*where['random'])
    a.emit('2e 3a04')                       # cmp al, cs:[si]
    a.short(0x72, 'hit')                    # jb
    a.label('next')
    a.emit('83c603')
    a.short(0xEB, 'roll')
    a.label('hit')
    a.emit('56 2e 8b7401')                  # push si / mov si, cs:[si+1]: the pool
    pick_from_pool()
    a.emit('8bf3 5b 53')                    # mov si, bx / pop bx / push bx (keeps the rule on the stack)
    a.emit('b82400 f72e9600 8bd8')          # floor record, as the game does it
    a.emit('ffb7' + struct.pack('<H', where['depth']).hex())
    a.emit('2e 8a04 32e4 50')               # category
    a.emit('2e 8a4401 50')                  # type
    a.emit('2e 8a4402 50')                  # flags
    a.far(*where['factory'])
    a.emit('85c0')
    a.short(0x74, 'rule_done')
    a.emit('8bf0')                          # mov si, ax: the item
    if where['reward']:
        a.emit('56')
        a.far(*where['reward']['enhance'])  # does nothing for anything but plain gear
    a.emit('837d0800')
    a.short(0x75, 'has_container')
    a.far(*where['container'])
    a.emit('894508 85c0')
    a.short(0x74, 'discard')
    a.label('has_container')
    a.emit('56 ff7508 6aff 6a00')
    a.far(*where['insert'])
    a.emit('85c0')
    a.short(0x75, 'rule_done')
    a.label('discard')
    a.emit('56')
    a.far(*where['destroy'])
    a.label('rule_done')
    a.emit('5e')
    a.short(0xEB, 'next')

    if where['reward']:
        a.label('gear')                     # far; di = monster; ax = 0 no profile, 0xffff nothing, or type:category
        a.near(0xE8, 'profile')
        a.short(0x75, 'known')
        a.emit('33c0 cb')
        a.label('known')
        a.emit('2e 8b4701 85c0')            # mov ax, cs:[bx+1]
        a.short(0x75, 'armed')
        a.emit('48 cb')                     # dec ax / retf
        a.label('armed')
        a.emit('56 8bf0')
        pick_from_pool()
        a.emit('2e 8b07 5e cb')             # mov ax, cs:[bx] / pop si / retf

    a.label('types')
    for number in range(limit):
        if number in monsters:
            a.refer('', 'profile ' + monsters[number])
        else:
            a.emit('0000')
    needed = []
    for name in used:
        profile = profiles[name]
        a.label('profile ' + name)          # byte flags, word gear pool, rules, 0
        a.emit('01' if profile['keep'] else '00')
        wanted = [pool for _, pool in profile['rules']]
        if profile['gear'] and where['reward']:
            a.refer('', 'pool ' + profile['gear'])
            wanted.append(profile['gear'])
        else:
            a.emit('0000')
        for chance, pool in profile['rules']:
            a.refer(f'{chance:02x}', 'pool ' + pool)
        a.emit('00')
        needed += [pool for pool in wanted if pool not in needed]
    for name in needed:
        a.label('pool ' + name)
        a.emit(f'{len(pools[name]):02x}')
        a.items.append(('bytes', b''.join(bytes(item) for item in pools[name])))
    return a.build()


def gear_code(origin, reward, target):
    """Inside Diablo Loot: ax = 0 or 1 from its own roll, the floor is already pushed, di = monster."""
    a = Listing(origin)
    a.emit('50')
    a.far(*target)
    a.emit('85c0')
    a.short(0x75, 'themed')
    a.emit('58')
    if reward['original'][0] == 0xE9:       # More Equipment continues here
        distance = struct.unpack('<h', reward['original'][1:])[0]
        a.near(0xE9, (reward['site'] + 3 + distance) & 0xFFFF)
    else:
        a.emit('83c006')
        a.near(0xE9, reward['site'] + 3)
    a.label('themed')
    a.emit('5b 33f6 40')                    # drop the roll / xor si, si / inc ax
    a.short(0x74, 'nothing')
    a.emit('48 8bd0 32f6 52')               # dec ax / push the category
    a.emit('8ac4 32e4 50')                  # push the type
    a.emit(f'6a{EXACT:02x}')
    a.near(0xE9, reward['make'])
    a.label('nothing')
    a.emit('58')                            # the floor
    a.near(0xE9, reward['finish'])
    return a.build()


def has_monster_drops(executable):
    return MARKER in executable


def apply_monster_drops(executable):
    """Return the executable with Monster Drops, plus a short report."""
    if has_monster_drops(executable):
        raise ValueError('Monster Drops is already installed')
    image = Image(executable)
    where = locate(image)
    equipment = MORE_EQUIPMENT in executable
    pools, profiles, monsters = load_table(where['part'], equipment, BOWS in executable)
    segment = where['segment']
    body = bytearray(image.body(segment))
    payload, labels, selectors, imports = drop_code(len(body), where, pools, profiles, monsters)
    start, done = where['start'], where['done']
    redirect(body, start, bytes(body[start:start + 9]), labels['before'])
    redirect(body, done, bytes.fromhex('8b46f0'), labels['after'])
    result = relocate_segment(bytes(image.data), segment, bytes(body) + payload, selectors, imports, reuse=True)
    reward = where['reward']
    if reward:
        image = Image(result)
        body = bytearray(image.body(reward['segment']))
        extra, _, selectors, imports = gear_code(len(body), reward, (segment, labels['gear']))
        redirect(body, reward['site'], reward['original'], len(body))
        result = relocate_segment(result, reward['segment'], bytes(body) + extra, selectors, imports, reuse=True)
    return result, {**where, 'more_equipment': equipment, 'size': len(payload), 'labels': labels}


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    changed, report = apply_monster_drops(args.source.read_bytes())
    args.output.write_bytes(changed)
    print({key: value for key, value in report.items() if key != 'labels'})
