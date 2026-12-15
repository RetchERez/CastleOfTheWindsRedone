"""Keep container slots clean and let saves with an unnamed item finish.

The original game trusts LocalAlloc and LocalReAlloc to hand back zero-filled
memory, including the spare bytes at the end of a block. Wine leaves those
spare bytes as they were, so a new belt can start with leftover bytes in its
last slot. The game then treats them as an item, and the save routine stops
with "Can't write to save file" when that item sits in the inventory.

This module changes a game executable in three places. It works on the
original games and on Redone builds, in both chapters and every theme.

1. Every game call to LocalAlloc and LocalReAlloc goes through a wrapper that
   clears the bytes between the requested size and the real block size
2. The save routine accepts an item whose name is an empty string
3. Both loaders (the save file and the stored levels) drop a slot entry that
   is not an item: category 0, a category above 20, or a name that is an
   empty string

The payload is small, so it is written here as annotated bytes. It needs no
assembler. `test_container_fix.py` checks the listing with Capstone.
"""

import struct

from ne_patch import relocate_segment

KERNEL = 1
LOCAL_ALLOC, LOCAL_REALLOC, LOCAL_LOCK, LOCAL_UNLOCK, LOCAL_SIZE = 5, 6, 8, 9, 10
ZEROINIT, MODIFY = 0x40, 0x80
HIGHEST_CATEGORY = 20

# End of the routine that writes an item name: compare the bytes written with the length.
NAME_TAIL = bytes.fromhex('83c4083bc674022bc05e5f4d4d8be51f5d4dca0400')
# Container loader: store the child handle, stop on failure, step to the next slot.
CHILD_STORE = bytes.fromhex('8944030bc0741083c6053b76fa72e3')
# Stored level loader: step to the next slot after an item has been unpacked.
UNPACK_STEP = bytes.fromhex('83c6053b76f87303e950ff')


class Assembly:
    """Two-pass layout for a short position-dependent payload."""

    def __init__(self, origin):
        self.origin = origin
        self.items = []

    def label(self, name):
        self.items.append(('label', name))

    def emit(self, text):
        self.items.append(('bytes', bytes.fromhex(text)))

    def short(self, opcode, name):
        self.items.append(('short', opcode, name))

    def near(self, opcode, target):
        """A 16-bit relative jump or call to a label or to a fixed segment offset."""
        self.items.append(('near', opcode, target))

    def kernel(self, ordinal):
        self.items.append(('kernel', ordinal))

    def far(self, segment, offset):
        self.items.append(('far', segment, offset))

    def build(self):
        size = {'label': 0, 'short': 2, 'near': 3, 'kernel': 5, 'far': 5}
        labels = {}
        position = self.origin
        for item in self.items:
            if item[0] == 'label':
                labels[item[1]] = position
            position += len(item[1]) if item[0] == 'bytes' else size[item[0]]
        body = bytearray()
        selectors = {}
        imports = {}
        for item in self.items:
            here = self.origin + len(body)
            kind = item[0]
            if kind == 'bytes':
                body += item[1]
            elif kind == 'short':
                distance = labels[item[2]] - (here + 2)
                if not -128 <= distance <= 127:
                    raise ValueError(f'Short jump to {item[2]} is out of range')
                body += bytes((item[1], distance & 0xFF))
            elif kind == 'near':
                target = labels[item[2]] if isinstance(item[2], str) else item[2]
                body += bytes((item[1],)) + struct.pack('<H', (target - (here + 3)) & 0xFFFF)
            elif kind == 'kernel':
                imports[here + 1] = (KERNEL, item[1])
                body += b'\x9a\xff\xff\x00\x00'
            elif kind == 'far':
                selectors[here + 3] = item[1]
                body += b'\x9a' + struct.pack('<H', item[2]) + b'\xff\xff'
        return bytes(body), labels, selectors, imports


def heap_wrappers(origin):
    a = Assembly(origin)

    a.label('realloc')              # far pascal (handle, size, flags)
    a.emit('55 8bec')               # push bp / mov bp, sp
    a.emit('ff760a ff7608 ff7606')  # push handle, size, flags
    a.kernel(LOCAL_REALLOC)
    a.emit('85c0')                  # test ax, ax
    a.short(0x74, 'realloc_done')   # jz: the game handles the failure
    a.emit(f'f64606 {MODIFY:02x}')    # test byte [bp+6], MODIFY
    a.short(0x75, 'realloc_done')   # jnz: only the flags changed
    a.emit(f'f64606 {ZEROINIT:02x}')  # test byte [bp+6], ZEROINIT
    a.short(0x74, 'realloc_done')
    a.emit('ff7608 50')             # push size / push ax (handle)
    a.near(0xE8, 'clear_tail')
    a.label('realloc_done')
    a.emit('5d ca0600')             # pop bp / retf 6

    a.label('alloc')                # far pascal (flags, size)
    a.emit('55 8bec')
    a.emit('ff7608 ff7606')         # push flags, size
    a.kernel(LOCAL_ALLOC)
    a.emit('85c0')
    a.short(0x74, 'alloc_done')
    a.emit(f'f64608 {ZEROINIT:02x}')  # test byte [bp+8], ZEROINIT
    a.short(0x74, 'alloc_done')
    a.emit('ff7606 50')             # push size / push ax (handle)
    a.near(0xE8, 'clear_tail')
    a.label('alloc_done')
    a.emit('5d ca0400')             # pop bp / retf 4

    a.label('clear_tail')           # near (handle at [bp+4], size at [bp+6]); returns the handle
    a.emit('55 8bec 57')            # push bp / mov bp, sp / push di
    a.emit('ff7604')
    a.kernel(LOCAL_SIZE)            # ax = real size of the block
    a.emit('8bc8 2b4e06')           # mov cx, ax / sub cx, [bp+6]
    a.short(0x76, 'clear_done')     # jbe: no spare bytes
    a.emit('51 ff7604')             # push cx / push handle
    a.kernel(LOCAL_LOCK)            # ax = address
    a.emit('59 85c0')               # pop cx / test ax, ax
    a.short(0x74, 'clear_done')
    a.emit('8bf8 037e06')           # mov di, ax / add di, [bp+6]
    a.emit('1e 07 32c0 fc f3aa')    # push ds / pop es / xor al, al / cld / rep stosb
    a.emit('ff7604')
    a.kernel(LOCAL_UNLOCK)
    a.label('clear_done')
    a.emit('8b4604 5f 5d c20400')   # mov ax, [bp+4] / pop di / pop bp / ret 4
    return a.build()


def save_fixes(origin, name_tail, child_store, unpack_step, destroy):
    a = Assembly(origin)

    a.label('name_written')         # ax = bytes written, si = name length
    a.emit('3bc6')                  # cmp ax, si
    a.short(0x75, 'name_failed')
    a.emit('b80100')                # mov ax, 1: an empty name is not a write error
    a.near(0xE9, name_tail + 6)
    a.label('name_failed')
    a.near(0xE9, name_tail + 4)     # the game's own "sub ax, ax"

    a.label('junk')                 # near; ax = item handle; carry set when it is not an item
    a.emit('8bd8 8b1f')             # mov bx, ax / mov bx, [bx]
    a.emit('f6470980')              # test byte [bx+9], 0x80
    a.short(0x75, 'real')           # a container
    a.emit('8a0f 84c9')             # mov cl, [bx] / test cl, cl
    a.short(0x74, 'not_real')
    a.emit('80f9' + f'{HIGHEST_CATEGORY:02x}')
    a.short(0x77, 'not_real')
    a.emit('8b5f06 85db')           # mov bx, [bx+6] / test bx, bx
    a.short(0x74, 'real')           # no name
    a.emit('8b1f 803f00')           # mov bx, [bx] / cmp byte [bx], 0
    a.short(0x75, 'real')
    a.label('not_real')
    a.emit('f9 c3')                 # stc / ret
    a.label('real')
    a.emit('f8 c3')                 # clc / ret

    a.label('child_loaded')         # save file loader: ax = child handle or 0, si = slot
    a.emit('85c0')
    a.short(0x74, 'keep')
    a.near(0xE8, 'junk')
    a.short(0x73, 'keep')
    a.emit('50')                    # push ax
    a.far(*destroy)                 # the game's own item release
    a.emit('33c0 894403')           # xor ax, ax / mov [si+3], ax
    a.near(0xE9, child_store + 7)   # next slot
    a.label('keep')
    a.emit('894403 0bc0')           # the two replaced instructions
    a.near(0xE9, child_store + 5)

    a.label('child_unpacked')       # stored level loader: si = slot, its item is complete
    a.emit('8b4403 85c0')           # mov ax, [si+3] / test ax, ax
    a.short(0x74, 'next')
    a.near(0xE8, 'junk')
    a.short(0x73, 'next')
    a.emit('50')
    a.far(*destroy)
    a.emit('c744030000')            # mov word [si+3], 0
    a.label('next')
    a.emit('83c605 3b76f8')         # the two replaced instructions
    a.near(0xE9, unpack_step + 6)
    return a.build()


class Image:
    def __init__(self, data):
        self.data = bytearray(data)
        if self.data[:2] != b'MZ':
            raise ValueError('Expected a DOS executable header')
        self.ne = struct.unpack_from('<I', self.data, 0x3C)[0]
        if self.data[self.ne:self.ne + 2] != b'NE':
            raise ValueError('Expected a Windows NE executable')
        self.count = struct.unpack_from('<H', self.data, self.ne + 0x1C)[0]
        self.table = self.ne + struct.unpack_from('<H', self.data, self.ne + 0x22)[0]
        self.shift = struct.unpack_from('<H', self.data, self.ne + 0x32)[0]

    def segment(self, number):
        sector, size, flags, _ = struct.unpack_from('<HHHH', self.data, self.table + 8 * (number - 1))
        return sector << self.shift, (size or 0x10000) if sector else 0, flags

    def body(self, number):
        start, size, _ = self.segment(number)
        return bytes(self.data[start:start + size])

    def records(self, number):
        start, size, flags = self.segment(number)
        if not flags & 0x0100:
            return []
        first = start + size
        return [first + 2 + 8 * index for index in range(struct.unpack_from('<H', self.data, first)[0])]

    def code_segments(self):
        return [number for number in range(1, self.count + 1)
                if self.segment(number)[1] and not self.segment(number)[2] & 1]

    def kernel_chains(self, number, ordinal):
        """Fixup records in a segment for one KERNEL ordinal, with every call site."""
        start, size, _ = self.segment(number)
        result = []
        for record in self.records(number):
            kind, flags, source, module, target = struct.unpack_from('<BBHHH', self.data, record)
            if flags & 3 != 1 or module != KERNEL or target != ordinal:
                continue
            if kind != 3 or flags != 1:
                raise ValueError('Unexpected KERNEL fixup form')
            sites = []
            while source != 0xFFFF:
                if source in sites or source + 4 > size:
                    raise ValueError('Invalid fixup chain')
                sites.append(source)
                source = struct.unpack_from('<H', self.data, start + source)[0]
            result.append((record, sites))
        return result

    def retarget(self, number, ordinal, segment, offset):
        """Point a segment's calls to one KERNEL ordinal at a routine in the game."""
        start = self.segment(number)[0]
        changed = 0
        for record, sites in self.kernel_chains(number, ordinal):
            for index, site in enumerate(sites):
                if self.data[start + site - 1] != 0x9A:
                    raise ValueError('Expected a far call at the fixup')
                link = sites[index + 1] + 2 if index + 1 < len(sites) else 0xFFFF
                struct.pack_into('<HH', self.data, start + site, offset, link)
            struct.pack_into('<BBHHH', self.data, record, 2, 0, sites[0] + 2, segment, 0)
            changed += len(sites)
        return changed

    def selector_target(self, number, source):
        start, size, _ = self.segment(number)
        for record in self.records(number):
            kind, flags, head, target, _ = struct.unpack_from('<BBHHH', self.data, record)
            if kind != 2 or flags != 0:
                continue
            seen = set()
            while head != 0xFFFF and head not in seen and head + 2 <= size:
                if head == source:
                    return target & 0xFF
                seen.add(head)
                head = struct.unpack_from('<H', self.data, start + head)[0]
        raise ValueError('The item release call has no selector fixup')


def unique(body, pattern, what):
    first = body.find(pattern)
    if first < 0 or body.find(pattern, first + 1) >= 0:
        raise ValueError(f'Could not identify {what}')
    return first


def locate(image):
    """Find the segments and offsets by their code, so both chapters and all themes work."""
    code = image.code_segments()
    uses = {number: {ordinal for ordinal in (LOCAL_ALLOC, LOCAL_REALLOC, LOCAL_SIZE)
                     if image.kernel_chains(number, ordinal)} for number in code}
    runtime = [number for number in code if uses[number] == {LOCAL_ALLOC, LOCAL_REALLOC, LOCAL_SIZE}]
    allocators = [number for number in code if LOCAL_ALLOC in uses[number] and number not in runtime]
    savers = [number for number in code
              if all(pattern in image.body(number) for pattern in (NAME_TAIL, CHILD_STORE, UNPACK_STEP))]
    if len(runtime) != 1 or len(allocators) != 1 or len(savers) != 1:
        raise ValueError('This executable is not a supported Castle of the Winds build')
    save = savers[0]
    body = image.body(save)
    name_tail = unique(body, NAME_TAIL, 'the name writer') + 3
    child_store = unique(body, CHILD_STORE, 'the container loader')
    unpack_step = unique(body, UNPACK_STEP, 'the stored level loader')
    release = body.find(bytes.fromhex('ff74039a'), child_store, child_store + 0x60)
    if release < 0:
        raise ValueError('Could not identify the item release call')
    destroy = (image.selector_target(save, release + 6), struct.unpack_from('<H', body, release + 4)[0])
    return {'runtime': runtime[0], 'allocator': allocators[0], 'save': save,
            'name_tail': name_tail, 'child_store': child_store, 'unpack_step': unpack_step,
            'destroy': destroy}


def redirect(body, offset, expected, destination):
    if body[offset:offset + len(expected)] != expected:
        raise ValueError(f'Unexpected instruction bytes at {offset:#06x}')
    body[offset:offset + 3] = b'\xe9' + struct.pack('<H', (destination - offset - 3) & 0xFFFF)
    body[offset + 3:offset + len(expected)] = b'\x90' * (len(expected) - 3)


def apply_container_fix(executable):
    """Return the executable with the three changes, plus a short report."""
    image = Image(executable)
    where = locate(image)
    allocator = where['allocator']
    origin = image.segment(allocator)[1]
    payload, labels, selectors, imports = heap_wrappers(origin)

    calls = 0
    for number in image.code_segments():
        if number != where['runtime']:
            calls += image.retarget(number, LOCAL_REALLOC, allocator, labels['realloc'])
    allocations = image.retarget(allocator, LOCAL_ALLOC, allocator, labels['alloc'])
    if not calls or allocations != 1:
        raise ValueError('Unexpected memory calls in this executable')
    result = relocate_segment(bytes(image.data), allocator, image.body(allocator) + payload, selectors, imports, reuse=True)

    image = Image(result)
    save = where['save']
    body = bytearray(image.body(save))
    origin = len(body)
    payload, labels, selectors, imports = save_fixes(origin, where['name_tail'], where['child_store'],
                                                     where['unpack_step'], where['destroy'])
    redirect(body, where['name_tail'], bytes.fromhex('3bc67402'), labels['name_written'])
    redirect(body, where['child_store'], bytes.fromhex('8944030bc0'), labels['child_loaded'])
    redirect(body, where['unpack_step'], bytes.fromhex('83c6053b76f8'), labels['child_unpacked'])
    result = relocate_segment(result, save, bytes(body) + payload, selectors, imports, reuse=True)
    return result, {**where, 'realloc_calls': calls}


if __name__ == '__main__':
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    fixed, report = apply_container_fix(args.source.read_bytes())
    args.output.write_bytes(fixed)
    print(report)
