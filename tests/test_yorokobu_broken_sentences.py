"""A rewording once replaced only the front of a sentence and left its tail behind (「選びます。ます。」).  These checks find that shape."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "sites" / "yorokobu" / "content"
REWRITES = ROOT / "data" / "style" / "rewrites" / "yorokobu.json"
SPLIT = re.compile(r"(?<=[。！？])")
END = ("。", "！", "？")
# starts that no Japanese sentence has: what is left of a cut verb, particle or noun
FRAGMENT = re.compile(r"^(?:[。、をん]|かを|える|るか|る前提|る大きさ|のある|のどちら|の干し|の荷物|で作る|だ大き|と必要|と無理|から候補|な印|な枚数|要な|き、|び、|ら[、選]|ぶ物|う場所|けない"
                      r"|ず楽し|て選ぶ|耗する|筒ご|すノ|件も|法も|立て方も|(?:ます|ります|います|ください|見てください)。$)")


def broken(text: str) -> list[str]:
    parts = [p for p in SPLIT.split(text) if p.strip()]
    found = []
    for before, after in zip(parts, parts[1:]):
        s = after.strip()
        if FRAGMENT.match(s) or (s.endswith("。") and len(s) <= 20 and before.endswith(s)):
            found.append(before[-20:] + s[:30])
    return found


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v)


def cuts_a_sentence(entry: dict) -> bool:
    """A dictionary line whose original stops inside a sentence while the rewording closes it: the rest of the sentence stays behind."""
    return entry["to"].rstrip().endswith("。") and not entry["from"].rstrip().endswith(END)


class BrokenSentenceTest(unittest.TestCase):
    def test_the_check_finds_the_shapes_that_reached_the_site(self):
        for bad in ("合う一品へ絞ります。ます。", "大きさを選べます。だ大きさを決められます。", "大きさを聞きます。と必要な収納量が見えてきます。",
                    "確認します。の干し方まで見て選んでください。", "扱いにくいです。。", "見越します。、届く日より前に用意します。",
                    "方法まで確認します。見てください。", "確認します。立て方も確認します。"):
            self.assertTrue(broken(bad), bad)

    def test_the_check_leaves_ordinary_sentences_alone(self):
        for good in ("名前を確かめます。のしは新しい紙へ付け直します。", "向く道具があります。だしの詰め合わせも選べます。",
                     "手元を見守ります。はさみが要る包装もあります。", "短く伝えます。にぎやかな店では口元を見せます。"):
            self.assertEqual(broken(good), [], good)

    def test_no_content_text_has_a_left_over_tail(self):
        found = []
        for path in sorted(CONTENT.rglob("*.json")):
            for text in strings(json.loads(path.read_text(encoding="utf-8"))):
                found += [f"{path.name}: {x}" for x in broken(text)]
        self.assertEqual(found, [])

    def test_no_dictionary_line_cuts_a_sentence(self):
        self.assertTrue(cuts_a_sentence({"from": "朝市の形を選びます。朝早", "to": "朝市の形を選びます。"}))
        self.assertFalse(cuts_a_sentence({"from": "選ぶと安心です。", "to": "選びます。"}))
        entries = json.loads(REWRITES.read_text(encoding="utf-8"))["entries"]
        self.assertEqual([e["from"][-30:] for e in entries if cuts_a_sentence(e)], [])


if __name__ == "__main__":
    unittest.main()
