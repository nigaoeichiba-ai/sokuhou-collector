"""2026-12-12: reread the 11/29 and 11/30 articles (early-discount closed, TGA aired, book on sale) and bring the
texts of the related links into line with their pages' current titles.  Safe to run twice."""
import glob
import json
import os

C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content")
TODAY = "2026-12-12"

EDITS = {
    "trend-famima-christmas-cake-2026": [
        ("400円引きの早期予約は対象が5品で、締切は12月1日（火）午前9時。この時刻のあとは通常の締切で予約します。",
         "400円引きの早期予約（対象5品）は12月1日（火）午前9時で終了しました。いまは通常の締切で予約します。"),
        ("400円引きの早期予約は12月1日の午前9時が締切", "400円引きの早期予約は12月1日の午前9時で終了"),
        ("早期予約の対象は、", "早期予約の対象だったのは、"),
        ("条件は、12月1日の午前9時までの予約なら店でもネットでも400円引き、ネット予約のファミマオンラインなら300円相当のファミマポイントも付くというものです。",
         "12月1日の午前9時までの予約なら店でもネットでも400円引き、ネット予約のファミマオンラインなら300円相当のファミマポイントも付く条件でした。"),
        ("この時刻を過ぎても、5品はA組の締切まで予約の対象です。", "早期の受付が終わったあとも、5品はA組の締切まで予約の対象です。"),
        ("400円引きは、締切までに早期予約した対象5品なら店頭の予約も対象です。ポイントの上乗せはネット予約の特典です。",
         "400円引きは、締切までに早期予約した対象5品なら店頭の予約も対象でした。ポイントの上乗せはネット予約の特典でした。"),
        ("<strong>早期予約の締切を過ぎたら、通常の締切を目指す。</strong> 400円引きの区切りは12月1日の午前9時です。",
         "<strong>通常の締切を目指す。</strong> 400円引きの受付は12月1日の午前9時で終わりました。"),
    ],
    "trend-tga-2026": [
        ("午前9時30分開始の予定です（2026年11月30日確認）", "午前9時30分開始の予定で案内されていました（2026年11月30日確認）"),
        ("日本時間でいつ？当日までの予定表", "日本時間でいつだった？当日までの予定表"),
        ("授賞式の配信開始の予定（11日朝）", "授賞式の配信開始（予定だった時刻。11日朝）"),
        ("時差は17時間。ロサンゼルスの10日の夕方が、日本では11日の朝になります。", "時差は17時間。ロサンゼルスの10日の夕方が、日本では11日の朝にあたりました。"),
        ("本編の前に別の枠が組まれることもあるので、始まる前に配信ページの開始予定を見ておくと乗り遅れません。",
         "授賞式の日は過ぎました。見返したい方は、公式チャンネルに残る映像を確かめてください。"),
        ("結果は当日のお楽しみです。", "受賞結果は公式の発表で確かめてください。"),
        ("1つ目は、推しの1作を、始まる前に決めておくこと。結果を待つ気分がまるで違います。",
         "1つ目は、推しの1作を決めてから受賞結果を見ること。楽しみ方がまるで違います。"),
        ("<h3>始まるのは日本時間の11日の朝</h3>", "<h3>日本時間では11日の朝だった</h3>"),
        ("日本で始まる予定は、11日の午前9時30分。", "日本での開始予定は、11日の午前9時30分でした。"),
        ("<li><strong>11日午前9時30分を予定表に入れる。</strong> 通勤中に観る方は通信量にも気をつけます。</li>",
         "<li><strong>受賞結果を公式で確かめる。</strong> 映像を外出先で見る方は通信量にも気をつけます。</li>"),
        ("<strong>推しの1作を決めて、発表を待つ。</strong> 投票の受け付けは終わりました。",
         "<strong>気になる受賞作を調べる。</strong> 投票の受け付けは終わりました。"),
        ("授賞式は日本時間12月11日の午前9時30分開始の予定です。", "授賞式は日本時間12月11日の午前9時30分開始の予定で開かれる案内でした。"),
    ],
    "trend-konomanga-2027": [
        ("このマンガがすごい!2027は12/11発売！冬休みのまとめ読みは今から仕込もう", "このマンガがすごい!2027は12/11発売！冬休みのまとめ読みを仕込もう"),
        ("は12月11日（金）に発売されます", "の発売日は12月11日（金）です"),
    ],
}


def load(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


changed = set()
for slug, edits in EDITS.items():
    p = os.path.join(C, slug + ".json")
    s = load(p)
    head, sep, tail = s.partition('"related"')  # never touch the related links' texts here
    for old, new in edits:
        o, n = json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1]
        if o not in s:
            print("not found:", slug, old[:30])
            continue
        s = s.replace(o, n)
        changed.add(p)
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(s)

titles = {}
for p in glob.glob(os.path.join(C, "*.json")):
    d = json.loads(load(p))
    titles[d.get("path")] = d.get("title")

for p in sorted(glob.glob(os.path.join(C, "*.json"))):
    s = load(p)
    d = json.loads(s)
    new = s
    for r in d.get("related", []):
        title = titles.get(r["path"])
        if r["path"].startswith("/trend-") and title and r["text"] != title:
            a = '"path": %s,\n   "text": %s' % (json.dumps(r["path"]), json.dumps(r["text"], ensure_ascii=False))
            b = '"path": %s,\n   "text": %s' % (json.dumps(r["path"]), json.dumps(title, ensure_ascii=False))
            a, b = (x.replace("\n", "\r\n") if "\r\n" in new else x for x in (a, b))
            if a in new:
                new = new.replace(a, b)
            else:
                print("related not replaced:", os.path.basename(p), r["path"])
    if p in changed:
        new = new.replace('"updated": "%s"' % d["updated"], '"updated": "%s"' % TODAY, 1)
    if new != s:
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
        changed.add(p)
print(len(changed), "files changed")
