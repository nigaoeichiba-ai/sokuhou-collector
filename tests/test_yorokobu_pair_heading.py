"""A pair page's own wording of the 「まず見たい」 heading lives in pairs.json (2026-11-30: three Christmas pages got their old heading back after the common wording in
the code changed, because the wording had been a dictionary line keyed on the built text)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from sites.yorokobu import build, content
from sokuhou.sitekit import BuildError

FIX = Path(__file__).parent / "fixtures" / "yorokobu"
SITE = Path(__file__).resolve().parents[1] / "sites" / "yorokobu"
WANTED = {("christmas", "baby"): "{label}{n}点", ("christmas", "girlfriend"): "{label}{n}点", ("christmas", "university-student"): "{label}、種類別に選ぶ{n}点"}


def heading_of(html: str) -> str:
    return html.split('class="top-picks"', 1)[1].split("<h2>", 1)[1].split("</h2>", 1)[0]


class HeadingDataTest(unittest.TestCase):
    def test_the_three_christmas_pages_keep_their_wording_in_their_data(self):
        pairs = json.loads((SITE / "content" / "pairs.json").read_text(encoding="utf-8"))["pairs"]
        got = {(p["occasion"], p["recipient"]): p.get("top_heading") for p in pairs}
        for key, wanted in WANTED.items():
            self.assertEqual(got[key], wanted, key)

    def test_a_pages_wording_replaces_the_common_one_with_the_count_of_the_page(self):
        items = [{"code": f"s{i}:{i}", "name": f"テスト品{i}", "shop_code": f"s{i}", "rating": 4.5, "reviews": 100, "price": 3000, "url": "https://item.rakuten.co.jp/a/b/",
                  "image": "https://thumbnail.image.rakuten.co.jp/a.jpg", "available": True, "free_shipping": False, "gift": False, "shop": "店"} for i in range(3)]
        d = {"pairs": {"k": {"ideas": [{"label": f"案{i}", "type": "実用品", "must": ["テスト品"], "items": [it]} for i, it in enumerate(items)], "tiers": {}}},
             "fetched_label": "2026年11月30日", "site_name": "x"}
        cfg = {"rakuten_affiliate_id": "a.b.c.d", "site_name": "x", "site_url": "https://example.com"}
        self.assertEqual(heading_of(build.top_picks(cfg, d, "k", label="大学生へのクリスマスプレゼント", heading=WANTED[("christmas", "university-student")])),
                         "大学生へのクリスマスプレゼント、種類別に選ぶ3点")
        self.assertEqual(heading_of(build.top_picks(cfg, d, "k", label="彼女へのクリスマスプレゼント", heading=WANTED[("christmas", "girlfriend")])), "彼女へのクリスマスプレゼント3点")
        self.assertEqual(heading_of(build.top_picks(cfg, d, "k", label="彼女へのクリスマスプレゼント")), "彼女へのクリスマスプレゼント、種類の違う3点")    # without data: the common wording

    def test_one_idea_only_is_not_called_different_kinds(self):
        items = [{"code": f"s{i}:{i}", "name": f"テスト品{i}", "shop_code": f"s{i}", "rating": 4.5, "reviews": 100, "price": 3000, "url": "https://item.rakuten.co.jp/a/b/",
                  "image": "https://thumbnail.image.rakuten.co.jp/a.jpg", "available": True, "free_shipping": False, "gift": False, "shop": "店"} for i in range(3)]
        d = {"pairs": {"k": {"ideas": [{"label": "案", "type": "実用品", "must": ["テスト品"], "items": items}], "tiers": {}}}, "fetched_label": "2026年11月30日", "site_name": "x"}
        cfg = {"rakuten_affiliate_id": "a.b.c.d", "site_name": "x", "site_url": "https://example.com"}
        self.assertEqual(heading_of(build.top_picks(cfg, d, "k")), "まず見たい3点")

    def test_a_heading_without_the_count_or_saying_popular_stops_the_build(self):
        for bad in ("{label}4点", "{label}、人気の{n}点", "{title}{n}点"):
            with tempfile.TemporaryDirectory() as tmp:
                c = Path(tmp) / "content"
                shutil.copytree(FIX, c)
                f = c / "pairs.json"
                data = json.loads(f.read_text(encoding="utf-8"))
                data["pairs"][0]["top_heading"] = bad
                f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                with self.assertRaises(BuildError, msg=bad):
                    content.load(c)


if __name__ == "__main__":
    unittest.main()
