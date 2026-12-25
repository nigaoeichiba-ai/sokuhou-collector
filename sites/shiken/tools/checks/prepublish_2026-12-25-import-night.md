# 公開前チェック(2026-12-25 夜 取り込みの回)

## 基本情報
- 公開日: 2026-12-25
- 作業者: Claude Code(shiken-muse-import)
- 対象ページ: /koukou/ の新規23校(sundai-gakuen-koko, meguro-nichidai-koko, yasuda-gakuen-koko, meiji-gakuin-higashimurayama, bunkagakuen-suginami-koko, toyo-koko, nihon-kogyo-komaba-koko, kwansei-gakuin-kotobu, juntoku-joshi-koko, musashino-koko, tokai-takanawadai-koko, tokyo-kasei-fuzoku-joshi-koko, meiji-setagaya-koko, tokyo-rissho-koko, daito-daiichi-koko, toho-joshi-koko, ikubunkan-koko, waseda-jitsugyo-kotobu, hoyu-gakuin-koko, soshin-jogakko-kotobu, omori-gakuen-koko, showa-daiichi-gakuen-koko, toa-gakuen-koko)

## 読んだルール
- ng_rules.json(Drive の最新)、副業/CLAUDE.md、sites/shiken/CLAUDE.md。

## 流れ
- 要項PDFの取得と読み取り Claude Code、執筆 Gemini(Helium・高)、内容確認 Codex、最終確認 Claude Code。

## 検査
- check_text.py(ビルドした全ページ): ハードNG 0件(tests/test_shiken_gate.py で走査)。

## 数字の照合
- 日程・受験料は、2027年度の募集要項(PDF)で 2026-12-25 に確認した。
- 原稿の全日付・曜日・金額を、要項の本文と機械照合した。本文に文字として無いもの(合格発表の「翌日」から出した日付、2回分の受験料、諸会費の内訳の合計)は、元の記述を読んで確かめた。
- 東亜学園の新入生登校日・入学式の日付は、要項の日程表を画像にして確かめた。
- 授業料などが要項にない学校は、学校に確認するよう書いた。

- 判定: shiken のテストとハードNG 0件を確認して公開する。
