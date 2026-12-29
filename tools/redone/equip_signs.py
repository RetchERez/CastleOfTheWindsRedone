"""A red sign on gear the hero cannot put on right now, in the pack, floor and shop windows."""

import struct

from classes import called, modules
from container_fix import Image
from state import find, install
from texts import add_texts

TEXT_BOW = 0x7180


def apply_equip_signs(executable, nasm=('nasm',)):
    executable = add_texts(executable, TEXT_BOW, ['Leave bows and arrows in your pack; you shoot from there'])
    image = Image(executable)
    windows, drawn, _ = find(image, '89 7e d6 8d 45 50 89 46 da 8d 44 20', "an item's picture")
    _, dropped, (held,) = find(image, '8b 1e @@ 8b 1f 80 3f 10 75 ?? 8b 1e', 'the end of a move', windows)
    items, refuse, _ = find(image, 'b8 68 02 50 b8 01 00 50 9a', 'a refused place')
    _, _, (count, table) = find(image, '39 3e @@ 7e ?? 89 76 fa ba @@ 8b f2', 'the item windows', items)
    body = image.body(items)
    call = body.index(bytes.fromhex('837e060074'), refuse - 0x153)
    weigh = called(image, items, call - 5)
    _, _, (hero,) = find(image, '8b 46 0e 89 46 fc 8b d8 8b 1f a1 @@ 39 46 fc', 'the weight rule', items)
    known = modules(executable)
    gdi, user = known[b'GDI'], known[b'USER']
    executable, _ = install(
        executable, 'equip_signs', 'DRAW', windows,
        {'HERO': hero, 'HELD': held, 'WINDOWS': table - 0x0F, 'WINDOWS_COUNT': count, 'WEIGH': weigh[1],
         'DRAWN_RETURN': drawn + 6, 'DROPPED_RETURN': dropped + 4},
        [(drawn, '897ed68d4550'), (dropped, image.body(windows)[dropped:dropped + 4])], [weigh[0]], nasm,
        imports=[(gdi, 61), (gdi, 87), (gdi, 45), (gdi, 45), (gdi, 24), (gdi, 20), (gdi, 19), (gdi, 45), (gdi, 45), (gdi, 69), (user, 125)])
    executable, _ = install(executable, 'equip_signs', 'REFUSE', items, {'TEXT_BOW': TEXT_BOW, 'REFUSE_RETURN': refuse + 3},
                            [(refuse, 'b86802')], [], nasm)
    return executable
