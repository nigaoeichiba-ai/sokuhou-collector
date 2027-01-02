"""The finished round icons of sites/minna/build.py: every animal is whole inside the circle (nothing is cut off)."""
import io
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from sites.minna import build

LIB = Path(__file__).resolve().parent.parent / "sites" / "minna" / "library" / build.ROUND_SET


def painted_outside(art: np.ndarray) -> int:
    """Painted pixels (not the circle colour) that lie outside the circle."""
    h, w = art.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    outside = (xx + 0.5 - w / 2) ** 2 + (yy + 0.5 - h / 2) ** 2 > (w / 2 + 1) ** 2
    return int(((art[:, :, 3] > 40) & outside).sum())


class RoundIcons(unittest.TestCase):
    def test_every_animal_has_a_whole_round_icon(self):
        files = sorted(LIB.glob("*.webp"))
        self.assertEqual(len(files), 12)
        for f in files:
            im = Image.open(io.BytesIO(build.round_icon_bytes(f))).convert("RGBA")
            self.assertEqual(im.size, (build.ROUND_SIZE, build.ROUND_SIZE), f.stem)
            art = np.array(im)
            self.assertEqual(painted_outside(art), 0, f.stem)
            self.assertEqual(art[0, 0, 3], 0, f.stem)                      # corners are transparent
            self.assertGreater(art[build.ROUND_SIZE // 2, 2, 3], 200, f.stem)   # the circle is filled to its edge

    def test_the_check_finds_a_picture_that_sticks_out(self):
        bad = np.zeros((100, 100, 4), dtype=np.uint8)
        bad[0:5, 0:5, 3] = 255
        self.assertGreater(painted_outside(bad), 0)

    def test_only_the_icon_set_offers_round_pictures(self):
        items = [{"id": f"{build.ROUND_SET}-neko", "title": "ねこ"}]
        box = build.round_box({"slug": build.ROUND_SET, "items": items})
        self.assertIn(f'/files/{build.ROUND_SET}-neko-maru.png', box)
        self.assertIn("ねこの丸アイコン", box)
        self.assertEqual(build.round_box({"slug": "eto-sheep", "items": items}), "")


if __name__ == "__main__":
    unittest.main()
