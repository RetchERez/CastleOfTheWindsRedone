"""The new doors, furniture and traps: python -m unittest tools/redone/test_scenery.py"""

import os
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import scenery
import walls

BASES = Path(os.environ.get('COTW_BASES', 'dist/v14/bases'))


class Drawings(unittest.TestCase):
    def test_every_picture_is_32_by_32_and_survives_a_round_trip(self):
        other = scenery.gate()                           # any picture will do as the original
        for _, draw in scenery.PICTURES:
            grid = draw(other) if draw in (scenery.statue, scenery.stairs_up) else draw()
            self.assertEqual({len(row) for row in grid} | {len(grid)}, {32}, draw.__name__)
            body = bytes(104) + scenery.write(grid)
            self.assertEqual(len(body), 744)
            self.assertEqual([''.join(r) for r in scenery.read(body)], [''.join(r) for r in grid], draw.__name__)

    def test_mountains_join_at_every_side(self):
        for kind in range(len(walls.PEAKS)):
            face = walls.slope(kind)
            border = face[0] + face[31] + [row[0] for row in face] + [row[31] for row in face]
            self.assertEqual(set(border), {7}, kind)


@unittest.skipUnless(BASES.is_dir(), 'needs the prepared games')
class Games(unittest.TestCase):
    def test_only_pictures_change(self):
        for part in (1, 2):
            game = Path(BASES, f'{part}-0001-classic-0.EXE').read_bytes()
            new = scenery.apply_scenery(game)
            self.assertEqual(len(new), len(game))
            allowed = set()
            for starts in scenery.pictures(game).values():
                for at in starts:
                    allowed.update(range(at + 104, at + 744))
            self.assertLessEqual({i for i, (a, b) in enumerate(zip(game, new)) if a != b}, allowed)


if __name__ == '__main__':
    unittest.main()
