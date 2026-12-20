# 公開前チェック(2026-12-20 毎日の成長)

## 基本情報
- 公開日: 2026-12-20
- 作業者: Claude Code(shiken-daily-growth)。執筆 Gemini(ヘリウム・思考レベル高)、内容確認と修正 Codex、最終確認 Claude Code
- 対象ページ: 新設 /touroku-hanbaisha-shigoto-naiyou/ /tokushima-koko-nyushi-2027/ /toeic-score-yuko-kigen/ 。直し(リンク1行) /touroku-hanbaisha-goukakugo-tetsuzuki/ /shikoku-koko-nyushi-2027/ /toeic-nittei-2027nendo/

## 読んだルール
- ng_rules.json version 2026-12-13.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md、Notion の運用ルール台帳。指摘パターン集の個別ファイルはこの回は読み直していない。

## 検査
- check_text.py: ハードNG 0件。書き直し2回(1回目は「見てください」「見ます」「で見る」「分かります」の6件、2回目は「読んでください」の3件)。新しい3ページはソフト対象の出力なし。
- Codex の指摘を反映。加筆した3節(分量の不足分)は Codex を通さず、Claude Code が日付と事実を照合した。

## 数字の照合(確認日 2026-12-20)
- 徳島県: 県教委の令和9年度の入学者選抜関係日程(1ページの日程表を画面で読んだ)。registry.json の日付と一致。郵送の扱いは registry.json の一覧の記述。募集要項本体は10MB超で読めていないので、時間割・配点は書いていない。
- TOEIC: テスト実施団体のよくある質問(有効期限2年、結果17日後、デジタル19日後、紙30日以内、再発行2年以内・550円・4営業日)。回ごとの日付は registry.json。
- 登録販売者: 厚生労働省の「登録販売者制度の取扱い等について」(2026-06-26 改正の通知)の研修・掲示の部分。管理者の条件は公開済みの合格後手続きページと同じ内容。

## 判定
- 判定: shiken のテストとハードNG 0件を確認して公開する。
