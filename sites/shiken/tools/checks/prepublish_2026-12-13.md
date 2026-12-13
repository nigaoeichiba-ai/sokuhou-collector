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

# 追加の公開(2026-12-13、shiken-daily-ledger)
- 作業者: Claude Code。執筆 Gemini(Hydrogen・高)、内容の確認と修正 Codex、最終確認 Claude Code
- 対象ページ: 新設 /harikyu-kokushi-2027/ /rinsho-kogaku-gishi-kokushi-2027/ /rigaku-sagyo-ryohoshi-kokushi-2027/ /rinsho-kensa-gishi-kokushi-2027/ /shinryo-hoshasen-gishi-kokushi-2027/ /shinou-kunrenshi-kokushi-2027/ /judo-seifukushi-kokushi-2027/ 。日程データに医療系8試験を追加(/exams/ の8ページ)
- 読んだルール: ng_rules.json version 2026-12-13.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md
- check_text.py(tests/test_shiken_gate.py): ハードNG 0件。書き直し2回目で通過(1回目は「確かめます」系7件)
- naturaljp: 新ページの指摘は0件
- テスト: 全体 1180件中3件が失敗(NG語2、トップの新着1)。直してから shiken の2ファイル57件 OK
- 数字の照合: 厚生労働省の各国家試験の施行公告(試験日・受付期間・手数料・試験地・科目・受験資格・合格発表)の本文と2026-12-13に照合
- トップの「新しい特集」: 同じ日の公開が6本を超えるときは、その日の分を全部出すように直した
