# 公開前チェック(2026-12-26 午後 取り込みの回)

## 基本情報
- 公開日: 2026-12-26
- 作業者: Claude Code(shiken-muse-import)
- 対象ページ: /koukou/ の新規12校(nichidai-tsurugaoka, seiritsu-gakuen, jissen-gakuen, kanda-jogakuen, kinjo, meguro-gakuin, hachioji-jissen, shiraume-gakuen, nichidai-buzan-joshi, yokohama-gakuen, chiyoda, nichidai-buzan)

## 読んだルール
- ng_rules.json(Drive の最新)、副業/CLAUDE.md、Notion 運用ルール台帳の 12/18 以降の行。

## 流れ
- 要項の取得と読み取り Claude Code、執筆 Gemini(Helium・高)、内容確認と修正 Codex、最終確認 Claude Code。

## 検査
- 公開の直前に `python tests/run_tests.py --site shiken`、naturaljp、NG語走査を通す。

## 数字の照合
- 日程・受験料は各校の2027年度の募集要項(学校の PDF)で 2026-12-26 に確認した。
- 原稿の曜日を暦と、日付と金額を要項の本文と機械照合した。本文に文字として無いものは元の記述を読んで確かめた。

- 判定: テストと走査が通れば公開する。
