"""Read and write the dialog boxes and menus of a Win16 program."""

import struct
from dataclasses import dataclass, replace

RT_MENU, RT_DIALOG = 0x8004, 0x8005
CLASSES = {'BUTTON': 0x80, 'EDIT': 0x81, 'STATIC': 0x82, 'LISTBOX': 0x83, 'SCROLLBAR': 0x84, 'COMBOBOX': 0x85}


@dataclass
class Control:
    kind: object                    # one of CLASSES, a number, or the name of the game's own class
    identity: int
    x: int
    y: int
    width: int
    height: int
    style: int
    text: object = ''
    extra: bytes = b''


@dataclass
class Dialog:
    style: int
    x: int
    y: int
    width: int
    height: int
    title: object
    controls: list
    menu: object = ''
    window: object = ''
    font: object = None


def _read(data, at):
    if data[at] == 0xFF:
        return struct.unpack_from('<H', data, at + 1)[0], at + 3
    end = data.index(0, at)
    return data[at:end].decode('latin1'), end + 1


def _write(value):
    return b'\xff' + struct.pack('<H', value) if isinstance(value, int) else value.encode('latin1') + b'\0'


def read_dialog(data):
    style, count, x, y, width, height = struct.unpack_from('<IB4h', data)
    at, names = 13, []
    for _ in range(3):
        value, at = _read(data, at)
        names.append(value)
    font = None
    if style & 0x40:
        size = struct.unpack_from('<H', data, at)[0]
        name, at = _read(data, at + 2)
        font = size, name
    controls = []
    for _ in range(count):
        cx, cy, cw, ch, identity, look = struct.unpack_from('<4hHI', data, at)
        at += 14
        if data[at] & 0x80:
            kind, at = data[at], at + 1
        else:
            kind, at = _read(data, at)
        text, at = _read(data, at)
        extra = data[at + 1:at + 1 + data[at]]
        at += 1 + data[at]
        controls.append(Control(kind, identity, cx, cy, cw, ch, look, text, bytes(extra)))
    return Dialog(style, x, y, width, height, names[2], controls, names[0], names[1], font), at


def write_dialog(box):
    result = bytearray(struct.pack('<IB4h', box.style, len(box.controls), box.x, box.y, box.width, box.height))
    for value in (box.menu, box.window, box.title):
        result += _write(value)
    if box.style & 0x40:
        result += struct.pack('<H', box.font[0]) + _write(box.font[1])
    for c in box.controls:
        kind = CLASSES.get(c.kind, c.kind)
        result += struct.pack('<4hHI', c.x, c.y, c.width, c.height, c.identity, c.style)
        result += bytes((kind,)) if isinstance(kind, int) else _write(kind)
        result += _write(c.text) + bytes((len(c.extra),)) + c.extra
    return bytes(result)


def change_dialog(types, identity, change):
    records = types[RT_DIALOG][1]
    record = records[0x8000 | identity]
    box, end = read_dialog(record.body)
    if write_dialog(box) != record.body[:end]:
        raise ValueError(f'Dialog {identity:#x} cannot be rewritten')
    change(box)
    records[0x8000 | identity] = replace(record, body=write_dialog(box))


def add_dialog(types, identity, box, like):
    records = types[RT_DIALOG][1]
    if 0x8000 | identity in records:
        raise ValueError(f'Dialog {identity:#x} already exists')
    records[0x8000 | identity] = replace(records[0x8000 | like], offset=-1, identity=0x8000 | identity, body=write_dialog(box))


def add_menu_items(types, before, items):
    """Put (number, text) lines in front of an existing command, wherever it is in a menu."""
    mark = struct.pack('<HH', 0, before)
    changed = 0
    for key, record in list(types[RT_MENU][1].items()):
        if record.body.count(mark) != 1:
            continue
        at = record.body.index(mark)
        lines = b''.join(struct.pack('<HH', 0, number) + text.encode('latin1') + b'\0' for number, text in items)
        types[RT_MENU][1][key] = replace(record, body=record.body[:at] + lines + record.body[at:])
        changed += 1
    if changed != 1:
        raise ValueError(f'Could not identify the menu ({changed})')
