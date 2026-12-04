import json, tempfile, unittest
from pathlib import Path
from unittest import mock

from sokuhou import styleloop as sl


class PrivateRewritesMergeTest(unittest.TestCase):
    def test_private_lines_are_read_beside_the_public_ones(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pub, priv = d / "pub.json", d / "priv.json"
            pub.write_text(json.dumps({"entries": [{"from": "a", "to": "b"}]}), encoding="utf-8")
            priv.write_text(json.dumps({"entries": [{"from": "c", "to": "d", "kind": "link"}]}), encoding="utf-8")
            with mock.patch.object(sl, "rewrites_path", lambda site: pub), \
                 mock.patch.object(sl, "private_style_path", lambda kind, site: priv):
                got = {e["from"] for e in sl.load_rewrites("yorokobu")}
        self.assertEqual(got, {"a", "c"})

    def test_a_missing_private_file_leaves_the_public_lines(self):
        with tempfile.TemporaryDirectory() as d:
            pub = Path(d) / "pub.json"
            pub.write_text(json.dumps({"entries": [{"from": "a", "to": "b"}]}), encoding="utf-8")
            with mock.patch.object(sl, "rewrites_path", lambda site: pub), \
                 mock.patch.object(sl, "private_style_path", lambda kind, site: Path(d) / "none.json"):
                self.assertEqual([e["from"] for e in sl.load_rewrites("yorokobu")], ["a"])


if __name__ == "__main__":
    unittest.main()
