# 公開前チェック(2026-12-24 台帳の回)

## 基本情報
- 公開日: 2026-12-24
- 作業者: Claude Code(shiken-daily-ledger)。本文は Gemini(ヘリウム・思考レベル高。一覧に Hydrogen が無いため)が執筆、Codex が内容確認(read-only)、Claude Code が公式の募集要項と照合
- 対象ページ: /koukou/ の seiryo-koko takaoka-daiichi-koko chiba-meitoku-koko sakuragaoka-toyohashi-koko katayama-gakuen-koko keio-joshi-koko honjo-higashi-koko hokuetsu-koko hijiyama-gakuen-koko shukutoku-yono-koko hachinohe-gakuin-kosei-koko hokusei-joshi-koko hokkaigakuen-sapporo-koko kokusai-gakuin-koko と /chugaku/ の honjo-higashi-chu osaka-ritsumeikan-chu chiben-gakuen-chu seikyo-gakuen-chu

## 読んだルール
- ng_rules.json version 2026-12-13.1(Drive と控えが同じ)、副業/CLAUDE.md、sites/shiken/CLAUDE.md。

## 検査
- check_text.py: tests の NG語ゲートで実行。
- ソフト対象: 読者向けの案内の文として残した。

## 数字の照合(確認日 2026-12-24)
- 星稜・慶應女子・本庄東(中・高)・北越・比治山・清教・北海学園札幌・大阪立命館・智辯・国際学院は募集要項PDFの本文かページ画像。高岡第一・千葉明徳・桜丘はページ画像。片山学園は募集要項PDFの本文。淑徳与野・八戸学院光星・北星学園女子は学校の募集要項ページ。
- 高岡第一と片山学園は推薦入試の出願登録が12月18日で終わっていたため、一般入試を主に書いた。
- Codex の指摘73件を反映。国際学院の区分名「推薦入試」は要項の表にあるので戻した。
- TOEIC 1/24・2/14・3/6・3/14 と漢検 2月14日の締切は、掲載中の値と公式の日程ページが一致した。

## 判定
- 判定: shiken のテストとハードNG 0件を確認して公開する。
