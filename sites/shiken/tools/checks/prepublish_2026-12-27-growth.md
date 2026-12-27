# 公開前チェック(2026-12-27 毎日の成長)

## 基本情報
- 公開日: 2026-12-27
- 作業者: Claude Code(shiken-daily-growth)
- 対象ページ: /kosen-nyushi-nittei-2027/、/mankan-touroku-2027/、/touroku-hanbaisha-benkyou-itsukara/(新規)、高専の学校ページ20件・/kanri-toroku/・/chintai-kanrishi-touroku-2027/・/touroku-hanbaisha-nittei/・/touroku-hanbaisha-moshikomi-2027/(新ページへのリンク)、登録販売者の【PR】の節(オンスク.JP の追加)

## 読んだルール
- ng_rules.json version 2026-12-25.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md、Notion 運用ルール台帳。

## 流れ
- 事実の収集 Claude Code、執筆 Gemini(Helium・高)、内容確認 Codex、最終確認 Claude Code。

## 検査
- check_text.py(ビルドした全ページ、--rules は Drive の ng_rules.json): ハードNG 0件(書き直し2回。初回8件、2回目3件)。
- naturaljp: 新しい3ページに指摘なし。
- ソフト対象: 新しい3ページの本文は原稿の確認で目を通した。サイト全体の目視はしていない。

## 数字の照合
- 高専: 学校ページに載せた日付から表を作った。
- マンション管理士: センターの登録案内(手数料4,250円・登録免許税9,000円・期限なし・月末締切と翌月第3金曜日)、法定講習の案内(5年ごと・16,600円)、国土交通省の試験ページ(合格発表2027-01-08・受験手数料9,400円)で 2026-12-27 に確認。登録日は原則からの計算。
- 登録販売者: 厚生労働省の試験実施要領(120問・240分・章ごとの問題数・7割程度と章ごとの基準)で 2026-12-27 に確認。試験日は掲載中の日程ページと同じ。24週前の日は計算。

- 判定: shiken のテストとハードNG 0件を確認して公開する。
