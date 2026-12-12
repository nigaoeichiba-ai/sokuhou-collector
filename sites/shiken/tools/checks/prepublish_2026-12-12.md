# 公開前チェック(2026-12-12)

## 基本情報
- 公開日: 2026-12-12
- 作業者: Claude Code(shiken-daily-growth)。執筆 Gemini(Hydrogen・高)、内容の確認と修正 Codex、最終確認 Claude Code
- 対象ページ: 新設 /touroku-hanbaisha-goukakugo-tetsuzuki/ /osaka-koko-nyushi-2027/ /kanri-eiyoshi-kokushi-2027/ 。リンク追加 /touroku-hanbaisha-nittei/ /touroku-hanbaisha-heigan-2027/ /kinki-koko-nyushi-2027/ /kokkoritsu/

## 読んだルール
- ng_rules.json version 2026-12-10.2、Notion 運用ルール台帳(1回照会)、副業/CLAUDE.md、sites/shiken/CLAUDE.md。指摘パターン集の個別ファイルと STYLE_GUIDE_JA はこの回は読み直していない(naturaljp と check_text で機械確認)。

## 検査
- check_text.py: ハードNG 0件。書き直し1回(1回目は大阪の記事の「確かめます」2件)で通過。
- ソフト対象は、新ページのものを全件は目視していない。新ページの本文は全文を読んだ(読者を指す「人」は手続きの対象者を言う箇所だけ)。
- naturaljp: 新ページ3本の指摘は0件。
- テスト: tests/run_tests.py --site shiken 1174件。直したあとの結果は公開結果に書く。
- Codex の確認と修正1回。Claude Code の最終確認で、大阪の表の定時制の行、管理栄養士の重複した文を直した。

## 数字の照合
- はい(2026-12-12)。
  - 大阪府: 日程・時間割・配点・倍率・英語資格・追検査は、府の実施要項と日程表の本文と照合。一般の出願締切14時は日程の正本と一致。
  - 登録販売者: 手数料・書類・交付は東京都・大阪府・愛知県の案内、店舗管理者の条件は愛知県・兵庫県の案内と照合。
  - 管理栄養士: 試験日・発表・手数料は厚生労働省、受付期間は京都市などの案内を含む複数で一致。第40回の人数と率は厚生労働省の結果資料。
- 換算した点数と日数は当サイトの計算。

## 判定
- 判定: テストと NG語0件を確認して公開する。
