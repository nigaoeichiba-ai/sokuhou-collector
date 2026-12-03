#!/usr/bin/env python3
"""2026-12-04: Nenga Square 43%OFF ended 12/3 23:59 -> 42%OFF (to 12/6 23:59; official price table read 12/4).
Safe to run twice."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_deadline_20261202 as b

b.TODAY = "2026-12-04"
HERE = b.HERE
SLUG = "trend-nengajo-hayawari"
NEW_ROW = "表の中で総額が最も低いのは、7日の昼まで使えるしまうまプリントの6,660円（投函代行なら6,330円）です。年賀状スクエアは6,676円で16円高いものの、宛名印刷が会員なら無料で、締切は12月6日の23時59分です。"


def rewrite_lowest():
    path, d = b.load(SLUG)
    before = b.json.dumps(d, ensure_ascii=False)
    n = 0
    for sec in d["sections"]:
        ps = sec.get("paras")
        if ps:
            for i, p in enumerate(ps):
                if p.startswith("表の中で総額が最も低いのは"):
                    ps[i] = NEW_ROW
                    n += 1
    assert n == 1 or NEW_ROW in before, n
    b.save(path, d, before)


def article():
    rewrite_lowest()
    b.edit(SLUG, [
        ("年賀状スクエア43％OFFが12月3日、", "年賀状スクエア42％OFFが12月6日、"),
        ("年賀状スクエアの43％OFFが12月3日、", "年賀状スクエアの42％OFFが12月6日、"),
        ("年賀状スクエアの43％OFF（12月3日の23時59分まで）です。44％OFFは12月1日の23時59分で終了しました。",
         "年賀状スクエアの42％OFF（12月6日の23時59分まで）です。44％OFFは12月1日、43％OFFは12月3日の23時59分で終了しました。"),
        ("年賀状スクエアは2026年12月2日", "年賀状スクエアは2026年12月4日"),
        ("年賀状スクエアが2026年12月2日", "年賀状スクエアが2026年12月4日"),
        ("印刷料金43％OFF", "印刷料金42％OFF"),
        ("12月3日（木）23:59", "12月6日（日）23:59"),
        ("11月30日から12月2日に確認した", "11月30日から12月4日に確認した"),
        ("年賀状スクエア（12月3日まで）", "年賀状スクエア（12月6日まで）"),
        ("4,055円", "4,126円"),
        ("6,605円", "6,676円"),
        ("5,095円", "5,185円"),
        ("43％OFFや30％OFFという数字", "42％OFFや30％OFFという数字"),
        ("年賀状スクエアは12月3日の23時59分、", "年賀状スクエアは12月6日の23時59分、"),
        ("企業の料金ページ（2026年12月2日・12月1日・11月17日確認）", "企業の料金ページ（2026年12月4日・12月1日・11月17日確認）"),
    ], {
        "data_basis": "2026年12月4日現在",
        "todo": {"deadline": "2026-12-06", "badge": "年賀状スクエアは6日まで",
                 "title": "年賀状の早割、締切の早い順に確かめる",
                 "text": "年賀状スクエアの42％OFFは12月6日の23時59分まで。挨拶状ドットコムは6日、しまうまプリントは7日の昼まで使えます。"},
    })


def sim():
    p = os.path.join(HERE, "nengajo_sim", "nengajo-sim.js")
    s = open(p, encoding="utf-8").read()
    if "SQUARE_SALE42" in s:
        print("skip sim js"); return
    s = s.replace("  var SQUARE_SALE43 = [",
        "  var SQUARE_SALE42 = [3496, 3806, 4126, 4467, 4720, 5294, 5619, 5827, 6054, 6365, 6823, 7214, 7683, 7949, 8218, 8483, 8693, 8903, 9121, 9517];   // お買い得定番、12/6 23:59 まで(公式の料金表で2026-12-04に確認)\n  var SQUARE_SALE43 = [", 1)
    s = s.replace('square: { until: at("2026-12-04T00:00:00"), label: "12月3日(木)23:59", rate: "43%OFF" }',
                  'square: { until: at("2026-12-07T00:00:00"), label: "12月6日(日)23:59", rate: "42%OFF" }')
    s = s.replace('var sq43 = now >= at("2026-12-02T00:00:00");', 'var sq42 = now >= at("2026-12-04T00:00:00");\n    var sq43 = now >= at("2026-12-02T00:00:00");')
    s = s.replace("sqPrint = (sq43 ? SQUARE_SALE43 : SQUARE_SALE44)[i]", "sqPrint = (sq42 ? SQUARE_SALE42 : sq43 ? SQUARE_SALE43 : SQUARE_SALE44)[i]")
    s = s.replace('sqRow.saleLabel = sq43 ? CURRENT.square.label : "12月1日(火)23:59"; sqRow.saleRate = sq43 ? CURRENT.square.rate : "44%OFF";',
                  'sqRow.saleLabel = sq42 ? CURRENT.square.label : sq43 ? "12月3日(木)23:59" : "12月1日(火)23:59"; sqRow.saleRate = sq42 ? CURRENT.square.rate : sq43 ? "43%OFF" : "44%OFF";')
    assert "sq42 ? CURRENT" in s and '"12月6日(日)23:59", rate: "42%OFF"' in s
    open(p, "w", encoding="utf-8", newline="").write(s)
    h = os.path.join(HERE, "nengajo_sim", "nengajo-sim.html")
    t = open(h, encoding="utf-8").read()
    t2 = t.replace("確認日 年賀状スクエアは2026年12月2日", "確認日 年賀状スクエアは2026年12月4日")
    open(h, "w", encoding="utf-8", newline="").write(t2)
    print("changed sim")


if __name__ == "__main__":
    article()
    sim()
