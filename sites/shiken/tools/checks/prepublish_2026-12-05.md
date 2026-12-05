# 公開前チェック(2026-12-05)毎日の成長

## 基本情報
- 公開日: 2026-12-05
- 対象ページ: 新設 /todai-kyodai-hokudai-nyushi-hikaku-2027/ /nenmatsu-nenshi-moshikomi-shimekiri-2027/ /1gatsu-goukaku-happyo-2027/ 。修正: tests/official-schedule.test.mjs(12/4のコミット51bfbd8fが registry から看護師の持参受付時刻17:00を外したため、期待値を空に直した)
- 作業者: Claude Code(shiken-daily-growth)

## 1. ルール
- 使ったルール: ng_rules.json version 2026-12-03.1、naturaljp、STYLE_GUIDE_JA。Notion 運用ルール台帳は今回は照会していない(副業/CLAUDE.md の規則で進めた)。

## 2. 数字・日付の突き合わせ(確認日 12/5)
- 3記事の日付は、すべて registry.json(確認日11/13・11/27、主催者の公表日程)の行から。曜日と日数は python(gen は作業用フォルダ)で計算。
- 東大・京大・北大: todai-2027 kyodai-2027 hokudai-zenki-2027 hokudai-koki-2027。共通テスト1/16・17と追試1/23・24は kyotsu・kyotsu-tsuishi-2027。京大の募集要項が2026年12月中旬公表予定は kyodai-2027 の説明欄。
- 年末年始: eiken(12/11・12/14)、toeic-20270124/0214/0306/0314、career-consultant-34(12/22・23)、kanken-2027-02-14。休止の1文は IPA の案内(WebSearch 結果、12/28から休止・年内は12/27まで)と既存ページ it-passport-kyushi-2027 に合わせた。12/29〜1/3は官公庁の年末年始の休み。
- 1月の発表: shindanshi(10/25筆記→1/13)、kanri(12/6→1/15)、fp23-jafp-2026(12月受検分1/19、期間最終日12/27)、gyosei(11/8→1/27)。

## 3. 機械チェック
- check_text.py: 1回目「確かめてください」2件(2ページ)を書き直し、2回目で0件(tests.test_shiken_gate OK)。
- naturaljp: high 0。
- tests: python tests/run_tests.py --site shiken(1回目は看護師の期待値の古さ1件とNG語。直して再実行)。

## 4. Codex校閲
- 読み取り専用で1回。12件の指摘のうち、起点の明記(最終日から)、14日の数え方、FPの23日は期間最終日起点、併願の断定を避ける、条件つきの文を反映。

## 5. 公開の判定
- 判定: テストが通ったあとに公開する。

## 追加(同日・2回目の公開): /2-3gatsu-goukaku-happyo-2027/ /kanri-shiken-go-goukaku-happyo-2027/
- 日付: registry の nurse・kaigo・eiken・fp・fp23-*・todai/kyodai/hokudai・komuin-sogo の行(確認日11/13・11/22)。日数は python。
- 管理業務主任者: 試験12/6の13時〜15時・50問・四肢択一、発表1/15は、WebSearch で2系統の二次情報(予備校の日程解説、情報サイト)が一致。持ち物は確認できなかったので書いていない。合格点は書いていない(1件の情報のみ)。
- Search Console(直近7日): クリック265、表示約1.17万、平均順位9.5。上位クエリは登録販売者試験の日程(2027)。競合は studying.jp が IPA の新試験日程を11月更新で出している(当サイトに未掲載の話題)。
