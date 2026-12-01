# 公開前チェック(2026-12-01)毎日の成長

## 基本情報
- 公開日: 2026-12-01
- 対象ページ: 新設 /denko2-nittei-2027/ /hoikushi-moshikomi-2027/ /it-passport-kyushi-2027/。更新 /cbt/(再開の予定の時期とリンク)、/denken3-nittei-2027/ と /kaigo-jukenhyo-2027/(関連記事へのリンク)、affiliate.js の分野2件、/schedule/ と /yomimono/ に【PR】の節。
- 作業者: Claude Code(shiken-daily-growth)

## 1. ルール
- 使ったルール: ng_rules.json version 2026-12-01.2、naturaljp、STYLE_GUIDE_JA、Notion 運用ルール台帳(照会1回)。

## 2. 数字・日付の突き合わせ(確認日 12/1)
- 第二種電気工事士: 主催者の令和9年度の実施日程の案内(PDF)を画像と抽出した本文で照合 https://www.shiken.or.jp/construction/upload/R09denkounittei.pdf 。令和8年度の受験手数料は https://www.shiken.or.jp/construction/second/
- 保育士試験: 受験申請期間のお知らせ(2026/11/9)と令和9年の欄 https://www.hoyokyo.or.jp/exam/?tab=reiwa-9 、費用 https://www.hoyokyo.or.jp/exam/qualify/Howto-application.html 、受験資格 https://www.hoyokyo.or.jp/exam/qualify/detail.html 、科目 https://www.hoyokyo.or.jp/exam/about/about.html 、合格科目の期間 https://www.hoyokyo.or.jp/exam/exemption/exemption-period.html (ブラウザの本文)
- ITパスポートほか: 休止と再開 https://www.ipa.go.jp/shiken/2026/cbt-202701-yotei.html 、新制度 https://www.ipa.go.jp/shiken/syllabus/henkou/2025/20260331.html (ブラウザの本文)
- 日数と金額の差は、上の日付と金額からの計算。曜日は計算で照合。

## 3. 機械チェック
- check_text.py: 1回目は保育士のページに「カード」「区分」、2回目は「入口」、3回目は「確かめます」。直して0件(書き直し3回)。
- naturaljp: high 0、mid 3(新しい3ページの指摘は mid なし)。
- tests/run_tests.py --site shiken: 1回目と2回目は上の NG語で2件失敗。直して3回目の結果は公開結果に記載。
- ソフト対象「あります」716件、読者を指す「人」158件ほかは、新しい3ページの文を本文を書くときに読み、残した。ほかの既存ページ分は1件ずつ目視していない。

## 4. Codex校閲
- 読み取り専用で1回。指摘11件。受験資格(大学1年以上在学の条件、卒業見込み)、卒業時期の境界、日数の意味、前年の郵送の手数料、再開後の出題の言い方、科目の変更箇所、費用の差の条件を反映した。「中止の場合は再試験なし」と、オンラインの画像送付とコンビニ払いは、主催者のページに記載があるので残した。

## 5. 公開の判定
- 判定: テストと NG語ゲートが通ったあとに公開する。

## 追記(同日2回目)
- 試験ページに「くわしい解説」の欄を足した(記事の関連指定からビルドで作る。1ページ最大4本、noindex と一覧ページは除く)。
- テスト 1015件 OK、layout ok、NG語 0件(ng_rules 2026-12-01.2)。

## 追記(集客の回、daily-acquisition)
- 変えたもの: 漢検の回ページの title(検定日と個人受検の申込期間)、京都大学のページの title と description(合格発表の日を先頭に)。本文は変えていない。
- 数字・日付: registry.json の kanken と kyodai-2027 の行からビルドで出す。テストで registry の日付と title の一致を見る(新しい数字の手入力なし)。
- アフィリの設計: 新しいページはなし。漢検は参考書・問題集(楽天・Amazon)の【PR】の節が回ページにあり、位置は変えていない。
