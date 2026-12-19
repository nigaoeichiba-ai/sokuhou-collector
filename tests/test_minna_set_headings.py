"""The oseibo thank-you set: the heading says what people search, and the writing sheets exist and keep the card mostly white."""
import io
import json
import unittest
from pathlib import Path

from sites.minna import build

LIB = Path(build.__file__).parent / "library"


def heading(series: dict) -> str:
    return build.SET_HEADINGS.get(series["slug"], series["title"])


class SetHeadings(unittest.TestCase):
    def test_every_set_with_a_search_title_has_illust_in_its_heading(self):
        sets = [json.loads(f.read_text(encoding="utf-8")) for f in LIB.glob("*/series.json")]
        searched = [s for s in sets if "イラスト" in s.get("search_title", "")]
        self.assertGreaterEqual(len(searched), 4)
        self.assertEqual([s["slug"] for s in searched if "イラスト" not in heading(s)], [])

    def test_the_set_name_alone_would_be_caught(self):                       # negative case: the heading before 2026-12-19
        self.assertNotIn("イラスト", "お歳暮・お礼状の飾り")

    def test_writing_sheet_is_a_postcard_with_the_picture_at_the_lower_left(self):
        from PIL import Image
        items, _ = build.load_data()
        mine = [i for i in items if "reijo" in build.pdf_kinds(i)]
        self.assertEqual(len(mine), 12)
        self.assertTrue(all(i["id"].startswith(build.REIJO_SET + "-") for i in mine))
        data = build.pdf_bytes(mine[0]["path"], "reijo")
        self.assertTrue(data.startswith(b"%PDF"))
        start = data.index(b"\xff\xd8")                                       # the page is one JPEG inside the PDF
        page = Image.open(io.BytesIO(data[start:])).convert("L")
        self.assertEqual(page.size, build.PDF_SIZES["reijo"][:2])
        box = page.point(lambda v: 255 if v < 245 else 0).getbbox()
        self.assertLess(box[2], page.width * 0.5)                             # right half stays white
        self.assertGreater(box[1], page.height * 0.6)                         # upper part stays white

    def test_the_set_page_links_every_sheet_and_the_wording_guide(self):
        items, series = build.load_data()
        s = next(x for x in series if x["slug"] == build.REIJO_SET)
        box, note = build.reijo_box(s), build.reijo_note(s)
        for i in s["items"]:
            self.assertIn(f"/files/{i['id']}-reijo.pdf", box)
        self.assertIn("/guide/oseibo-orei-jo/", note)
        other = next(x for x in series if x["slug"] != build.REIJO_SET)
        self.assertEqual(build.reijo_box(other) + build.reijo_note(other), "")


if __name__ == "__main__":
    unittest.main()
