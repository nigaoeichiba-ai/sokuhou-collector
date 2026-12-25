# 公開前チェック(2026-12-25 全試験台帳の取り込み)

## 基本情報
- 公開日: 2026-12-25
- 作業者: Claude Code(shiken-muse-import)
- 対象ページ: /chugaku/ の新規10校(osaka-jogakuin, kenmei-gakuin, kindai-fuzoku, seifu, otemon-gakuin, notredame-jogakuin, takigawa, iwaki-ryokuin, sendai-shirayuri, ryutokukan)、/koukou/ の新規6校(kaishi-kokusai, morioka-chuo, sakata-minami, hokkai, kumamoto-gakuen-fuzoku, tokai)

## 読んだルール
- ng_rules.json version 2026-12-13.1、副業/CLAUDE.md、sites/shiken/CLAUDE.md。

## 流れ
- 公式の要項・募集ページの確認 Claude Code、執筆 Gemini(Helium・高)、内容確認 Codex、最終確認 Claude Code。

## 検査
- check_text.py(ビルドした全ページ): ハードNG 0件(書き直し1回。支払い方法の「コンビニかカード」4件を「コンビニかクレジットカード」に直した)。
- ソフト対象: サイト全体の目視はしていない。新しい16ページの本文は原稿の確認で目を通した。

## 数字の照合
- 16校の出願期間・試験日・発表日・受験料は、2027年度(令和9年度)の学校の募集要項か募集ページで 2026-12-25 に確認した。
- 大阪女学院中の受験料は、要項に前年度の金額と表示されているため、そのとおりに書いた。
- 沖学園隆徳館中の受験料は記載がないため、書いていない。B日程の出願開始年は要項で令和8年となっているが、試験日から2027年1月と判断した。
- 熊本学園大学付属高の合格発表日は確認できていないため、書いていない。

- 判定: shiken のテストとハードNG 0件を確認して公開する。
