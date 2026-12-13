# 公開前チェック(2026-12-13)

## 基本情報
- 公開日: 2026-12-13
- 作業者: Claude Code(shiken-daily-growth)。執筆 Gemini(Hydrogen・高)、内容の確認と修正 Codex、最終確認 Claude Code
- 対象ページ: 新設 /mie-koko-nyushi-2027/ /kisho-yohoshi-nittei-2027/ /touroku-hanbaisha-moshikomi-2027/ 。リンク追加 /touroku-hanbaisha-nittei/ /touroku-hanbaisha-heigan-2027/ /tokai-koko-nyushi-2027/

## 読んだルール
- ng_rules.json version 2026-12-12.1、Notion 運用ルール台帳(1回照会)、副業/CLAUDE.md、sites/shiken/CLAUDE.md、STYLE_GUIDE_JA.md。指摘パターン集の個別ファイルはこの回は読み直していない(naturaljp と check_text で機械確認)。

## 検査
- check_text.py: ハードNG 0件。書き直し2回(1回目に「読み物」1件と「確かめます」系4件)で通過。
- ソフト対象: 新ページ3本の「あります」「人は」「決まり」「載」は全件を読んだ。事実の存在、手続きの対象者、手順の説明の用法だけ。
- naturaljp: 新ページ3本の指摘は0件。
- テスト: tests/run_tests.py --site shiken 1179件 OK。
- Codex の確認と修正1回。Claude Code の最終確認で、三重の後期の調査書受付日の書き漏れ(Gemini原稿)を原典で補い、追検査の申し出の期限を足した。

## 数字の照合
- はい(2026-12-13)。
  - 三重: 県の令和9年度実施要項(日程表・詳細日程・前期・後期・共通)の本文と照合。定員200人の例は当サイトの試算。
  - 気象予報士: 気象業務支援センターの試験日程・試験概要のページと照合。日数と手数料の差は当サイトの計算。
  - 登録販売者: 東京都は都公報(令和8年4月17日)の画面とQ&A、神奈川県と北海道は道県の令和8年度の案内ページと照合。期間の日数と手数料の差は当サイトの計算。
- 神奈川県の案内PDFは文字を読めず、写真の規格などは書いていない。

## 判定
- 判定: テストと NG語0件を確認して公開する。
