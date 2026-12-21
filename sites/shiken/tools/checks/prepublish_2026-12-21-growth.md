# 公開前チェック(2026-12-21 毎日の成長の回)

## 基本情報
- 公開日: 2026-12-21
- 作業者: Claude Code(shiken-daily-growth)。執筆 Gemini(ヘリウム・高)、内容確認 Codex、最終確認 Claude Code
- 対象ページ: 新設 /takken-shigoto-naiyou/ /toeic-shushoku-tensu/ /kangoshi-mochimono-2027/。追記 /takken-toroku/ /toeic-score-yuko-kigen/ /kangoshi-jukenhyo-2027/(新ページへの戻りリンク)、/postmark/(「15日消印有効」の読み方)

## 読んだルール
- ng_rules.json version 2026-12-13.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md。

## 検査
- check_text.py(ビルドした全ページ): ハードNG 0件。書き直し2回(1回目11件「確かめてください」「確かめます」「で見る」、2回目1件「見ます」)。
- naturaljp check shiken: 新しい3ページの警告なし。
- python tests/run_tests.py --site shiken: 1回目1195件中3件失敗(NG語2件、「あと17日」の固定日数1件)。直して再実行。

## 数字の照合(確認日 2026-12-21)
- 宅建: 宅地建物取引業法の第31条の3・第35条・第37条・第18条・第22条の2を法令の本文で読んで照合した。「5人につき1人以上」は国の資料の検索結果で確認した。
- TOEIC: 日程・発行日・再発行の金額は、当サイトの公開中ページの確認済みの値を使った。17日後・30日後の日付は計算し、Codex も照合した。
- 看護師: 持ち物と注意事項は第115回の受験者留意事項(広島県分)のPDFを読んで照合した。第116回の日付は公開中の受験票ページの値。

## 判定
- shiken のテストとハードNG 0件を確認して公開する。
