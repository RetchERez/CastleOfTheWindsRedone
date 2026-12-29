"""WASD Controls: W A S D walk (with Shift: run) and work in every "which direction?" question.

The commands that lived on those keys move to H J K L, which walked before. Arrow keys, the number pad and the
diagonal keys Y U B N stay as they are. Install it after every mod that adds a key."""
from dataclasses import replace
from color_resources import repack_resources
from ne_patch import relocate_segment, resource_entries, widen
from state import find, install
from container_fix import Image

MARKER = b'WASD Controls 1\0'
RT_MENU = 0x8004
WALK = {'w': 'k', 'a': 'h', 's': 'j', 'd': 'l'}
MOVED = {'h': 's', 'j': 'q', 'k': 'a', 'l': 'd'}   # Search, Quest Log, Skills, Disarm
LABELS = {0xA4: 'H', 0xC5: 'L', 0xE0: 'K', 0xE2: 'J'}


def installed(executable):
    return MARKER in bytes(executable)


def translate(char):
    """The key the game sees when char is typed."""
    table = {**WALK, **MOVED}
    return table.get(char) or (table[char.lower()].upper() if char.lower() in table else char)


def label_menu(types):
    changed = 0
    for key, record in list(types[RT_MENU][1].items()):
        body = record.body
        for number, letter in LABELS.items():
            mark = b'\0\0' + bytes((number, 0))
            for text in (b'&Search', b'&Disarm Trap', b'S&kills...', b'&Quest Log...'):
                if body.count(mark + text + b'\0') == 1:
                    body = body.replace(mark + text + b'\0', mark + text + b'\t' + letter.encode() + b'\0')
                    changed += 1
        types[RT_MENU][1][key] = replace(record, body=body)
    if changed < 2:
        raise ValueError('Could not identify the Verbs menu')


def apply_wasd(executable, nasm=('nasm',)):
    if installed(executable):
        raise ValueError('WASD Controls is already installed')
    image = Image(executable)
    segment, at, (PROMPT,) = find(image, '83 3e @@ 00 74 03 e9 ?? ?? 8b 46 06 2d 20 00 3d 5a 00 76 03 e9', 'the keys')
    pairs = ','.join(f'{ord(c)},{ord(translate(c))}' for low in 'wasdhjkl' for c in (low, low.upper()))
    executable, _ = install(executable, 'wasd', 'KEYS', segment, {'PROMPT': PROMPT, 'KEY_RETURN': at + 5, 'PAIRS': pairs},
                            [(at, image.body(segment)[at:at + 5])], [], nasm)
    executable = bytes(executable).replace(b'Press A for your skills', b'Press K for your skills').replace(
        b'Press Q for your Quest Log', b'Press J for your Quest Log')
    spans = sorted({(start, end) for _, start, end, _ in resource_entries(executable)})
    if any(a[1] != b[0] for a, b in zip(spans, spans[1:])):
        executable = widen(executable, 0)
    return repack_resources(executable, 1 if image.count == 32 else 2, 0, label_menu)
