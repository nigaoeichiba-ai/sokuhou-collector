# 公開前チェック(2026-12-26 毎日の成長)

## 基本情報
- 公開日: 2026-12-26
- 作業者: Claude Code(shiken-daily-growth)
- 対象ページ: /chintai-kanrishi-touroku-2027/、/koko-juken-itsu-2027/、/chugaku-juken-nittei-2027/(新規)、/kanri-shiken-go-goukaku-happyo-2027/、/kanri-toroku/、/takken-toroku/、/koko/、/koko-ippan-kensa-bi-2027/、/chugaku/、/koukou/(新ページへのリンク)、簿記・ITパスポート・FP・宅建・行政書士・衛生管理者・危険物乙4・秘書検定・管理業務主任者の【PR】の節(オンスク.JP の追加)

## 読んだルール
- ng_rules.json version 2026-12-25.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md、STYLE_GUIDE_JA.md、Notion 運用ルール台帳。

## 流れ
- 事実の収集 Claude Code、執筆 Gemini(Helium・高)、内容確認 Codex、最終確認 Claude Code。

## 検査
- check_text.py(ビルドした全ページ、--rules は Drive の ng_rules.json): ハードNG 0件(書き直し2回。初回13件、2回目1件)。
- ソフト対象: 新しい3ページの本文は原稿の確認で目を通した。サイト全体の目視はしていない。

## 数字の照合
- 賃貸不動産経営管理士(合格発表・合格基準・合格者数・合格率・通知書の発送・登録要件・登録料・申請停止の期間・資格保有者になる日・自主管理の扱い): 協議会の結果概要、登録手続き、試験結果の各ページで 2026-12-26 に確認。受験手数料と更新は同協議会の試験実施要領・更新手続きで同日に確認(調査の代理による)。業務管理者の要件は国土交通省の説明ページで同日に確認(調査の代理による)。
- 中学・高校の件数と日付の表: 学校ページの「試験日」の最初の日付をビルドのたびに数える(scripts/school-dates.mjs)。
- 公立高校の例の日付: schedule/registry.json の行と照らした。3月3日の14道県・3月9日の8県は公開中の /koko-ippan-kensa-bi-2027/ の記載と同じ。

- 判定: shiken のテストとハードNG 0件を確認して公開する。
