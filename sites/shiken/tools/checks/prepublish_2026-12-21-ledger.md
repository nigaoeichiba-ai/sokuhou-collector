# 公開前チェック(2026-12-21 台帳の回)

## 基本情報
- 公開日: 2026-12-21
- 作業者: Claude Code(shiken-daily-ledger)。文章は Claude Code が公式の募集要項から書いた(Gemini の執筆は時間の都合で通していない)。内容確認は Codex に依頼
- 対象ページ: 新設 /koukou/(高校入試の学校別一覧)と /koukou/ikeda-gakuen-ikeda/ /koukou/eishin/ /koukou/takada-mie/ /koukou/fukushima-seikei/ /koukou/sundai-kofu/

## 読んだルール
- ng_rules.json version 2026-12-13.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md。

## 検査
- check_text.py(tests/test_shiken_gate.py 経由): ハードNG 0件。書き直し1回(「見ます」1件)。ソフト対象の出力なし。
- naturaljp check shiken: 新しい5ページの警告なし。

## 数字の照合(確認日 2026-12-21)
- 各校の令和9年度募集要項PDFをページ画像にして画面で読み、日付・金額・人数を照合した(池田は学校の入試要項ページ)。

- Codex の内容確認(read-only): 日付・曜日・金額・人数の食い違いなし。「今日」などの日付で意味が変わる語、居住地と誤解される「県外から」、不自然な言い回しの指摘を反映して直した。「事実にない」とされた項目は、渡した事実の要約に無かっただけで、各校の募集要項に書かれている(画面で読んで照合した)。

## 判定
- 判定: shiken のテストとハードNG 0件を確認して公開する。
