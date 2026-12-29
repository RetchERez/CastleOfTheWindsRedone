"""Assemble the pieces of the mods, with NASM or without it.

Every piece is assembled for one game: addresses in that game are given as constants.
On the player's PC there is no NASM. There a Library gives the same bytes: for each piece
it holds the code once, and where each address goes. `learn` finds those places by
assembling the piece again with one address changed at a time."""

import hashlib
import json
from pathlib import Path
import shlex
import struct
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LOW, HIGH = 0x80, 0xFF7F                    # an address; anything else is a small number or a switch
STEP = 0x0111                               # changes both bytes of a word


_shells = {}


def run(nasm, options):
    """NASM in this folder. In WSL one shell stays open: starting it takes longer than the assembling."""
    nasm = tuple(nasm)
    if 'wsl' not in nasm[0]:
        subprocess.run([*nasm, *options], check=True, cwd=HERE, stdin=subprocess.DEVNULL)
        return
    shell = _shells.get(nasm)
    if not shell or shell.poll() is not None:
        shell = _shells[nasm] = subprocess.Popen([*nasm[:-1], 'sh'], cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    shell.stdin.write((shlex.join([nasm[-1], *options]) + ' </dev/null >&2; echo $?\n').encode())
    shell.stdin.flush()
    if (code := int(shell.stdout.readline())):
        raise subprocess.CalledProcessError(code, nasm)


def assemble(source, constants, nasm, piece='', includes=None):
    """`nasm` is the command, or something that answers in its place."""
    includes = includes or {}
    if callable(nasm):
        return nasm(source, piece, constants, includes)
    with TemporaryDirectory(dir=HERE) as stage:
        stage = Path(stage)
        for name, text in includes.items():
            (stage / name).write_text(text, encoding='ascii', newline='\n')
        run(nasm, ['-f', 'bin', '-w+error', f'-I{stage.name}/', *([f'-DPIECE_{piece}'] if piece else []),
                   *(f'-D{k}={v}' for k, v in constants.items()), '-o', f'{stage.name}/out.bin', source + '.asm'])
        return (stage / 'out.bin').read_bytes()


def address(value):
    return isinstance(value, int) and LOW <= value <= HIGH


def identity(source, piece, constants, includes, frozen=()):
    """What a template is for: everything but the addresses."""
    fixed = {k: 'address' if address(v) and k not in frozen else v for k, v in sorted(constants.items())}
    text = json.dumps([source, piece, fixed, sorted(includes.items())])
    return hashlib.sha256(text.encode()).hexdigest()[:24]


def learn(source, piece, constants, includes, nasm):
    """(names that cannot be left open, template)"""
    base = assemble(source, constants, nasm, piece, includes)
    places, frozen = {}, []
    for name, value in sorted(constants.items()):
        if not address(value):
            continue
        step = STEP if value + STEP <= HIGH else -STEP
        try:
            other = assemble(source, {**constants, name: value + step}, nasm, piece, includes)
        except subprocess.CalledProcessError:
            frozen.append(name)
            continue
        found, at = [], 0
        while len(other) == len(base) and at < len(base):
            if other[at] != base[at]:
                words = [struct.unpack_from('<H', b, at)[0] for b in (base, other)] if at + 1 < len(base) else (0, 0)
                times = next((t for t in (1, -1, 2, -2) if (words[1] - words[0]) & 0xFFFF == t * step & 0xFFFF), None)
                if times is None:
                    break
                found.append((at, times))
                at += 1
            at += 1
        if at < len(base) or len(other) != len(base):
            frozen.append(name)
        else:
            places[name] = [value, found]
    return frozen, {'code': base.hex(), 'places': {k: v for k, v in places.items() if v[1]}}


class Library:
    """Answers like NASM from learned templates. With `nasm` it learns what it does not know yet."""

    def __init__(self, data=None, nasm=None):
        self.data = data or {'frozen': {}, 'templates': {}}
        self.nasm, self.asked = nasm, 0

    def __call__(self, source, piece, constants, includes):
        self.asked += 1
        frozen = self.data['frozen'].get(source + ' ' + piece, [])
        key = identity(source, piece, constants, includes, frozen)
        if key not in self.data['templates']:
            if not self.nasm:
                raise LookupError(f'No code for {source} {piece}')
            found, template = learn(source, piece, constants, includes, self.nasm)
            if set(found) - set(frozen):
                frozen = self.data['frozen'][source + ' ' + piece] = sorted({*frozen, *found})
                key = identity(source, piece, constants, includes, frozen)
            self.data['templates'][key] = template
        template = self.data['templates'][key]
        code = bytearray.fromhex(template['code'])
        for name, (value, places) in template['places'].items():
            for at, times in places:
                word = struct.unpack_from('<H', code, at)[0]
                struct.pack_into('<H', code, at, (word + times * (constants[name] - value)) & 0xFFFF)
        return bytes(code)
