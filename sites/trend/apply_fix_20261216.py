#!/usr/bin/env python3
"""2026-12-16: pages that still spoke of December 15 as upcoming. Plain text replacements, safe to run twice."""
import os

CONTENT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content")


def sub(slug, old, new):
    p = os.path.join(CONTENT, slug + ".json")
    with open(p, encoding="utf-8", newline="") as fh:
        t = fh.read()
    if old not in t:
        print("  no match (%s): %s" % (slug, old[:50]))
        return
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(t.replace(old, new))


# title shown on the page itself and as the link text on the pages that point to it
for s in ("trend-anker-sleep-earbuds4", "trend-earphone-nancho", "trend-ps-portal-shingata",
          "trend-shokz-fukubukuro-2027", "trend-sony-wh1000xm6-xm5"):
    sub(s, "Sleep Earbuds 4は12月15日発売！34,990円でいびき対策も",
        "Sleep Earbuds 4は34,990円！12月15日発売のいびき対策イヤホン")
for s in ("trend-anker-sleep-earbuds4", "trend-earphone-nancho", "trend-shokz-fukubukuro-2027"):
    sub(s, "Shokz福袋2027は2台入り！会員は12月15日23時から買える",
        "Shokz福袋2027は2台入り！一般販売は12月16日0時に開始")

a = "trend-anker-sleep-earbuds4"
sub(a, "2026年12月15日（火）の11時に発売される予定です。", "発売日が2026年12月15日（火）の11時と案内されたイヤホンです。")
sub(a, "2026年12月15日（火）の11時が発売日です。", "発売日は2026年12月15日（火）の11時と案内されていました。")
sub(a, "まとめると、12月15日の11時に34,990円で発売予定です。", "まとめると、値段は34,990円、発売日は12月15日11時の案内でした。")

z = "trend-shokz-fukubukuro-2027"
sub(z, "会員の先行販売は12月15日23時、一般販売は16日0時から。", "会員の先行販売は12月15日23時、一般販売は16日0時に始まる日程でした。在庫は販売ページで見てください。")
sub(z, "会員限定の先行販売は12月15日(火)23:00、一般販売は12月16日(水)0:00から始まる", "会員限定の先行販売は12月15日(火)23:00、一般販売は12月16日(水)0:00に始まる日程だった(在庫は販売ページで確認)")
sub(z, "お得券の購入期限は12月15日(火)22:59です。", "お得券の購入期限は12月15日(火)22:59で、すでに終わっています。")
sub(z, "会員限定の先行販売を利用する場合は、12月15日(火)23:00までに会員登録を確認します。先取りお得券を購入するなら、締め切りは同日22:59です。",
    "会員限定の先行販売は12月15日(火)23:00からの日程で、先取りお得券の購入は同日22:59で終わっています。これから買う方は、販売ページで在庫を見てください。")
sub(z, '"会員は15日23時から"', '"一般販売は16日0時に開始"')
sub(z, "会員の先行販売は12月15日23時、一般販売は16日0時からです。", "一般販売は12月16日0時に始まる日程でした。在庫は販売ページで見てください。")

p = "trend-prime-video-2026-12"
sub(p, "12月15日（火）に始まる『5 - 嵐という時間 -』です。", "12月15日（火）配信開始と案内された『5 - 嵐という時間 -』です。")

sub("trend-kaldi-fukubukuro-2027", "1次で落選した方は、2次抽選が実施される場合の発表（12月11日）をメールで確かめる。当選したら12月15日までに手続きします。",
    "2次抽選は、実施される場合の発表が12月11日、当選者の手続きは12月15日までという日程でした。")
print("done")
