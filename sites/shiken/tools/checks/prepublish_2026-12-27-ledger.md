# 公開前チェック(2026-12-27 全試験台帳の回)

## 基本情報
- 公開日: 2026-12-27
- 作業者: Claude Code(shiken-daily-ledger)
- 対象ページ: 愛知の高校8校の学校ページに一般入試の日程を追記(/koukou/daido-daido/、/koukou/ohka-gakuen/、/koukou/nagoya/、/koukou/homare/、/koukou/shigakukan/、/koukou/toho/、/koukou/aichi-keisei/、/koukou/seirinkan/)

## 読んだルール
- ng_rules.json version 2026-12-25.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md。

## 流れ
- 事実の収集と追記 Claude Code、内容確認 Codex(読み取り専用)、最終確認 Claude Code(募集要項の原文と照合)。
- 追記は日付・金額の転記と短い説明文だけで、Gemini の執筆は使っていない。新規の学校ページ6件は、Gemini への送信が自動許可で拒否されたため作っていない。

## 検査
- check_text.py(ビルドした全ページ、--rules は Drive の ng_rules.json): ハードNG 0件(書き直し0回)。
- naturaljp --gate: ゲート対象の規則 0件。
- ソフト対象: 追記した文は目で読んだ。愛知啓成の「岐阜県の公立高校を受検する人」は、対象者を限る表現なので残す。サイト全体の目視はしていない。

## 数字の照合
- 8校の2027年度生徒募集要項の一般入試の欄で 2026-12-27 に確認。清林館の一般選抜の検定料は要項で確かめられないため載せていない。

- 判定: shiken のテストとハードNG 0件を確認して公開する。
