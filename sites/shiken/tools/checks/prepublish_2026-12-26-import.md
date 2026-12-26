# 公開前チェック(2026-12-26 朝 取り込みの回)

## 基本情報
- 公開日: 2026-12-26
- 作業者: Claude Code(shiken-muse-import)
- 対象ページ: /koukou/ の新規12校(niigata-meikun, hiroshima-johoku, kanto-kokusai, musashi-ogose, hoshino, sapporo-daiichi, higashinihon-kokusai-shohei, morioka-shirayuri, hiroshima-kokusai-gakuin, ueno-gakuen, orio-aishin, wako)と /chugaku/ の新規5校(yokohama-kokudai-yokohama, momoyama-gakuin, kobe-ryukoku, heian-jogakuin, baika)

## 読んだルール
- ng_rules.json(Drive の最新と同じ)、副業/CLAUDE.md。

## 流れ
- 要項の取得と読み取り Claude Code、執筆 Gemini(Helium・高)、内容確認と修正 Codex、最終確認 Claude Code。

## 検査
- shiken のテスト 1203件 OK。check_text.py はハードNG 0件。

## 数字の照合
- 日程・受験料は 2027年度の募集要項(学校のページと PDF)で 2026-12-26 に確認した。
- 原稿の曜日を暦と、日付と金額を要項の本文と機械照合した。本文に文字として無いもの(翌日・範囲の表記、合計額)は元の記述を読んで確かめた。星野高等学校は要項のページを画像にして確かめた。

- 判定: 公開する。
