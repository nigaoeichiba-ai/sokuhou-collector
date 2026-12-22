# 公開前チェック(2026-12-22 集客の回)

## 基本情報
- 公開日: 2026-12-22
- 作業者: Claude Code(daily-acquisition)
- 対象ページ: /results/(合格発表と結果の見方の記事13本へのリンクの節を追加)

## 読んだルール
- ng_rules.json version 2026-12-13.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md、STYLE_GUIDE_JA.md。

## 検査
- check_text.py(ビルドした全ページ526ファイル): ハードNG 0件。書き直し0回(1回目で通過)。
- ソフト対象: 足した文は見出し「合格発表についての記事」だけで、ソフト対象の語はない。リンクの文字は、公開中の各記事の見出しそのまま。
- naturaljp check shiken: /results/ の警告なし。

## 数字の照合
- 新しい数字・日付・金額はない(リンクの文字は各記事の見出しを自動で出している)。

- 判定: shiken のテストとハードNG 0件を確認して公開する。
