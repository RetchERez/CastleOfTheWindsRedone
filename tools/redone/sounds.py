"""Sounds of the Redone mods, for games that have Enhanced Audio."""

from container_fix import Image
from state import add_state, install, pattern

TITLE = 'bb 01 00 31 f6 e8'


def apply_sounds(executable, nasm=('nasm',)):
    """Let Enhanced Audio hear the mods; a game without it stays as it is."""
    image = Image(executable)
    sites = [(n, m.start()) for n in image.code_segments() for m in pattern(TITLE).finditer(image.body(n))]
    if not sites:
        return executable
    (segment, site), = sites
    executable, info = add_state(executable, nasm)
    return install(executable, 'sounds', 'TITLE', segment, {'STATE': info['state'], 'TITLE_RETURN': site + 5},
                   [(site, 'bb010031f6')], [], nasm)[0]
