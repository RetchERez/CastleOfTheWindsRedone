"""Every option of Castle of the Winds: Redone, and one function that builds the game for any choice."""

from ne_patch import drop_fast_load
from bows import apply_bows
from build import GAMES
from classes import apply_classes
from container_fix import Image
from state import find
from darkness import apply_darkness
from equip_signs import apply_equip_signs
from monster_drops import apply_monster_drops
from more_spells import apply_more_spells
from quests import apply_quests
from rebalanced import apply_rebalanced
from scenery import apply_scenery
from sounds import apply_sounds
from texts import guard_texts
from treasures import apply_treasures
from walls import apply_walls
from wasd import apply_wasd
from weather import apply_weather

BASE = ('diablo-loot', 'more-monsters', 'more-equipment', 'graphics-overhaul')
NEW = ('monster-drops', 'rebalanced', 'more-spells', 'bows', 'classes', 'side-quests', 'wasd', 'darkness', 'time-weather')
OPTIONS = (*BASE, *NEW, 'enhanced-audio')
NEEDS = {'classes': 'bows', 'side-quests': 'classes'}
THEMES = ('classic', 'warm', 'dark')


def complete(options):
    """The choice with everything it needs."""
    options = set(options)
    if unknown := options - set(OPTIONS):
        raise ValueError(f'Unknown option: {", ".join(sorted(unknown))}')
    for option in ('side-quests', 'classes'):
        if option in options:
            options.add(NEEDS[option])
    return options


def base_name(part, options, theme='classic'):
    mods = ''.join(str(int(name in options)) for name in BASE)
    return f'{part}-{mods}-{theme}-{int("enhanced-audio" in options)}'


def black_background(executable):
    """Places the hero has not seen, and all past the edge of a dungeon map, are black; Graphics Overhaul has this already, Darkness needs it too."""
    image = Image(executable)
    game = GAMES[1 if image.count == 32 else 2]
    at = image.segment(game.map_painter)[0] + game.unexplored_brush
    white, black = (b'\xff\x36' + (game.white_brush + n).to_bytes(2, 'little') for n in (0, 6))
    if executable[at:at + 4] != white:
        raise ValueError('Unexpected unexplored-map brush')
    executable = executable[:at] + black + executable[at + 4:]
    # Past the map edge: light gray on floors of type 2 (mine, fortress, castle), white outdoors. Only the first becomes black.
    start = image.segment(game.map_painter)[0]
    gray, outdoors = ((game.white_brush + n).to_bytes(2, 'little') for n in (0x1E, 0))
    edge = bytes.fromhex('027505a1') + gray + b'\xeb\x03\xa1' + outdoors + bytes.fromhex('8946e4')
    if executable[start:at].count(edge) != 1:
        raise ValueError('Unexpected brush past the map edge')
    place = executable.index(edge, start) + 4
    return executable[:place] + black[2:] + executable[place + 2:]


def dark_edge(executable):
    """Darkness: past the edge of the map all is black, never a bright wall beside explored squares."""
    image = Image(executable)
    segment, at, _ = find(image, 'f6 87 @@ 02 5b a1 @@ 74 ?? ff 76 10 ff 76 06 56 57 53 e8', 'the area outside the map')
    place = image.segment(segment)[0] + at + 9
    return executable[:place] + b'\xeb' + executable[place + 1:]


def text_count(base, options):
    """How many texts the game's own table holds: 1079 in the original, more with the names of new gear or monsters."""
    if 'more-equipment' in options:
        return 1193
    if 'more-monsters' in options:
        return 1104 if Image(base).count == 32 else 1119
    return 1079


def compose(base, options, nasm):
    """The new mods, in the one order that works, on the game with the older mods."""
    options = complete(options)
    game = base
    if 'graphics-overhaul' in options:
        game = apply_walls(apply_scenery(game), nasm)[0]
        if 'darkness' in options:
            game = dark_edge(game)
    elif 'darkness' in options:
        game = black_background(game)
    if 'rebalanced' in options:
        game = apply_rebalanced(game, nasm)[0]
    if 'more-spells' in options:
        game = apply_more_spells(game, nasm)[0]
    if options & {'bows', 'darkness'}:
        game = apply_bows(game, nasm, bows='bows' in options, torches='darkness' in options)[0]
    if 'classes' in options:
        game = apply_classes(game, nasm)[0]
    if options & {'bows', 'classes'}:
        game = apply_equip_signs(game, nasm)
    if 'side-quests' in options:
        game = apply_quests(game, nasm)[0]
    if 'wasd' in options:
        game = apply_wasd(game, nasm)
    if 'darkness' in options:
        game = apply_darkness(game, nasm)
    if 'time-weather' in options:
        game = apply_weather(game, nasm)
    if 'enhanced-audio' in options:
        game = apply_sounds(game, nasm)
    if 'monster-drops' in options:
        game = apply_monster_drops(apply_treasures(game, nasm)[0])[0]
    return drop_fast_load(guard_texts(game, text_count(base, options)))
