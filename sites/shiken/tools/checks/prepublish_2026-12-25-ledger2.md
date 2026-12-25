# 公開前チェック(2026-12-25 午後 全試験台帳の取り込み)

## 基本情報
- 公開日: 2026-12-25
- 作業者: Claude Code(shiken-muse-import)
- 対象ページ: /chugaku/ の新規6校(tenri, nanzan-joshi, nanzan-danshi, kansai-u-chutobu, seibudai-chiba, tokai-urayasu-chutobu)、/koukou/ の新規7校(keiai-fukuoka-koko, seibudai-koko, kyushu-kokusai-fuzoku, yokohama-koko, chuo-u-koko, nigawa-koko, higashi-chikushi-koko)

## 読んだルール
- ng_rules.json(Drive の最新)、副業/CLAUDE.md、sites/shiken/CLAUDE.md、Notion の運用ルール台帳。

## 流れ
- 学校の要項・募集ページの確認 Claude Code、執筆 Gemini(Helium・高)、内容確認 Codex、最終確認 Claude Code。

## 検査
- check_text.py(ビルドした全ページ): ハードNG 0件(書き直し0回)。

## 数字の照合
- 日程と受験料は、2027年度の募集要項(PDF は画面の画像か文字で確認)または学校の募集ページで 2026-12-25 に確認した。
- 中央大学高と仁川学院高は募集ページ(HTML)の内容を読み取り担当が抜き出したもの。要項 PDF は見ていない。
- 東筑紫学園高の一般入試は試験日だけを書いた。出願期間・発表日・受験料は確認していない。
- 南山中学校男子部の出願資格・試験科目は確認していないため書いていない。

- 判定: shiken のテストとハードNG 0件を確認して公開する。
